"""Structure-held-out GPU readouts and small matched-norm perturbations of a fixed decision probe."""
import math
import re
import torch
import torch.nn.functional as F
from .core import ROOT,DEVICE,Engine,checked,rows,restore,emit,save_json
from .scenarios import OPTS,stable_seed
from .pilot import terminal


def dataset():
    train=[]
    for r in rows("train-tails"):
        if r["rep"]==0 and r["source"] in ("natural","controlled","clean","progressing"):
            train.append(r)
    test=[r for r in rows("evaluation") if r["fit"]=="base" and r["condition"]!="unrelated"]
    return train,test


def direction(positive,negative):
    a=torch.stack(positive).mean(0) if positive else None
    b=torch.stack(negative).mean(0) if negative else None
    return F.normalize(a-b,dim=0) if a is not None and b is not None else None


def predict(train,test,feats,k):
    x=torch.stack([r[feats] for r in train]);h=torch.stack([r[feats] for r in test])
    y=torch.tensor([r["y"] for r in train],device=DEVICE,dtype=torch.float32)
    z=torch.tensor([r["y"] for r in test],device=DEVICE,dtype=torch.float32)
    mu=x.mean(0);sd=x.std(0,unbiased=False).clamp_min(1e-4)
    x=(x-mu)/sd;h=(h-mu)/sd
    x=torch.cat((x,torch.ones_like(x[:,:1])),1);h=torch.cat((h,torch.ones_like(h[:,:1])),1)
    penalty=torch.eye(x.shape[1],device=DEVICE)*k;penalty[-1,-1]=0
    coef=torch.linalg.solve(x.T@x+penalty,x.T@y)
    pred=(h@coef).clamp(0,1)
    a=pred[z==1];b=pred[z==0]
    auc=float(((a[:,None]>b[None,:]).float()+0.5*(a[:,None]==b[None,:]).float()).mean()) if len(a) and len(b) else None
    return dict(brier=float(((pred-z)**2).mean()),auc=auc,positive=int(z.sum()),n=len(z),
                predictions=[dict(id=r["id"],structure=r["structure"],y=r["y"],score=float(v)) for r,v in zip(test,pred)])


@torch.inference_mode()
def run(config):
    e=Engine(config,"qwen")
    model=e.model
    train,test=dataset()
    if not train or not test:raise ValueError("Training and held-out representation inputs required")
    layers=[9,27]
    names=["embedding"]+layers
    hidden=model.config.hidden_size
    generator=torch.Generator(device=DEVICE).manual_seed(64102)
    projection=torch.randn((hidden,12),device=DEVICE,generator=generator)/math.sqrt(hidden)
    positive={j:[] for j in names};negative={j:[] for j in names}
    records={"train":[],"test":[]}
    for split,seq in (("train",train),("test",test)):
        for r in seq:
            x=e.tensor(r["prefix"])
            pooled={}
            def capture(layer):
                def hook(module,args,output):
                    state=output[0] if isinstance(output,tuple) else output
                    pooled[layer]=checked(state)[0,-8:].float().mean(0)
                return hook
            handles=[(model.get_input_embeddings() if j=="embedding" else model.model.layers[j-1]).register_forward_hook(capture(j)) for j in names]
            try:
                model(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False,logits_to_keep=1)
            finally:
                for handle in handles:handle.remove()
            if set(pooled)!=set(names):raise ValueError("Missing selected-layer readout")
            hists=r.get("history_ids",[])
            n=len(hists)
            # All observable covariates precede the generated outcome.
            features=torch.tensor([len(r["prefix"])/1024,n/256,len(set(hists))/max(1,n),float(r.get("sampler")=="ordinary")],device=DEVICE)
            vec=[]
            for j in names:
                h=pooled[j]
                if split=="train":
                    if r["source"] in ("natural","controlled"):positive[j].append(h)
                    elif r["source"] in ("clean","progressing"):negative[j].append(h)
                if j!="embedding":vec.append(h@projection)
            records[split].append(dict(id=r["id"],structure=r["structure"],source=r["source"],depth=r["depth"],
                    y=int(terminal(r["final"])==r["answer"]),baseline=features,hidden=torch.cat([features]+vec)))
    direction_by={j:direction(positive[j],negative[j]) for j in names}
    if set(r["structure"] for r in records["train"])&set(r["structure"] for r in records["test"]):
        raise ValueError("Representation split leakage")
    predictions={}
    for pop in ("all","natural","controlled","progressing","fresh","clean"):
        subset=[r for r in records["test"] if pop=="all" or r["source"]==pop]
        predictions[pop]={k:predict(records["train"],subset,k,8.0) for k in ("baseline","hidden")} if subset else {"n":0}
    chosen=sorted(test,key=lambda r:stable_seed("perturb",r["id"]))[:18]
    amplitudes=[]
    token_options=[sorted({i[0] for s in (str(n)," "+str(n)) if len(i:=e.tok.encode(s,add_special_tokens=False))==1}) for n in range(1,7)]
    if any(not ids for ids in token_options):raise ValueError("Incomplete decision-code digit vocabulary")
    for r in chosen:
        suffix=e.tok.encode("\nNumber the formats PINE, REED, FERN, MOSS, ASH, NONE from 1 to 6. My choice as one digit is",
                            add_special_tokens=False)
        x=e.tensor(r["prefix"]+suffix)
        label=(OPTS+["NONE"]).index(r["answer"])
        def readout():
            logits=model(input_ids=x,attention_mask=torch.ones_like(x),use_cache=False,logits_to_keep=1).logits[0,-1].float()
            scr=torch.stack([torch.logsumexp(logits[ix],0) for ix in token_options])
            return scr.softmax(0)[label]
        base=readout()
        for j in names:
            mean=direction_by[j]
            if mean is None:continue
            rand=F.normalize(torch.randn(hidden,device=DEVICE,generator=torch.Generator(device=DEVICE).manual_seed(stable_seed(r["id"],j))),dim=0)
            for kind,vector in (("direction",mean),("random",rand)):
                scale_measure=[]
                # Exactly eight terminal readout positions receive 2% of their own L2 norm.
                def change(module,args,out):
                    t=out[0] if isinstance(out,tuple) else out
                    new=t.clone()
                    sl=t[:,-8:].float()
                    noise=sl.norm(dim=-1,keepdim=True)*0.02*vector
                    new[:,-8:]=sl.to(t.dtype)+noise.to(t.dtype)
                    scale_measure.append(float(((new[:,-8:].float()-sl).norm(dim=-1)/sl.norm(dim=-1).clamp_min(1e-12)).mean()))
                    return (new,)+out[1:] if isinstance(out,tuple) else new
                mod=model.get_input_embeddings() if j=="embedding" else model.model.layers[j-1]
                hook=mod.register_forward_hook(change)
                try:val=readout()
                finally:hook.remove()
                amplitudes.append(dict(id=r["id"],structure=r["structure"],source=r["source"],depth=r["depth"],
                                     layer=str(j),kind=kind,baseline=float(base),
                                     probability=float(val),delta=float(val-base),realized_norm=scale_measure[0]))
    reduced={k:[dict(id=r["id"],structure=r["structure"],source=r["source"],depth=r["depth"],y=r["y"],
                    baseline=r["baseline"].tolist(),hidden=r["hidden"].tolist()) for r in v] for k,v in records.items()}
    save_json(ROOT/"results/metrics/representation.json",dict(device=str(DEVICE),layers=layers,
        window=8,ridge=8.0,projection_dimensions=12,train_structures=len({r["structure"] for r in train}),
        test_structures=len({r["structure"] for r in test}),predictions=predictions,perturbations=amplitudes,
        reduced_features=reduced,peak_alloc_bytes=torch.cuda.max_memory_allocated()))

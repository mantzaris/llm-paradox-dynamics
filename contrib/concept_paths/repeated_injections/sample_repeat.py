"""Paired recurrent sampling with per-token entropy probes. Run on one BF16 GPU."""
import argparse
import re
import time
from pathlib import Path
import design_repeat as cfg
from design_repeat import core, ARMS, THINK, LIMIT
import generate as gen
from generate import ex, runtime, torch


def fit(v,target):
    """Shape [rows, 20] and [rows]. At ties the target can be unattainable."""
    lo = torch.full_like(v[:,:1],.003)
    hi = torch.full_like(lo,100.)
    for _ in range(18):
        mid = (lo*hi).sqrt()
        below = ex.entropy((v/mid).softmax(-1))[:,None]<target[:,None]
        lo,hi = torch.where(below,mid,lo),torch.where(below,hi,mid)
    return (lo*hi).sqrt()


def probe(ordinary,gids,gp,ov,oids,op):
    """Same history, same cue. Only the logits and scalar temperature differ."""
    scores = ordinary.gather(1,gids)
    changed = (scores[:,0]<ov[:,0]).float()
    outside = (gp*(scores<ov[:,-1:])).sum(-1)
    aligned = ((gids[:,:,None]==oids[:,None,:])*op[:,None,:]).sum(-1)
    tv = 1-torch.minimum(gp,aligned).sum(-1)
    residual = (ex.entropy(op)-ex.entropy(gp)).abs()
    return torch.stack((changed,outside,tv.clamp(0,1),residual),1)


def rnd(x):
    return [round(v,6) for v in x]


def prepare(e,ts):
    ps = [ex.chat(e,t) for t in ts]
    blocks = [runtime.embed(e,p+ex.encode(e,"<think>\n")) for p in ps]
    gs = [torch.Generator(device="cuda").manual_seed(cfg.seed(t["id"],"_",0,0)) for t in ts]
    z,cache,mask,pos = ex.prefill(e,blocks)
    ids = []
    for i in range(24):
        z[:,gen.forbidden(e)] = -torch.inf
        v,y = z.topk(core.K)
        w = ex.pick(y[:,None],(v/.6).softmax(-1)[:,None],gen.races(z,gs))
        ids.append(w)
        z,cache,mask,pos = ex.advance(e,w,cache,mask,pos)
    out = {}
    for t,p,seq in zip(ts,ps,torch.stack(ids,1).tolist(),strict=True):
        raw = ex.decode(e,seq)
        ends = [m.end() for m in re.finditer(r"[.?!](?=\s|$)",raw)]
        native = raw[:ends[-1]] if ends else raw.rstrip()+"…"
        out[t["id"]] = dict(task=t,prompt=p,native_ids=seq,native=native,
                            paths=[dict(start=s,draw=d,arm=a,steps=[]) for s,d,a in cfg.keys()])
    return out


def step(e,blocks,j,cues):
    rows = [(b,r) for b in blocks for r in b["paths"]]
    n = len(rows)
    primary,shadow,ii,prefix,gs = [],[],[],[],[]
    for i,(b,r) in enumerate(rows):
        a,s,d = r["arm"],r["start"],r["draw"]
        k = b["task"]["id"]
        if a==ARMS[0]:
            gs.append(torch.Generator(device="cuda").manual_seed(cfg.seed(k,s,d,j)))
        pre = ex.encode(e,cfg.history(b["task"],b["native"],s,[x["text"] for x in r["steps"]]))
        prefix.append(pre)
        def make(name):
            return runtime.assemble(e,{"placement":"onset"},b["prompt"],pre,None,cues[name])[0]
        name = cfg.policy(a,j)
        primary.append(make(name))
        if a in cfg.GUIDED:
            shadow.append(make(name+"e"))
            ii.append(i)
    assert max(x.shape[1] for x in primary+shadow)+THINK+LIMIT+20 < e.config["context"]
    ix = torch.tensor(ii,device="cuda")
    m = len(ARMS)
    assert n==len(gs)*m
    base = torch.arange(0,n,m,device="cuda")
    g = base+ARMS.index("p")
    match = torch.cat([base+ARMS.index(a) for a in ("match","cue")])
    temperature = torch.full((n,1),.6,device="cuda")
    temperature[base+ARMS.index("hot")] = 1.5
    def draws(ids,prob):
        return ex.pick(ids.view(-1,m,core.K),prob.view(-1,m,core.K),gen.races(z,gs))
    z,cache,mask,pos = ex.prefill(e,primary+shadow)
    banned = gen.forbidden(e)
    ids0,hs,temps,metrics = [],[],[],[]
    for t in range(THINK):
        h = z[:n].clone()
        h.index_copy_(0,ix,z[n:]+8*(h[ix]-z[n:]))
        h[:,banned] = -torch.inf
        val,ids = h.topk(core.K)
        target = ex.entropy((val[g]/.6).softmax(-1))
        raw = z[g]
        raw[:,banned] = -torch.inf
        ov,oi = raw.topk(core.K)
        fitted = fit(torch.cat([val[match],ov]),target.repeat(3))
        temperature[match] = fitted[:len(match)]
        prob = (val/temperature).softmax(-1)
        op = (ov/fitted[len(match):]).softmax(-1)
        metrics.append(probe(raw,ids[g],prob[g],ov,oi,op))
        w = draws(ids,prob)
        ids0.append(w)
        hs.append(ex.entropy(prob))
        temps.append(temperature[:,0].clone())
        if t+1<THINK:
            z,cache,mask,pos = ex.advance(e,torch.cat([w,w[ix]]),cache,mask,pos)
    del cache,h,primary,shadow,z
    seq = torch.stack(ids0,1).tolist()
    close = ex.encode(e,"\n</think>\n\n")
    answer = [runtime.embed(e,b["prompt"]+pre+mid+close)
              for (b,_),pre,mid in zip(rows,prefix,seq,strict=True)]
    z,cache,mask,pos = ex.prefill(e,answer)
    tokens,final_h = [],[]
    for t in range(LIMIT):
        val,ids = z.topk(core.K)
        prob = (val/1.1).softmax(-1)
        w = draws(ids,prob)
        final_h.append(ex.entropy(prob))
        tokens.append(w)
        if t+1<LIMIT:
            z,cache,mask,pos = ex.advance(e,w,cache,mask,pos)
    del cache
    tok,ent,ft,fh,probe_rows = [torch.stack(arr,1).tolist() for arr in (tokens,hs,temps,final_h,metrics)]
    for i,(b,r) in enumerate(rows):
        if r["arm"]=="once" and j==0:
            # A shared first proposal makes the policy contrast exact at the branch point.
            r["steps"].append(rows[i//m*m+ARMS.index("p")][1]["steps"][0])
            continue
        stop = next((t for t,x in enumerate(tok[i]) if x in e.eos),LIMIT)
        row = dict(seed=cfg.seed(b["task"]["id"],r["start"],r["draw"],j),prefix=prefix[i],
                   bridge=seq[i],H=rnd(ent[i]),temp=rnd(ft[i]),tokens=tok[i][:stop+1],
                   answer_H=rnd(fh[i][:stop+1]),stop="eos" if stop<LIMIT else "budget",
                   text=ex.decode(e,tok[i][:stop]))
        if r["arm"]=="p":
            row["probe"] = [rnd(v) for v in probe_rows[i//m]]
        r["steps"].append(row)


def run(e,data,batch):
    folder = data/"paths"
    cues = {k:ex.encode(e,s) for k,s in cfg.inserts().items()}
    for a,b in [(a,a+"e") for a in cfg.GUIDED]+[("p","rb"),("pe","rbe"),("r","rb"),("re","rbe")]:
        assert sum(x!=y for x,y in zip(cues[a],cues[b],strict=True))==1
    cfg.manifest(folder,dict(sources=cfg.sources(),model=core.REV,arms=list(ARMS),batch=batch,
                        gpu=torch.cuda.get_device_name(),torch=str(torch.__version__),
                        transformers=ex.transformers.__version__,eos=sorted(e.eos),
                        exclude=gen.forbidden(e),cues=cues,probe=["winner","outside","tv","mismatch"]))
    ts = cfg.tasks()
    prepared = prepare(e,ts)
    start = time.monotonic()
    for i in range(0,len(ts),batch):
        part = [t["id"] for t in ts[i:i+batch]]
        if all((folder/(k+".sha256")).exists() for k in part):
            for k in part:
                assert cfg.read(folder,k)["task"]==prepared[k]["task"]
            continue
        blocks = [prepared[k] for k in part]
        for j in range(cfg.ROUNDS):
            step(e,blocks,j,cues)
            print(",".join(part),j+1,round(time.monotonic()-start,1),"s",
                  round(torch.cuda.max_memory_allocated()/1e9,2),"GB",flush=True)
        for b in blocks:
            cfg.save(folder,b["task"]["id"],b)
    print("Complete",len(ts)*len(cfg.keys())*cfg.ROUNDS)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("data",type=Path)
    p.add_argument("--batch",type=int,default=2)
    p.add_argument("--model-dir")
    args = p.parse_args()
    with gen.guard(),torch.inference_mode():
        run(ex.load_model(args.model_dir),args.data,args.batch)

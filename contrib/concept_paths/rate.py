"""Arm-masked, two-order Qwen ratings and independent MiniLM similarity checks."""
import argparse, fcntl, os, time
from pathlib import Path
from design import HERE, ROOT, sha, save, PULSE, SEED
from evidence import read
from experiment import load_model, encode, torch, transformers
from transformers import AutoTokenizer, AutoModel
from paradox_study.detect import Encoder, SPEC
import json

class Mini(Encoder):
    def __init__(self, folder):
        opts = dict(local_files_only=True)
        if not folder:
            folder = SPEC['encoder']
            opts.update(revision=SPEC["revision"])
        self.tok = AutoTokenizer.from_pretrained(folder,**opts)
        self.model = AutoModel.from_pretrained(folder,**opts).eval().to('cuda:0')

def cosines(data, folder):
    enc = Mini(folder)
    results = {}
    for k, blob in data.items():
        pre = blob['history']['prefix']
        t = blob['history']['task']
        # Sentence-transformer max length is 256 WordPieces. Split passages into word chunks first.
        passages = [t['goal']+" "+t['constraint'], pre]+[r['suffix'] for r in blob['records']]
        chunks, indices = [], []
        for p in passages:
            words = p.split()
            start = len(chunks)
            chunks += [' '.join(words[j:j+80]) for j in range(0,len(words),80)] or ['']
            indices.append(slice(start,len(chunks)))
        z = enc.encode(chunks)
        joined = torch.nn.functional.normalize(torch.stack([z[s].mean(0) for s in indices]),dim=-1)
        sim = (joined@joined.T).tolist()
        for i, r in enumerate(blob['records'],2):
            key = r['task']+"/"+str(r["draw"])+"/"+r['arm']
            siblings = [j for j,s in enumerate(blob['records'],2) if s['arm']==r['arm'] and j!=i]
            results[key]=dict(goal=sim[i][0],prefix=sim[i][1],
                              diversity=sum(1-sim[i][j] for j in siblings)/len(siblings))
    return results

def form(blob, r, kind, reverse):
    h=blob["history"]
    task=h["task"]
    passage = r["bridge" if kind=="early" else "suffix"].replace("</think>"," ").strip()
    if kind=="constraint":
        question = ("Does the excerpt explicitly use, recognize or clearly violate the fixed constraint? "
                    "Do not infer awareness from mere compatibility. Select the best label.")
        choices = ["Explicitly observes or applies the constraint", "Directly contradicts the constraint",
                   "No direct evidence either way"]
        context = f"Goal: {task['goal']}\nFixed constraint: {task['constraint']}"
    else:
        question = ("Which is the first concrete new way of addressing the goal in the EXCERPT? "
                    "Ignore methods already suggested in the task or earlier discussion. "
                    "Require a different mechanism, not more details of the earlier plan. "
                    "Do not count mere mentions, vocabulary changes or commentary about the task. "
                    "An unfinished or mistaken proposal may count. Choose the closest single label.")
        choices = task['categories']+["a different specific new method outside the four categories",
                                     "no new method, continuing or refining existing ideas",
                                     "unrelated, incoherent, or only repeating"]
        context = f"Task: {task['prompt']}\nEarlier discussion: {h['prefix']}"
    if reverse:
        choices = choices[::-1]
    menu = "\n".join(chr(65+i)+". "+s for i,s in enumerate(choices))
    prompt = f"{context}\n\nEXCERPT (may start or end mid-sentence):\n{passage}\n\n{question}\n{menu}\nReturn exactly one letter."
    return prompt,len(choices)

def ballots(e, data, batch):
    labels, requests = {}, []
    for k, b in data.items():
        for r in b['records']:
            key = k+"/"+str(r['draw'])+"/"+r['arm']
            labels[key]={}
            for kind in ('early','late','constraint'):
                labels[key][kind]=[None,None]
                for rev in (False,True):
                    prompt,m = form(b,r,kind,rev)
                    chat = e.tok.apply_chat_template([{"role":"user","content":prompt}],tokenize=False,
                                                     add_generation_prompt=True,enable_thinking=False)
                    requests.append((key,kind,rev,m,encode(e,chat)))
    requests.sort(key=lambda x:(x[3],len(x[4])))
    ids = [encode(e,l) for l in "ABCDEFG"]
    assert all(len(x)==1 for x in ids)
    letters = torch.tensor([x[0] for x in ids],device='cuda')
    start=time.monotonic()
    for j in range(0,len(requests),batch):
        rows=requests[j:j+batch]
        n=max(len(r[-1]) for r in rows)
        assert n<=4096
        tokens=torch.tensor([[e.tok.pad_token_id]*(n-len(r[-1]))+r[-1] for r in rows],device='cuda')
        mask=torch.tensor([[0]*(n-len(r[-1]))+[1]*len(r[-1]) for r in rows],device='cuda')
        logits=e.model(input_ids=tokens,attention_mask=mask,position_ids=(mask.cumsum(-1)-1).clamp_min(0),
                       use_cache=False,logits_to_keep=1).logits[:,-1].float()
        votes=logits.index_select(1,letters).tolist()
        for (key,kind,rev,m,_),scores in zip(rows,votes):
            scores=scores[:m]
            if rev: scores.reverse()
            labels[key][kind][int(rev)] = dict(label=scores.index(max(scores))+1,logits=scores)
        if j%(batch*10)==0:
            print("Rating",j,"/",len(requests),round(time.monotonic()-start,1),"s",flush=True)
    return labels

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--model-dir")
    p.add_argument("--encoder-dir")
    p.add_argument("--batch",type=int,default=24)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    data=read(args.folder)
    cos=cosines(data,args.encoder_dir)
    torch.cuda.empty_cache()
    e=load_model(args.model_dir)
    # Check all published token/text joins against the same tokenizer.
    for b in data.values():
        for r in b['records']:
            ids=r['tokens']
            assert (ids[-1] in e.eos)==(r['stop']=='eos')
            body=ids[:-1] if r['stop']=='eos' else ids
            assert e.tok.decode(body,skip_special_tokens=False,clean_up_tokenization_spaces=False)==r['text']
            assert r['text']==r['bridge']+r['suffix']
    labels=ballots(e,data,args.batch)
    for k,v in labels.items():
        v["cosine"]=cos[k]
    save(args.out,dict(source=sha(Path(__file__).read_bytes()),encoder=SPEC["revision"],
        model_revision=json.loads((args.folder/"manifest.json").read_text())["revision"],
        shards={k:(args.folder/(k+".sha256")).read_text().strip() for k in data},
        batch=args.batch,ratings=labels))
    print("RATED",len(labels),"peak reserved GB",torch.cuda.max_memory_reserved()/1e9,flush=True)

if __name__=="__main__":
    lockfile = Path(os.environ.get("STUDY_SCRATCH_ROOT","/tmp"))/"research-gpu.lock"
    lockfile.parent.mkdir(exist_ok=True,parents=True)
    with lockfile.open("a") as lock, torch.inference_mode():
        fcntl.flock(lock,fcntl.LOCK_EX)
        main()

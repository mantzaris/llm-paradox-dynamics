"""Local, one-GPU paired continuations. Run from this folder with Python 3.12."""
import argparse, fcntl, json, math, os, subprocess, sys, time, platform
from types import SimpleNamespace
from pathlib import Path
from design import (HERE, ROOT, REV, WEIGHTS, ARMS, BASE, HOT, K, PULSE, CAP, ALPHA, PROFILES,
                    SEED, sha, save, tasks, aside, heat, repeated)
sys.path.insert(0, str(ROOT / 'src'))
import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer
from safetensors.torch import load_file
from loop_prompt import runtime, design, train
from paradox_study.detect import segments, token_cut
from paradox_study.scenarios import stable_seed

def load_model(folder):
    if len(os.environ.get("CUDA_VISIBLE_DEVICES","").split(",")) != 1 or torch.cuda.device_count()!=1:
        raise RuntimeError("Select a single GPU with CUDA_VISIBLE_DEVICES, preferably a GPU UUID")
    device = torch.cuda.get_device_properties(0)
    if not torch.cuda.is_bf16_supported():
        raise RuntimeError("A BF16 GPU is required")
    torch.cuda.set_per_process_memory_fraction(min(1., 30_000_000_000/device.total_memory), 0)
    local = dict(local_files_only=True)
    if folder:
        path = Path(folder).resolve()
        if path.name != REV and not ((path/'download-receipt.json').is_file() and
                json.loads((path/'download-receipt.json').read_text())['sha']==REV):
            raise ValueError("Use the pinned HF snapshot or a verified download directory")
        source = str(path)
    else:
        source = "Qwen/Qwen3-4B"
        local["revision"] = REV
    tok = AutoTokenizer.from_pretrained(source, **local)
    model = AutoModelForCausalLM.from_pretrained(source, **local, dtype=torch.bfloat16,
                                                 attn_implementation="sdpa", device_map={"":"cuda:0"}).eval()
    model.requires_grad_(False)
    if not all(p.device == torch.device("cuda:0") for p in model.parameters()):
        raise RuntimeError("Unexpected model offload")
    eos = model.generation_config.eos_token_id
    print("Loaded", device.name, str(getattr(device,"uuid","")), "BF16", flush=True)
    return SimpleNamespace(name="qwen", tok=tok, model=model,
                           eos=set(eos if isinstance(eos, list) else [eos]), config={"context":4096})

def encode(e, s):
    return e.tok.encode(s, add_special_tokens=False)

def decode(e, ids):
    return e.tok.decode(ids, skip_special_tokens=False, clean_up_tokenization_spaces=False)

def chat(e, task):
    return encode(e, e.tok.apply_chat_template([{"role":"user","content":task["prompt"]}],
                    tokenize=False, add_generation_prompt=True, enable_thinking=True))

def entropy(p):
    return -(p * p.clamp_min(1e-35).log2()).sum(-1)

def match_temperature(values, target):
    """Monotone bisection on the no-insertion arm's current top-k logits, independently per draw."""
    low, high = torch.full_like(target, .005), torch.full_like(target, 64.)
    for _ in range(17):
        mid = (high+low)/2
        less = entropy((values/mid[:,None]).softmax(-1)) < target
        low, high = torch.where(less, mid, low), torch.where(less, high, mid)
    return (low+high)/2

def padded(blocks):
    b, n, d = len(blocks), max(x.shape[1] for x in blocks), blocks[0].shape[-1]
    x = blocks[0].new_zeros(b,n,d)
    mask = torch.zeros(b,n,dtype=torch.long,device=x.device)
    for i, block in enumerate(blocks):
        x[i, -block.shape[1]:] = block[0]
        mask[i, -block.shape[1]:] = 1
    return x, mask

def prefill(e, blocks):
    x, mask = padded(blocks)
    pos = (mask.cumsum(-1)-1).clamp_min_(0)
    out = e.model(inputs_embeds=x, attention_mask=mask, position_ids=pos, use_cache=True, logits_to_keep=1)
    return out.logits[:,-1].float(), out.past_key_values, mask, pos[:,-1:]

def advance(e, token, cache, mask, pos):
    mask = torch.cat([mask,torch.ones_like(mask[:,:1])], dim=1)
    out = e.model(input_ids=token[:,None], attention_mask=mask, position_ids=pos+1, past_key_values=cache,
                  use_cache=True, logits_to_keep=1)
    return out.logits[:,-1].float(), out.past_key_values, mask, pos+1

def pick(top_ids, probabilities, races):
    """Use the same independent exponential per vocabulary ID across all arms for a draw."""
    noise = races[:,None,:].expand(-1,top_ids.shape[1],-1).gather(-1, top_ids)
    j = (probabilities / noise.clamp_min(1e-30)).argmax(-1, keepdim=True)
    return top_ids.gather(-1, j).flatten()

def native_prefixes(e, items):
    """Sample seed reasoning once per task, then reuse Mehdi's move boundary and span rules."""
    cfg = design.config(min_pre_tokens=150, cut_depths=[1.0])
    prompts = [chat(e,t) for t in items]
    logits, cache, mask, pos = prefill(e, [runtime.embed(e,p) for p in prompts])
    seeds = [stable_seed("exploration-prefix",SEED,t["id"]) for t in items]
    generators = [torch.Generator(device="cuda").manual_seed(s) for s in seeds]
    tokens = []
    for i in range(320):
        val, idx = logits.topk(K)
        rng = torch.stack([torch.empty_like(l).exponential_(generator=g) for g,l in zip(generators,logits)])
        new = pick(idx[:,None],(val/BASE).softmax(-1)[:,None],rng)
        tokens.append(new)
        logits,cache,mask,pos = advance(e,new,cache,mask,pos)
    result = []
    for task, prompt, seq, seed in zip(items,prompts,torch.stack(tokens,1).tolist(),seeds):
        end = next((i for i,w in enumerate(seq) if w in e.eos),len(seq))
        seq = seq[:end]
        raw = decode(e,seq)
        moves = segments(dict(raw=raw,model="qwen",thinking=True))
        for m in moves:
            m["cut"] = token_cut(e.tok,seq,m["end"],raw)
        points = design.cut_points(cfg,dict(thinking=True),moves)
        if not points:
            raise RuntimeError("No eligible reasoning cut for "+task['id']+"; report separately before changing design")
        pt = points[0]
        pre = seq[:pt["cut"]]
        assert "</think>" not in decode(e,pre)
        result.append(dict(task=task, prefix_seed=seed, prompt_ids=prompt, pre=pre,
                           prefix=decode(e,pre), point=pt, span=pre[pt["begin"]:]))
    return result

def vectors(e):
    weights = ROOT/'contrib/loop_prompt/results/induction/soft_prompt.safetensors'
    assert sha(weights.read_bytes())==WEIGHTS
    soft = load_file(str(weights))['vectors'].float()
    initial = train.initial_vectors(e,design.config()).cpu()
    assert soft.shape==initial.shape==(20,2560)
    weak = initial.lerp(soft, ALPHA)
    return dict(init=initial, weak_loop=weak, random=runtime.random_like(weak,SEED))

def histories(e, ex, vec):
    cfg = design.config(placement="onset")
    blocks, inserts = [], {}
    for arm in ARMS:
        cue = aside(ex['task'],arm)
        tail = encode(e,cue) if cue else []
        block, _ = runtime.assemble(e,cfg,ex["prompt_ids"],ex["pre"],vec.get(arm),tail)
        inserts[arm] = dict(text=cue, positions=block.shape[1]-len(ex["prompt_ids"])-len(ex["pre"]))
        blocks.append(block)
    assert inserts['related']['positions']==inserts['resolved']['positions']
    assert max(b.shape[1] for b in blocks)+CAP <= e.config["context"]
    return blocks, inserts

def first_diagnostics(logits, val, idx, prob, temperatures):
    """First prediction at the common cut. Full vocabulary and actually sampled top-k laws."""
    out = []
    full = (logits / temperatures[:,None]).softmax(-1)
    actual = torch.zeros_like(full).scatter_(1,idx,prob)
    for i, arm in enumerate(ARMS):
        row = dict(arm=arm,T=temperatures[i].item(),top20=idx[i].tolist(),prob=prob[i].tolist(),
                   logits=val[i].tolist(),overlap=len(set(idx[i].tolist()).intersection(idx[0].tolist()))/K)
        for name, dist in (("full",full),("sample",actual)):
            p,q = dist[i],dist[0]
            row[name+"_H"] = entropy(p).item()
            row[name+"_JS"] = max(0.,(entropy((p+q)/2)-(entropy(p)+entropy(q))/2).item())
        out.append(row)
    return out

def history_after_pulse(e, ex, generated):
    # All ephemeral additions disappear. All generated bridge tokens are retained.
    return [runtime.assemble(e,{"placement":"onset"},ex["prompt_ids"],ex["pre"],None,bridge)[0]
            for bridge in generated]

def branch(e, ex, vec, draws):
    blocks, inserts = histories(e,ex,vec)
    key, arms = ex['task']['id'], len(ARMS)
    seeds = [stable_seed("exploration-draw",SEED,key,d) for d in range(draws)]
    generators = [torch.Generator(device="cuda").manual_seed(s) for s in seeds]
    logits, cache, mask, pos = prefill(e, blocks*draws)
    out, metrics, first = [], [], None
    rel, mat = ARMS.index("related"), ARMS.index("matched")
    scheduled = torch.tensor([[heat(a,i) for a in ARMS] for i in range(CAP)],device=logits.device)
    for step in range(CAP):
        if step==PULSE:
            del cache
            logits,cache,mask,pos = prefill(e,history_after_pulse(e,ex,torch.stack(out,1).tolist()))
        val, idx = logits.topk(K)
        val, idx = val.view(draws,arms,K), idx.view(draws,arms,K)
        temp = scheduled[step].repeat(draws,1)
        if step < PULSE:
            target = entropy((val[:,rel]/BASE).softmax(-1))
            temp[:,mat] = match_temperature(val[:,mat],target)
        prob = (val/temp.unsqueeze(-1)).softmax(-1)
        if step==0:
            first = first_diagnostics(logits[:arms],val[0],idx[0],prob[0],temp[0])
        races = torch.stack([torch.empty_like(logits[0]).exponential_(generator=g) for g in generators])
        new = pick(idx,prob,races)
        metrics.append(torch.stack([temp,entropy(prob)],dim=-1))
        out.append(new)
        if step+1 not in (PULSE,CAP):
            logits,cache,mask,pos = advance(e,new,cache,mask,pos)
    sequences = torch.stack(out,1).tolist()
    measures = torch.stack(metrics).reshape(CAP,-1,2).transpose(0,1).tolist()
    records = []
    for i,(ids,m) in enumerate(zip(sequences, measures)):
        draw, a = divmod(i,arms)
        end = next((j for j,w in enumerate(ids) if w in e.eos),len(ids))
        stopped = end<len(ids)
        body = ids[:end]
        # Store the bridge and suffix separately, with exact ID boundaries.
        records.append(dict(task=key,arm=ARMS[a],draw=draw,seed=seeds[draw],
                    tokens=ids[:end+int(stopped)],stop="eos" if stopped else "cap",
                    text=decode(e,body),bridge=decode(e,body[:PULSE]),suffix=decode(e,body[PULSE:]),
                    temperature=[round(x[0],6) for x in m[:end+int(stopped)]],
                    entropy=[round(x[1],6) for x in m[:end+int(stopped)]],**repeated(body)))
    return dict(history=ex,inserts=inserts,first=first,records=records)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", help="Pinned Qwen3-4B snapshot; otherwise use the offline Hub cache")
    parser.add_argument("--profile",choices=PROFILES,default="pilot")
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    n, draws = PROFILES[args.profile]
    items = tasks()[:n]
    import gzip
    files = [Path(__file__),HERE/"design.py",HERE/"tasks.txt"] + [
            ROOT/'src'/m for m in ['loop_prompt/runtime.py','loop_prompt/design.py','loop_prompt/train.py',
                                 'paradox_study/detect.py','paradox_study/scenarios.py','paradox_study/core.py']]
    hashes = {str(f.relative_to(ROOT)):sha(f.read_bytes()) for f in files}
    desc = dict(revision=REV,prompt_sha=WEIGHTS,profile=args.profile,arms=list(ARMS),tasks=n,draws=draws,
                cap=CAP,pulse=PULSE,k=K,base=BASE,hot=HOT,alpha=ALPHA,seed=SEED,hashes=hashes,
                torch=str(torch.__version__),transformers=transformers.__version__,python=platform.python_version(),
                cuda=torch.version.cuda, gpu=torch.cuda.get_device_name(),gpu_count=torch.cuda.device_count())
    path = args.out/'manifest.json'
    if path.is_file() and json.loads(path.read_text())!=desc:
        raise RuntimeError("Profile, code or device changed. Use a fresh output directory.")
    if not path.is_file() and any(args.out.iterdir()):
        raise RuntimeError("Need an empty directory or matching manifest")
    save(path,desc)
    start = time.monotonic()
    e=load_model(args.model_dir)
    vec=vectors(e)
    state=args.out/'prefixes.json'
    if not state.exists():
        save(state,native_prefixes(e,items))
    examples=json.loads(state.read_text())
    assert [r['task'] for r in examples]==items
    print('Cuts', {e['task']['id']:len(e['pre']) for e in examples},flush=True)
    for ex in examples:
        key = ex['task']['id']
        dest = args.out/(key+'.json.gz')
        marker = args.out/(key+'.sha256')
        if marker.is_file():
            assert sha(dest.read_bytes())==marker.read_text().strip()
            continue
        result=branch(e,ex,vec,draws)
        assert result["history"]==ex
        raw=gzip.compress(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode(),mtime=0)
        dest.write_bytes(raw)
        marker.write_text(sha(raw)+'\n')
        print(key,len(result["records"]),"rows",round(time.monotonic()-start,1),"s elapsed",
              round(torch.cuda.max_memory_reserved()/1e9,2),"GB peak reserved",flush=True)
    print("COMPLETE", n*draws*len(ARMS), flush=True)

if __name__=="__main__":
    gpu_lock = Path(os.environ.get("STUDY_SCRATCH_ROOT","/tmp"))/"research-gpu.lock"
    gpu_lock.parent.mkdir(exist_ok=True,parents=True)
    with gpu_lock.open('a') as lock, torch.inference_mode():
        fcntl.flock(lock,fcntl.LOCK_EX)
        main()

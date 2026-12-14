"""Counterbalance answer mapping; the task, history and quoted clauses never move."""
from collections import defaultdict
import torch
from paradox_study.core import checked
from .common import CONFIG, ROOT, DEVICE, Engine, digest

class Reader:
    def __init__(self,name):
        self.engine=Engine(CONFIG,name)
        self.name=name
        self.rubric=(ROOT/"prompts/revisit/reviewer.txt").read_text().strip()
        self.codes=[]
        for c in "ABCDEFGH":
            enc=[self.engine.tok.encode(s,add_special_tokens=False) for s in (c," "+c)]
            self.codes.append(sorted({x[0] for x in enc if len(x)==1}))

    @torch.inference_mode()
    def ballots(self, questions):
        prepared=[]
        output=[None]*(len(questions)*2)
        for i,(body,opts) in enumerate(questions):
            for rev in (0,1):
                ordered=list(opts.items())[::(-1 if rev else 1)]
                prompt=self.rubric+"\n"+body+"\n"+"\n".join(chr(65+j)+". "+v for j,(_,v) in enumerate(ordered))+"\nOne letter:"
                ids=self.engine.chat([{"role":"user","content":prompt}],False)
                index=2*i+rev
                if len(ids)>CONFIG["context"]-1:
                    output[index]={"choice":"uncertain","reason":"outside context"}
                else:
                    prepared.append((len(ids),index,ids,[k for k,_ in ordered],digest(prompt.encode())))
        prepared.sort(key=lambda x:x[0])
        n=0
        while n<len(prepared):
            longest=prepared[n][0]
            end=n+1
            while end<len(prepared) and end-n<8 and prepared[end][0]*(end-n+1)<=5600:
                end+=1
            batch=prepared[n:end]
            width=batch[-1][0]
            tok=self.engine.tok
            pad=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
            ids=torch.full((len(batch),width),pad,dtype=torch.long,device=DEVICE)
            mask=torch.zeros_like(ids)
            for j,(size,_,token,_,_) in enumerate(batch):
                ids[j,-size:]=torch.tensor(token,device=DEVICE)
                mask[j,-size:]=1
            positions=(mask.cumsum(-1)-1).clamp_min(0)
            logits=checked(self.engine.model(input_ids=ids,attention_mask=mask,position_ids=positions,
                            use_cache=False,logits_to_keep=1).logits)[:,-1].float()
            for j,(size,index,_,keys,sha) in enumerate(batch):
                score=torch.stack([torch.logsumexp(logits[j,self.codes[k]],0) for k in range(len(keys))])
                output[index]=dict(choice=keys[int(score.argmax())],order=keys,sha256=sha,
                                   confidence=round(float(score.softmax(0).max()),5),input_tokens=size)
            n=end
        return [output[i:i+2] for i in range(0,len(output),2)]

"""Online similarity to any earlier idea. Only final answers enter the detector."""
import json
from pathlib import Path
import design_direction as cfg


def clean(s):
    return " ".join(s.replace("**","").split())


class Reader:
    def __init__(self,model):
        from transformers import AutoTokenizer, AutoModel
        model=Path(model)
        info=json.loads((cfg.HERE/"encoder.json").read_text())
        for n,h in info["sha256"].items():
            assert cfg.core.sha((model/n).read_bytes())==h,n
        self.tok=AutoTokenizer.from_pretrained(model,local_files_only=True)
        self.net=AutoModel.from_pretrained(model,local_files_only=True).eval().cpu()
        self.cache={}
        self.add(list(cfg.BENEFITS.values()))

    def add(self,texts):
        import torch
        todo=sorted(set(map(clean,texts))-self.cache.keys())
        for i in range(0,len(todo),64):
            group=todo[i:i+64]
            batch=self.tok(group,padding=True,return_tensors="pt")
            assert batch["input_ids"].shape[1]<=256
            mask=batch["attention_mask"].unsqueeze(-1)
            with torch.inference_mode():
                x=self.net(**batch).last_hidden_state
                v=torch.nn.functional.normalize((x*mask).sum(1)/mask.sum(1),dim=-1)
            self.cache.update(zip(group,v.numpy(),strict=True))

    def compare(self,past,text):
        v=self.cache[clean(text)]
        scores=[round(min(1.,float(v@self.cache[clean(s)])),6) for s in past]
        coverage={k:round(max(float(self.cache[clean(x)]@self.cache[cue]) for x in [*past,text]),6)
                  for k,cue in cfg.BENEFITS.items()}
        return dict(score=max(scores),nearest=scores.index(max(scores)),previous=scores[-1],coverage=coverage)

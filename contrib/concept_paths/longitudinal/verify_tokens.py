"""Re-decode all stored segments and rejoin unfinished answers using the Qwen tokenizer."""
import argparse
from pathlib import Path

import plan
from plan import HERE, PILOT
from records import checked
from reading import recovered


def verify(folder, model):
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(model, local_files_only=True)
    data = checked(folder)
    prev = plan.read(PILOT)
    eos = set(plan.manifest(folder)["eos"])
    def decode(ids):
        return tok.decode(ids[:-1] if ids[-1] in eos else ids,
                          skip_special_tokens=False, clean_up_tokenization_spaces=False)
    count = 0
    def check(item):
        nonlocal count
        assert decode(item["tokens"]).strip() == item["text"]
        count += 1
    for k,b in data.items():
        for old,r in zip(prev[k]["records"], b["initial"], strict=True):
            ext = r["extension"]
            if ext:
                check(ext)
            full = decode(old["tokens"]+(ext["tokens"] if ext else []))
            assert full.startswith(old["text"])
            assert full.split("</think>",1)[1].strip() == r["answer"]
        for p in b["paths"]:
            for item in p["turns"]+p["probes"]:
                check(item)
    import copy_control
    for item in copy_control.load(folder).values():
        check(item)
    for item in recovered(folder,data).values():
        check(item)
    print(count,"generated token sequences and",sum(len(b["initial"]) for b in data.values()),"assembled answers match.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=HERE/"data")
    parser.add_argument("--model-dir", type=Path, required=True)
    args = parser.parse_args()
    verify(args.folder,args.model_dir)

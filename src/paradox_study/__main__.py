import argparse
from pathlib import Path
from .core import as_json, gpu


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--phase", required=True)
    p.add_argument("--config", default="configs/study.json")
    p.add_argument("--device", required=True, choices=["cuda:0"])
    p.add_argument("--resume", action="store_true", required=True)
    a = p.parse_args()
    cfg = as_json(Path(a.config))
    gpu(cfg)
    from importlib import import_module
    import_module("paradox_study." + a.phase).run(cfg)


if __name__ == "__main__":
    main()

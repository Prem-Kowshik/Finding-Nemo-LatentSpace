import argparse
import gc
from pathlib import Path

from .common import ROOT, read_jsonl
from .corpus import validate


def main():
    parser = argparse.ArgumentParser(description="Controlled synthetic Nemo study; no paid inference")
    parser.add_argument("action", choices=["run", "analyze", "intervene"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model", default="all")
    parser.add_argument("--cache", default="/workspace/nemo-cache")
    parser.add_argument("--threads", type=int, default=None)
    parser.add_argument("--max-new-tokens", type=int, default=None)
    parser.add_argument("--intervene", action="store_true")
    args = parser.parse_args()
    from .runtime import get_models, run_one
    from .analysis import analyze
    from .intervention import run_interventions, resume_interventions
    corpus = read_jsonl(ROOT / "data/corpus.jsonl")
    validate(corpus)
    specs = [s for s in get_models() if args.model in ["all", s["key"]]]
    if not specs:
        parser.error("Unknown model key")
    for spec in specs:
        out = args.out / spec["key"]
        if args.action == "intervene":
            resume_interventions(spec, corpus, out, args.cache, args.threads, args.max_new_tokens)
            gc.collect()
            continue
        if args.action == "run":
            runner = run_one(spec, corpus, out, args.cache, args.threads if args.threads is not None else 4,
                             args.max_new_tokens if args.max_new_tokens is not None else 32)
        analyze(out, corpus)
        if args.action == "run":
            if args.intervene:
                run_interventions(runner, corpus, out, args.max_new_tokens)
            del runner
            gc.collect()


if __name__ == "__main__":
    main()

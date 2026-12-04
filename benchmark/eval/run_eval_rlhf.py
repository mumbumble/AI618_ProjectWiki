"""run_eval.py with the two RLHF-style correctors of projectwiki/models/preference_rlhf.py added.

    python benchmark/eval/run_eval_rlhf.py                                # + align-kl, best-of-n-rm (default beta)
    python benchmark/eval/run_eval_rlhf.py --betas 0.1 0.25 0.5 1 2      # + a variant of each per KL weight beta
    (run_eval.py's own options, --seeds and --budgets, work as before)   # -> runs/bench/results/RESULTS.md

The methods are added to preference.CORRECTORS for this run only, so preference.py itself is unchanged.
Lecture links and results: docs/PREFERENCE_METHODS.md.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from projectwiki.models import preference  # noqa: E402
from projectwiki.models.preference_rlhf import KLAlignCorrector, RewardBestOfNCorrector  # noqa: E402


def at_beta(cls, beta):
    return type(f"{cls.__name__}_{beta:g}", (cls,), {"__init__": lambda self, cfg: cls.__init__(self, cfg, beta=beta)})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--betas", type=float, nargs="+", default=[])
    args, rest = ap.parse_known_args()
    preference.CORRECTORS["align-kl"] = KLAlignCorrector
    preference.CORRECTORS["best-of-n-rm"] = RewardBestOfNCorrector
    for b in args.betas:
        preference.CORRECTORS[f"align-kl@{b:g}"] = at_beta(KLAlignCorrector, b)
        preference.CORRECTORS[f"best-of-n-rm@{b:g}"] = at_beta(RewardBestOfNCorrector, b)
    import run_eval
    sys.argv = [sys.argv[0]] + rest
    run_eval.main()

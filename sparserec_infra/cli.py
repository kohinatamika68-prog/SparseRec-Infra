"""Command-line entry point for the SparseRec Infra local prototype."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Sequence

from .workflow import run_demo, verify_artifact_manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sparserec-infra",
        description="Run the synthetic SparseRec Infra governance demonstration.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="run the six-Agent local workflow")
    demo.add_argument(
        "--scenario",
        choices=["negative-transfer", "safe"],
        default="negative-transfer",
    )
    demo.add_argument("--seed", type=int, default=20260730)
    demo.add_argument("--out", type=Path, required=True)
    demo.add_argument("--policy", type=Path)

    verify = subparsers.add_parser("verify", help="verify generated artifact hashes")
    verify.add_argument("--run", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "demo":
        result = run_demo(
            out_dir=args.out,
            seed=args.seed,
            scenario=args.scenario,
            policy_path=args.policy,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0 if result["artifact_verification"]["ok"] else 2

    result = verify_artifact_manifest(args.run)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

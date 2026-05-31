import argparse
import os
import sys

from fuzzer.engine import FuzzEngine
from fuzzer.runner import TargetRunner


def main():
    parser = argparse.ArgumentParser(
        description="SmartFuzz - Format-Aware Fuzzing Tool"
    )
    sub = parser.add_subparsers(dest="command")

    fuzz = sub.add_parser("fuzz", help="Run fuzzer against target")
    fuzz.add_argument("--target", required=True, help="Path to target binary")
    fuzz.add_argument("--seeds", default="seeds", help="Directory of seed inputs")
    fuzz.add_argument(
        "--iterations", type=int, default=5000, help="Number of fuzz iterations"
    )
    fuzz.add_argument(
        "--timeout", type=float, default=5.0, help="Timeout per run (seconds)"
    )
    fuzz.add_argument(
        "--json", action="store_true", help="Enable JSON format-aware mutations"
    )
    fuzz.add_argument(
        "--arg-mode",
        action="store_true",
        help="Pass input as CLI argument instead of stdin",
    )
    fuzz.add_argument(
        "--crash-dir", default="crashes", help="Directory to save crash testcases"
    )
    fuzz.add_argument("--output", default="report.html", help="HTML report output path")

    replay = sub.add_parser("replay", help="Replay a crash testcase")
    replay.add_argument("--target", required=True, help="Path to target binary")
    replay.add_argument("--testcase", required=True, help="Path to crash testcase file")
    replay.add_argument("--timeout", type=float, default=5.0)

    args = parser.parse_args()

    if args.command == "fuzz":
        print(f"SmartFuzz: targeting {args.target}")
        print(
            f"  Seeds: {args.seeds} | Iterations: {args.iterations} | JSON-aware: {args.json}"
        )
        print(f"  Crash dir: {args.crash_dir}\n")

        engine = FuzzEngine(
            target=args.target,
            seed_dir=args.seeds,
            iterations=args.iterations,
            timeout=args.timeout,
            is_json=args.json,
            arg_mode=args.arg_mode,
            crash_dir=args.crash_dir,
        )
        report_path = engine.run()
        print(f"\nReport saved: {report_path}")

    elif args.command == "replay":
        runner = TargetRunner(args.target, timeout=args.timeout)
        result = runner.replay(args.testcase)
        if result:
            print(f"Crash reproduced: {result.signal_name} (rc={result.returncode})")
            print(f"Severity: {result.severity}")
            if result.stderr:
                print(f"Stderr:\n{result.stderr[:500]}")
        else:
            print("No crash detected during replay.")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()

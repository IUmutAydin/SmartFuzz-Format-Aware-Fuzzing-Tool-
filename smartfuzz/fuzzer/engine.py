import random
import time
import sys

from fuzzer.mutators import mutate, load_seeds
from fuzzer.runner import TargetRunner
from fuzzer.reporter import generate_report


class FuzzEngine:
    def __init__(
        self,
        target: str,
        seed_dir: str,
        iterations: int = 5000,
        timeout: float = 5.0,
        is_json: bool = False,
        arg_mode: bool = False,
        crash_dir: str = "crashes",
    ):
        self.iterations = iterations
        self.is_json = is_json
        self.crash_dir = crash_dir
        self.seeds = load_seeds(seed_dir)
        self.runner = TargetRunner(target, timeout=timeout, arg_mode=arg_mode)

        if not self.seeds:
            self.seeds = [b"AAAA"]

    def _pick_seed(self) -> bytes:
        if self.runner.crashes and random.random() < 0.3:
            return random.choice(self.runner.crashes).input_data
        return random.choice(self.seeds)

    def run(self, verbose: bool = True) -> str:
        start = time.time()
        unique_crashes = set()

        for i in range(1, self.iterations + 1):
            seed = self._pick_seed()
            mutated = mutate(seed, is_json=self.is_json)
            result = self.runner.run(mutated, crash_dir=self.crash_dir)

            if result and result.returncode not in unique_crashes:
                unique_crashes.add(result.returncode)
                if verbose:
                    print(
                        f"  [{result.severity}] {result.signal_name} (rc={result.returncode}) "
                        f"size={len(mutated)} @ iteration {i}"
                    )

            if verbose and i % 500 == 0:
                elapsed = time.time() - start
                print(
                    f"  [{i}/{self.iterations}] runs={self.runner.total_runs} "
                    f"crashes={len(self.runner.crashes)} "
                    f"elapsed={elapsed:.1f}s"
                )

        elapsed = time.time() - start
        report_path = generate_report(self.runner, elapsed)
        self._print_summary(elapsed)
        return report_path

    def _print_summary(self, elapsed: float):
        c = self.runner.crashes
        print("\n" + "=" * 50)
        print("FUZZING COMPLETE")
        print(f"  Total inputs sent : {self.runner.total_runs}")
        print(f"  Total crashes     : {len(c)}")
        print(f"  Critical          : {sum(1 for x in c if x.severity == 'CRITICAL')}")
        print(f"  Medium            : {sum(1 for x in c if x.severity == 'MEDIUM')}")
        print(f"  Low               : {sum(1 for x in c if x.severity == 'LOW')}")
        print(f"  Elapsed           : {elapsed:.1f}s")
        print("=" * 50)

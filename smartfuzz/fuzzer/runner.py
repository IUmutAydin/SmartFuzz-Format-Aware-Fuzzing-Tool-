import subprocess
import os
import tempfile
import time

CRASH_SIGNALS = {
    -signal: name
    for signal, name in {
        2: "SIGINT",
        6: "SIGABRT",
        9: "SIGKILL",
        11: "SIGSEGV",
        13: "SIGPIPE",
        14: "SIGALRM",
        15: "SIGTERM",
    }.items()
}


class CrashResult:
    def __init__(
        self, input_data: bytes, returncode: int, stderr: str, testcase_path: str
    ):
        self.input_data = input_data
        self.returncode = returncode
        self.stderr = stderr
        self.testcase_path = testcase_path
        self.signal_name = CRASH_SIGNALS.get(returncode, f"EXIT_{abs(returncode)}")
        self.severity = self._classify()

    def _classify(self) -> str:
        if self.returncode in (-11, -9):
            return "CRITICAL"
        elif self.returncode in (-6, -2):
            return "MEDIUM"
        else:
            return "LOW"

    def to_dict(self) -> dict:
        return {
            "signal": self.signal_name,
            "returncode": self.returncode,
            "severity": self.severity,
            "stderr_preview": self.stderr[:500] if self.stderr else "",
            "testcase_path": self.testcase_path,
            "input_size": len(self.input_data),
        }


class TargetRunner:
    def __init__(self, target_path: str, timeout: float = 5.0, arg_mode: bool = False):
        self.target_path = target_path
        self.timeout = timeout
        self.arg_mode = arg_mode
        self.total_runs = 0
        self.crashes: list[CrashResult] = []

    def run(self, input_data: bytes, crash_dir: str = "crashes") -> CrashResult | None:
        self.total_runs += 1

        try:
            if self.arg_mode:
                proc = subprocess.run(
                    [self.target_path, input_data.decode(errors="replace")],
                    capture_output=True,
                    timeout=self.timeout,
                )
            else:
                proc = subprocess.run(
                    [self.target_path],
                    input=input_data,
                    capture_output=True,
                    timeout=self.timeout,
                )
            returncode = proc.returncode
            stderr = proc.stderr.decode(errors="replace")
        except subprocess.TimeoutExpired:
            return None
        except Exception as e:
            return None

        if returncode != 0:
            os.makedirs(crash_dir, exist_ok=True)
            idx = len(self.crashes) + 1
            tc_path = os.path.join(crash_dir, f"crash_{idx:04d}.bin")
            with open(tc_path, "wb") as f:
                f.write(input_data)
            result = CrashResult(input_data, returncode, stderr, tc_path)
            self.crashes.append(result)
            return result

        return None

    def replay(self, testcase_path: str) -> CrashResult | None:
        with open(testcase_path, "rb") as f:
            data = f.read()
        return self.run(data, crash_dir=os.path.dirname(testcase_path))

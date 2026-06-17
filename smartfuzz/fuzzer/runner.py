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

# Windows crash returncodes are positive NTSTATUS values (on Linux a crash is
# reported as a *negative* signal number above). Both families live in the
# same lookup dict so the rest of the code stays platform agnostic.
CRASH_SIGNALS.update(
    {
        3221225477: "SIGSEGV",  # 0xC0000005 STATUS_ACCESS_VIOLATION
        3221225675: "SIGILL",  # 0xC000001D STATUS_ILLEGAL_INSTRUCTION
        3221225725: "SIGSEGV",  # 0xC00000FD STATUS_STACK_OVERFLOW
        3221226505: "SIGABRT",  # 0xC0000409 STATUS_STACK_BUFFER_OVERRUN
    }
)

# Sentinel returncode used when the target hangs (hits the timeout). It is NOT
# registered in CRASH_SIGNALS because -1 collides with SIGHUP on Unix; the
# signal name is injected explicitly via signal_name_override instead.
HANG_RETURNCODE = -1
HANG_SIGNAL_NAME = "HANG"


class CrashResult:
    def __init__(
        self,
        input_data: bytes,
        returncode: int,
        stderr: str,
        testcase_path: str,
        signal_name_override: str | None = None,
    ):
        self.input_data = input_data
        self.returncode = returncode
        self.stderr = stderr
        self.testcase_path = testcase_path
        if signal_name_override is not None:
            self.signal_name = signal_name_override
        else:
            self.signal_name = CRASH_SIGNALS.get(returncode, f"EXIT_{abs(returncode)}")
        self.severity = self._classify()

    def _classify(self) -> str:
        # A hung process is a Denial-of-Service vulnerability (AFL/libFuzzer
        # also count hangs as faults), but less severe than memory corruption.
        if self.signal_name == HANG_SIGNAL_NAME:
            return "MEDIUM"
        # Memory-safety violations — both the Linux signal numbers and the
        # equivalent Windows NTSTATUS codes.
        if self.returncode in (
            -11,  # SIGSEGV  (Linux)
            -9,  # SIGKILL  (Linux)
            3221225477,  # 0xC0000005 STATUS_ACCESS_VIOLATION
            3221225725,  # 0xC00000FD STATUS_STACK_OVERFLOW
        ):
            return "CRITICAL"
        if self.returncode in (
            -6,  # SIGABRT (Linux)
            -2,  # SIGINT  (Linux)
            3221226505,  # 0xC0000409 STATUS_STACK_BUFFER_OVERRUN
        ):
            return "MEDIUM"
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

    def _save_crash(
        self,
        input_data: bytes,
        returncode: int,
        stderr: str,
        crash_dir: str,
        signal_name_override: str | None = None,
    ) -> CrashResult:
        """Persist a crash testcase to disk and register it on this runner."""
        os.makedirs(crash_dir, exist_ok=True)
        idx = len(self.crashes) + 1
        tc_path = os.path.join(crash_dir, f"crash_{idx:04d}.bin")
        with open(tc_path, "wb") as f:
            f.write(input_data)
        result = CrashResult(
            input_data, returncode, stderr, tc_path, signal_name_override
        )
        self.crashes.append(result)
        return result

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
            # A hang is a fault too (Denial of Service). AFL/libFuzzer treat
            # hangs as crashes, so we record one instead of silently dropping
            # the testcase — previously the timeout path returned None and the
            # crash was lost.
            return self._save_crash(
                input_data,
                HANG_RETURNCODE,
                f"Process hung (timeout after {self.timeout}s)",
                crash_dir,
                signal_name_override=HANG_SIGNAL_NAME,
            )
        except Exception:
            return None

        if returncode != 0:
            return self._save_crash(input_data, returncode, stderr, crash_dir)

        return None

    def replay(self, testcase_path: str) -> CrashResult | None:
        with open(testcase_path, "rb") as f:
            data = f.read()
        return self.run(data, crash_dir=os.path.dirname(testcase_path))

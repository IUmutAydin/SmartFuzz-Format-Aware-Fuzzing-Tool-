import os
import pytest

from fuzzer.runner import TargetRunner, CrashResult


class TestCrashResult:
    def test_critical_severity(self):
        cr = CrashResult(b"data", -11, "segfault", "crash_001.bin")
        assert cr.severity == "CRITICAL"
        assert cr.signal_name == "SIGSEGV"

    def test_medium_severity(self):
        cr = CrashResult(b"data", -6, "abort", "crash_002.bin")
        assert cr.severity == "MEDIUM"
        assert cr.signal_name == "SIGABRT"

    def test_low_severity(self):
        cr = CrashResult(b"data", 1, "error", "crash_003.bin")
        assert cr.severity == "LOW"

    def test_to_dict(self):
        cr = CrashResult(b"data", -11, "err", "crash.bin")
        d = cr.to_dict()
        assert "severity" in d
        assert "signal" in d
        assert "input_size" in d
        assert d["input_size"] == 4


class TestTargetRunner:
    def test_normal_exit_no_crash(self, tmp_path):
        runner = TargetRunner("python", timeout=5.0)
        input_data = b"import sys; sys.exit(0)\n"
        result = runner.run(input_data, crash_dir=str(tmp_path))
        assert result is None

    def test_nonzero_exit_is_crash(self, tmp_path):
        runner = TargetRunner("python", timeout=5.0)
        input_data = b"import sys; sys.exit(1)\n"
        result = runner.run(input_data, crash_dir=str(tmp_path))
        assert result is not None
        assert result.returncode == 1

    def test_crashes_collected(self, tmp_path):
        runner = TargetRunner("python", timeout=5.0)
        runner.run(b"import sys; sys.exit(1)\n", crash_dir=str(tmp_path))
        runner.run(b"import sys; sys.exit(0)\n", crash_dir=str(tmp_path))
        assert len(runner.crashes) == 1

    def test_total_runs_incremented(self, tmp_path):
        runner = TargetRunner("python", timeout=5.0)
        runner.run(b"pass\n", crash_dir=str(tmp_path))
        runner.run(b"pass\n", crash_dir=str(tmp_path))
        assert runner.total_runs == 2

    def test_timeout_is_hang_crash(self, tmp_path):
        # A hang (timeout) is a Denial-of-Service fault and must be recorded
        # as a crash, not silently dropped (consistent with AFL/libFuzzer).
        runner = TargetRunner("python", timeout=0.5)
        input_data = b"import time; time.sleep(10)\n"
        result = runner.run(input_data, crash_dir=str(tmp_path))
        assert result is not None
        assert result.returncode == -1
        assert result.signal_name == "HANG"
        assert result.severity == "MEDIUM"
        assert len(runner.crashes) == 1

    def test_crash_file_saved(self, tmp_path):
        runner = TargetRunner("python", timeout=5.0)
        runner.run(b"import sys; sys.exit(1)\n", crash_dir=str(tmp_path))
        files = os.listdir(str(tmp_path))
        assert len(files) == 1
        assert files[0].startswith("crash_")

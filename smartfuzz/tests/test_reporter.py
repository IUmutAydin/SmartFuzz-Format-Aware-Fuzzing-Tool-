import os
import pytest

from fuzzer.reporter import generate_report
from fuzzer.runner import TargetRunner, CrashResult


class TestReportGeneration:
    def test_generates_html_file(self, tmp_path):
        runner = TargetRunner("python")
        runner.total_runs = 100
        runner.crashes.append(
            CrashResult(b"A" * 100, -11, "Segmentation fault", "crash_001.bin")
        )
        output = str(tmp_path / "report.html")
        path = generate_report(runner, 5.3, output_path=output)
        assert os.path.exists(path)
        with open(path) as f:
            content = f.read()
        assert "100" in content
        assert "CRITICAL" in content

    def test_empty_crashes(self, tmp_path):
        runner = TargetRunner("python")
        runner.total_runs = 50
        output = str(tmp_path / "report.html")
        path = generate_report(runner, 2.0, output_path=output)
        assert os.path.exists(path)
        with open(path) as f:
            content = f.read()
        assert "50" in content
        assert "0" in content

    def test_multiple_crashes(self, tmp_path):
        runner = TargetRunner("python")
        runner.total_runs = 1000
        runner.crashes.append(CrashResult(b"data1", -11, "sigsegv", "c1.bin"))
        runner.crashes.append(CrashResult(b"data2", -6, "sigabrt", "c2.bin"))
        runner.crashes.append(CrashResult(b"data3", 1, "exit1", "c3.bin"))
        output = str(tmp_path / "report.html")
        path = generate_report(runner, 10.0, output_path=output)
        with open(path) as f:
            content = f.read()
        assert "CRITICAL" in content
        assert "MEDIUM" in content
        assert "LOW" in content

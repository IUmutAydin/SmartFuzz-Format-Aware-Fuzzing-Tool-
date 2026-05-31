import os
import pytest

from fuzzer.engine import FuzzEngine


class TestFuzzEngine:
    def test_init_default_seed(self, tmp_path):
        engine = FuzzEngine(
            target="python",
            seed_dir=str(tmp_path / "noexist"),
            iterations=5,
            timeout=2.0,
        )
        assert len(engine.seeds) >= 1

    def test_init_with_seeds(self, tmp_path):
        seed_dir = tmp_path / "seeds"
        seed_dir.mkdir()
        (seed_dir / "test.txt").write_bytes(b"sample seed data")
        engine = FuzzEngine(
            target="python",
            seed_dir=str(seed_dir),
            iterations=3,
            timeout=2.0,
        )
        assert len(engine.seeds) == 1

    def test_run_returns_report_path(self, tmp_path):
        crash_dir = tmp_path / "crashes"
        crash_dir.mkdir()
        report_path = str(tmp_path / "report.html")
        engine = FuzzEngine(
            target="python",
            seed_dir=str(tmp_path),
            iterations=5,
            timeout=2.0,
            crash_dir=str(crash_dir),
        )
        result = engine.run(verbose=False)
        assert os.path.exists(result)

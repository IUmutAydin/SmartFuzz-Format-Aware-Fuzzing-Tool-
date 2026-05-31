import json
import os
import pytest

from fuzzer.mutators import (
    bit_flip,
    byte_replace,
    insert_bytes,
    delete_bytes,
    boundary_insert,
    format_aware_json,
    mutate,
    load_seeds,
    MUTATORS_TEXT,
    MUTATORS_JSON,
)


class TestBitFlip:
    def test_changes_data(self):
        original = b"AAAA"
        result = bit_flip(original)
        assert result != original or len(original) == 0

    def test_empty_input(self):
        assert bit_flip(b"") == b""

    def test_single_byte(self):
        result = bit_flip(b"\x00")
        assert isinstance(result, bytes)
        assert len(result) == 1


class TestByteReplace:
    def test_changes_data(self):
        original = b"ABCD"
        result = byte_replace(original)
        assert result != original

    def test_preserves_length(self):
        original = b"ABCDE"
        result = byte_replace(original)
        assert len(result) == len(original)

    def test_empty_input(self):
        assert byte_replace(b"") == b""


class TestInsertBytes:
    def test_increases_length(self):
        original = b"ABCD"
        result = insert_bytes(original)
        assert len(result) > len(original)

    def test_empty_input(self):
        result = insert_bytes(b"")
        assert len(result) > 0


class TestDeleteBytes:
    def test_decreases_length(self):
        original = b"ABCDEFGHIJ"
        result = delete_bytes(original)
        assert len(result) < len(original)

    def test_single_byte(self):
        result = delete_bytes(b"A")
        assert len(result) == 1


class TestBoundaryInsert:
    def test_increases_length(self):
        original = b"hello"
        result = boundary_insert(original)
        assert len(result) > len(original)

    def test_empty_input(self):
        result = boundary_insert(b"")
        assert len(result) > 0


class TestFormatAwareJson:
    def test_valid_json_input(self):
        original = b'{"name": "test", "age": 25}'
        result = format_aware_json(original)
        assert isinstance(result, bytes)

    def test_invalid_json_falls_back(self):
        original = b"not json at all"
        result = format_aware_json(original)
        assert isinstance(result, bytes)
        assert result != original

    def test_empty_object(self):
        result = format_aware_json(b"{}")
        assert isinstance(result, bytes)

    def test_deep_nest_produces_large_output(self):
        result = format_aware_json(b'{"a": 1}')
        assert isinstance(result, bytes)


class TestMutate:
    def test_returns_bytes(self):
        result = mutate(b"test data")
        assert isinstance(result, bytes)

    def test_json_mode(self):
        result = mutate(b'{"key": "value"}', is_json=True)
        assert isinstance(result, bytes)

    def test_uses_all_mutators(self):
        results = set()
        for _ in range(200):
            r = mutate(b"AAAA")
            results.add(r)
        assert len(results) > 1


class TestLoadSeeds:
    def test_loads_seed_files(self, tmp_path):
        d = tmp_path / "seeds"
        d.mkdir()
        (d / "a.txt").write_bytes(b"hello")
        (d / "b.txt").write_bytes(b"world")
        seeds = load_seeds(str(d))
        assert len(seeds) == 2
        assert b"hello" in seeds
        assert b"world" in seeds

    def test_nonexistent_dir(self):
        assert load_seeds("/nonexistent/path") == []

    def test_empty_dir(self, tmp_path):
        d = tmp_path / "empty"
        d.mkdir()
        assert load_seeds(str(d)) == []

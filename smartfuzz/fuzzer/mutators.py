import json
import random
import struct
import os

BOUNDARY_VALUES = [
    b"",
    b"\x00",
    b"\xff",
    b"\xfe\xff",
    b"A" * 256,
    b"A" * 1024,
    b"A" * 4096,
    b"\x00" * 256,
    b"-1",
    b"0",
    b"2147483647",
    b"-2147483648",
    b"NaN",
    b"Infinity",
    b"-Infinity",
    b"''",
    b'""',
]


def bit_flip(data: bytes) -> bytes:
    buf = bytearray(data)
    if not buf:
        return bytes(buf)
    pos = random.randint(0, len(buf) - 1)
    bit = 1 << random.randint(0, 7)
    buf[pos] ^= bit
    return bytes(buf)


def byte_replace(data: bytes) -> bytes:
    buf = bytearray(data)
    if not buf:
        return bytes(buf)
    pos = random.randint(0, len(buf) - 1)
    buf[pos] = random.randint(0, 255)
    return bytes(buf)


def insert_bytes(data: bytes) -> bytes:
    pos = random.randint(0, max(len(data), 1))
    payload = bytes([random.randint(0, 255) for _ in range(random.randint(1, 16))])
    return data[:pos] + payload + data[pos:]


def delete_bytes(data: bytes) -> bytes:
    if len(data) <= 1:
        return data
    pos = random.randint(0, len(data) - 1)
    length = random.randint(1, min(16, len(data) - pos))
    return data[:pos] + data[pos + length :]


def boundary_insert(data: bytes) -> bytes:
    val = random.choice(BOUNDARY_VALUES)
    pos = random.randint(0, max(len(data), 1))
    return data[:pos] + val + data[pos:]


def format_aware_json(data: bytes) -> bytes:
    try:
        obj = json.loads(data)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return bit_flip(data)

    strategies = [
        _json_flip_type,
        _json_duplicate_keys,
        _json_deep_nest,
        _json_null_values,
        _json_huge_string,
    ]
    return random.choice(strategies)(obj)


def _json_flip_type(obj):
    key = random.choice(list(obj.keys())) if isinstance(obj, dict) and obj else None
    if key is None:
        return json.dumps(obj).encode()
    val = obj[key]
    if isinstance(val, str):
        obj[key] = random.randint(-999999, 999999)
    elif isinstance(val, int):
        obj[key] = "A" * random.randint(100, 10000)
    elif isinstance(val, list):
        obj[key] = None
    elif isinstance(val, bool):
        obj[key] = "INVALID_BOOLEAN"
    return json.dumps(obj).encode()


def _json_duplicate_keys(obj):
    if not isinstance(obj, dict) or not obj:
        return json.dumps(obj).encode()
    key = random.choice(list(obj.keys()))
    raw = '{"' + key + '": 1, "' + key + '": 2}'
    return raw.encode()


def _json_deep_nest(obj):
    depth = random.randint(50, 200)
    nested = "a"
    for _ in range(depth):
        nested = {"a": nested}
    if isinstance(obj, dict) and obj:
        key = random.choice(list(obj.keys()))
        obj[key] = nested
    return json.dumps(obj).encode()


def _json_null_values(obj):
    if isinstance(obj, dict):
        for k in obj:
            if random.random() < 0.5:
                obj[k] = None
    return json.dumps(obj).encode()


def _json_huge_string(obj):
    if isinstance(obj, dict) and obj:
        key = random.choice(list(obj.keys()))
        obj[key] = "X" * random.randint(10000, 100000)
    return json.dumps(obj).encode()


MUTATORS_TEXT = [bit_flip, byte_replace, insert_bytes, delete_bytes, boundary_insert]
MUTATORS_JSON = MUTATORS_TEXT + [format_aware_json]


def mutate(data: bytes, is_json: bool = False) -> bytes:
    pool = MUTATORS_JSON if is_json else MUTATORS_TEXT
    fn = random.choice(pool)
    return fn(data)


def load_seeds(seed_dir: str) -> list[bytes]:
    seeds = []
    if not os.path.isdir(seed_dir):
        return seeds
    for fname in sorted(os.listdir(seed_dir)):
        fpath = os.path.join(seed_dir, fname)
        if os.path.isfile(fpath):
            with open(fpath, "rb") as f:
                seeds.append(f.read())
    return seeds

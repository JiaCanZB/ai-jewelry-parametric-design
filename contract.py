"""Offline synthetic design contract. No manufacturing output."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("duplicate field")
    return data


def plan(data):
    dims = {"length", "width", "height"}
    fields = {"project", "template", "unit", "source", "mode", "color"}
    if type(data) is not dict or not fields <= data.keys() <= fields | dims:
        raise ValueError("unexpected or missing field")
    if any(type(data[k]) is not str for k in fields):
        raise ValueError("expected text")
    if not re.fullmatch("demo-[a-z0-9]{1,24}", data["project"]):
        raise ValueError("invalid demo project")
    if (data["template"], data["unit"], data["source"]) != ("oval-four", "mm", "synthetic"):
        raise ValueError("unsupported template, units or origin")
    if data["color"] not in ("blue", "clear") or data["mode"] not in ("concept", "rehearsal"):
        raise ValueError("unsupported appearance or mode")
    if data["mode"] == "rehearsal" and not dims <= data.keys():
        raise ValueError("incomplete dimensions")
    normalized = dict(data)
    for key in dims & data.keys():
        x = data[key]
        if type(x) not in (int, float) or not 0 < x <= 1000 or not math.isfinite(x):
            raise ValueError("invalid " + key)
        normalized[key] = float(x)
    if {"length", "width"} <= data.keys() and data["length"] <= data["width"]:
        raise ValueError("expected major axis > minor axis")
    base = {"contract": "0.0.1", "input": normalized}
    geometry = {k: v for k, v in normalized.items() if k != "color"}
    return {**base, "revision": digest(base), "geometry": digest(["0.0.1", geometry]),
            "appearance": digest([data["project"], data["color"]]), "status": "simulation-only"}


def mock_delivery(receipt, review):
    expected = plan(receipt["input"])
    return (receipt == expected and expected["input"]["mode"] == "rehearsal"
            and review == {"project": expected["input"]["project"],
                           "revision": expected["revision"], "result": "approved"})


def record(data, root):
    receipt = plan(data)
    folder = root / data["project"]
    folder.mkdir(parents=True, exist_ok=True)
    if folder.is_symlink():
        raise ValueError("project link")
    target = folder / (receipt["revision"] + ".json")
    payload = (canonical(receipt) + "\n").encode()
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        staged = Path(tmp) / "receipt"
        staged.write_bytes(payload)
        try:
            os.link(staged, target)
        except FileExistsError:
            if target.is_symlink() or target.read_bytes() != payload:
                raise ValueError("receipt conflict")
            return "reused", target
    return "created", target


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("design", type=Path)
    cli.add_argument("--out", type=Path, default=Path("out"))
    args = cli.parse_args()
    try:
        design = json.loads(args.design.read_text(encoding="utf8"), object_pairs_hook=unique)
        print(*record(design, args.out))
    except (ValueError, OSError) as exc:
        cli.error(str(exc))

"""Offline synthetic design contract. No manufacturing output."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile


VERSION = "0.0.2"
# Synthetic UI limits only. These values are not workshop specifications.
OPTIONS = {"gap_mm": 1.0, "tilt_deg": 0.0, "accent_color": "clear",
           "finish": "polished", "layout": "single", "accent_pattern": "halo",
           "accent_rows": 1}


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
    if type(data) is not dict or not fields <= data.keys() <= fields | dims | OPTIONS.keys():
        raise ValueError("unexpected or missing field")
    if any(type(data[k]) is not str for k in fields):
        raise ValueError("expected text")
    if not re.fullmatch("demo-[a-z0-9]{1,24}", data["project"]):
        raise ValueError("invalid demo project")
    if (data["template"] not in ("oval-four", "square-four", "step-four", "round-four")
            or data["unit"] != "mm" or data["source"] != "synthetic"):
        raise ValueError("unsupported template, units or origin")
    if data["color"] not in ("blue", "clear", "green", "red") or data["mode"] not in ("concept", "rehearsal"):
        raise ValueError("unsupported appearance or mode")
    if data["mode"] == "rehearsal" and not dims <= data.keys():
        raise ValueError("incomplete dimensions")
    normalized = {**OPTIONS, **data}
    if type(normalized["accent_rows"]) is not int or not 1 <= normalized["accent_rows"] <= 3:
        raise ValueError("invalid accent_rows")
    for name, allowed in (("accent_color", ("blue", "clear", "green", "red")),
                          ("finish", ("polished", "satin")),
                          ("accent_pattern", ("halo", "spaced")),
                          ("layout", ("single", "pair"))):
        if normalized[name] not in allowed:
            raise ValueError("invalid " + name)
    for name, low, high in (("gap_mm", 0, 10), ("tilt_deg", -30, 30)):
        value = normalized[name]
        if type(value) not in (int, float) or not low <= value <= high:
            raise ValueError("invalid " + name)
        normalized[name] = float(value) or 0.0
    for key in dims & data.keys():
        x = data[key]
        if type(x) not in (int, float) or not 0 < x <= 1000 or not math.isfinite(x):
            raise ValueError("invalid " + key)
        normalized[key] = float(x)
    if {"length", "width"} <= data.keys():
        length, width = normalized["length"], normalized["width"]
        if data["template"] in ("square-four", "round-four"):
            if length != width:
                raise ValueError("expected equal axes")
        elif length <= width:
            raise ValueError("expected major axis > minor axis")
    base = {"contract": VERSION, "input": normalized}
    visual = ("color", "accent_color", "finish")
    geometry = {k: v for k, v in normalized.items() if k not in (*visual, "layout")}
    appearance = {k: normalized[k] for k in visual}
    return {**base, "revision": digest(base), "geometry": digest([VERSION, geometry]),
            "appearance": digest([VERSION, data["project"], appearance]),
            "status": "simulation-only"}


def mock_delivery(receipt, review):
    if not isinstance(receipt, dict) or "input" not in receipt:
        return False
    try:
        expected = plan(receipt["input"])
    except ValueError:
        return False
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

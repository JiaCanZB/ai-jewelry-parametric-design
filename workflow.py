"""Plan synthetic jewelry variants and shots. Never execute CAD or render jobs."""
import argparse
import json
from pathlib import Path

from contract import VERSION, digest, plan, unique


# Each role receives only its declared inputs. Dependencies precede consumers.
ROLES = {
    "stone": (("template", "length", "width", "height"), ()),
    "seat": ((), ("stone",)),
    "gallery": (("gap_mm", "tilt_deg", "accent_rows"), ("seat",)),
    "prongs": ((), ("seat", "gallery")),
    "accents": (("accent_pattern",), ("gallery",)),
    "post_back": ((), ("gallery",)),
    "assembly": ((), ("stone", "seat", "gallery", "prongs", "accents", "post_back")),
    "geometry_qa": ((), ("assembly",)),
    "engineering_candidate": ((), ("geometry_qa",)),
    "display_mesh": ((), ("assembly",)),
    "stone_shader": (("color",), ()),
    "accent_shader": (("accent_color",), ()),
    "metal_shader": (("finish",), ()),
    "look": ((), ("display_mesh", "stone_shader", "accent_shader", "metal_shader")),
}
EDITABLE = {name for names, _ in ROLES.values() for name in names} | {"layout"}
SHOTS = ("drawing", "setting", "macro", "hero")
CHECKS = ("storyboard", "materials", "motion", "still")
CAMERAS = ("front", "profile", "three-quarter", "detail")


def edit(receipt, base_revision, changes):
    if receipt != plan(receipt["input"]) or base_revision != receipt["revision"]:
        raise ValueError("stale or invalid design")
    if type(changes) is not dict or not changes or not changes.keys() <= EDITABLE:
        raise ValueError("unsupported edit")
    return plan({**receipt["input"], **changes})


def build(design, board):
    receipt = plan(design)
    d = receipt["input"]
    if d["mode"] != "rehearsal":
        raise ValueError("concept cannot enter assembly rehearsal")
    if type(board) is not dict or board.keys() != set(SHOTS):
        raise ValueError("expected four named shots")
    prefix = [VERSION, d["project"]]
    nodes = {}
    for role, (fields, parents) in ROLES.items():
        nodes[role] = digest([*prefix, role, [d[k] for k in fields],
                              [nodes[k] for k in parents]])
    first = 1
    shots = {}
    for name in SHOTS:
        config = board[name]
        if type(config) is not dict or config.keys() != {"camera", "frames"}:
            raise ValueError("invalid shot fields")
        camera, frames = config["camera"], config["frames"]
        if camera not in CAMERAS or type(frames) is not int or not 1 <= frames <= 720:
            raise ValueError("invalid camera or frame count")
        source = nodes["assembly" if name == "drawing" else "look"]
        layout = d["layout"] if name == "hero" else "single"
        key = digest([*prefix, name, source, camera, frames, layout])
        shots[name] = {"key": key, "camera": camera, "layout": layout,
                       "start": first, "end": first + frames - 1,
                       "proof_frames": sorted({first, first + (frames-1)//2, first + frames - 1})}
        first += frames
    run = digest([receipt["revision"], shots])
    branches = {
        "presentation": {"source": nodes["assembly"], "mesh": nodes["display_mesh"],
                         "state": "planned-only"},
        "engineering": {"source": nodes["assembly"], "candidate": nodes["engineering_candidate"],
                        "state": "blocked", "missing": ["measured_stone", "process_profile",
                        "independent_qa", "export_readback", "professional_release"]},
    }
    return {"project": d["project"], "revision": receipt["revision"], "run": run,
            "branches": branches,
            "nodes": nodes, "shots": shots, "fps": 24, "status": "simulation-only",
            "manufacturing_allowed": False}


def compare(before, after):
    if before["project"] != after["project"]:
        raise ValueError("project mismatch")
    changed = [k for k in after["nodes"] if before["nodes"][k] != after["nodes"][k]]
    shots = [k for k, v in after["shots"].items() if before["shots"][k]["key"] != v["key"]]
    return {"recompute": changed, "rerender": shots,
            "renew_reviews": before["run"] != after["run"]}


def check_shot(job, name, review):
    """Simulate a scoped approval. Never dispatch a render or authorize production."""
    shot = job["shots"][name]
    scope = {"project": job["project"], "revision": job["revision"],
             "run": job["run"], "shot": name, "key": shot["key"]}
    if type(review) is not dict or review.keys() != scope.keys() | set(CHECKS):
        return "hold"
    if any(review[k] != v for k, v in scope.items()):
        return "hold"
    for check in CHECKS:
        if review[check] != "approved":
            return "revise-" + check if review[check] == "rejected" else "hold"
    return "mock-ready"


def pending_frames(job, name, review, verified):
    """Use shot-local 1-based frame numbers supplied by a future independent verifier."""
    if check_shot(job, name, review) != "mock-ready":
        raise ValueError("shot not approved")
    shot = job["shots"][name]
    count = shot["end"] - shot["start"] + 1
    if type(verified) is not dict or verified.keys() != {"key", "frames"}:
        raise ValueError("expected verification record")
    done = verified["frames"]
    if (verified["key"] != shot["key"] or type(done) is not list
            or any(type(i) is not int or not 1 <= i <= count for i in done)
            or len(set(done)) != len(done)):
        raise ValueError("invalid frame record")
    return sorted(set(range(1, count + 1)).difference(done))


def read(path):
    return json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("design", type=Path)
    parser.add_argument("board", type=Path)
    parser.add_argument("--compare", type=Path, help="earlier design on the same board")
    parser.add_argument("--previous-board", type=Path)
    args = parser.parse_args()
    try:
        design, board = read(args.design), read(args.board)
        current = build(design, board)
        result = {"plan": current}
        if args.compare or args.previous_board:
            earlier = build(read(args.compare) if args.compare else design,
                            read(args.previous_board) if args.previous_board else board)
            result["changes"] = compare(earlier, current)
        print(json.dumps(result, indent=2))
    except (ValueError, OSError) as error:
        parser.error(str(error))

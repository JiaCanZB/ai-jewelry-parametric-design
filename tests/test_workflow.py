import unittest
from pathlib import Path

from contract import VERSION, OPTIONS, plan, mock_delivery
from workflow import CHECKS, build, check_shot, compare, edit, read

ROOT = Path(__file__).resolve().parents[1]
D = read(ROOT / "examples/stud.json")
B = read(ROOT / "examples/board.json")
JOB = build(D, B)


class Workflow(unittest.TestCase):
    def changes(self, **patch):
        return compare(JOB, build({**D, **patch}, B))

    def test_version_and_legacy_defaults(self):
        self.assertEqual(VERSION, (ROOT / "VERSION").read_text().strip())
        oval = read(ROOT / "examples/oval.json")
        self.assertEqual(plan(oval), plan({**oval, **OPTIONS}))

    def test_swap_and_revert(self):
        original = plan(D)
        patch = {"template": "square-four", "length": D["width"]}
        square = edit(original, original["revision"], patch)
        self.assertEqual(edit(square, square["revision"], {
            "template": D["template"], "length": D["length"]}), original)
        changes = self.changes(**patch)
        self.assertEqual(changes["rerender"], list(B))
        self.assertTrue({"seat", "gallery", "prongs", "accents", "post_back",
                         "geometry_qa", "engineering_candidate"} <= set(changes["recompute"]))
        self.assertNotIn("stone_shader", changes["recompute"])

    def test_invalid_design(self):
        for patch in (dict(template="square-four"), dict(template="unknown"),
                      dict(tilt_deg=-31), dict(tilt_deg=float("nan")), dict(gap_mm=-1),
                      dict(gap_mm=True), dict(accent_color="other"), dict(layout="trio"),
                      dict(finish="unknown"), dict(gap_mm=float("inf"))):
            self.assertRaises(ValueError, plan, {**D, **patch})
        self.assertFalse(mock_delivery({}, None))

    def test_local_adjustment(self):
        for patch in (dict(tilt_deg=0), dict(gap_mm=2)):
            changed = self.changes(**patch)["recompute"]
            self.assertEqual(changed[0], "gallery")
            self.assertIn("prongs", changed)
            self.assertIn("geometry_qa", changed)
            self.assertNotIn("seat", changed)

    def test_shaders(self):
        for patch, node in ((dict(color="red"), "stone_shader"),
                            (dict(accent_color="red"), "accent_shader"),
                            (dict(finish="satin"), "metal_shader")):
            changed = self.changes(**patch)
            self.assertEqual(changed["recompute"], [node, "look"])
            self.assertEqual(changed["rerender"], ["setting", "macro", "hero"])

    def test_pair_is_display_only(self):
        self.assertEqual(self.changes(layout="single"), {
            "recompute": [], "rerender": ["hero"], "renew_reviews": True})

    def test_scope(self):
        r = plan(D)
        self.assertRaises(ValueError, edit, r, "stale", {"color": "blue"})
        for patch in ({"project": "demo-z"}, {"script": "x"}, {"mode": "concept"}, {}):
            self.assertRaises(ValueError, edit, r, r["revision"], patch)
        self.assertRaises(ValueError, build, dict(D, mode="concept"), B)
        self.assertRaises(ValueError, compare, JOB, build(dict(D, project="demo-z"), B))

    def test_board(self):
        self.assertEqual(JOB["shots"]["hero"]["end"], 240)
        self.assertFalse(JOB["manufacturing_allowed"])
        self.assertEqual(JOB, build(D, dict(reversed(list(B.items())))))
        for bad in (0, True, 721, 1.5):
            self.assertRaises(ValueError, build, D, dict(B, hero=dict(B["hero"], frames=bad)))
        self.assertRaises(ValueError, build, D, dict(B, macro={"camera": "x", "frames": 3}))
        self.assertRaises(ValueError, build, D, {})

    def test_retime(self):
        new = build(D, dict(B, setting=dict(B["setting"], frames=80)))
        self.assertEqual(new["revision"], JOB["revision"])
        self.assertEqual(new["shots"]["macro"]["start"], 129)
        self.assertEqual(compare(JOB, new), {
            "recompute": [], "rerender": ["setting"], "renew_reviews": True})

    def test_scoped_shot_review(self):
        ok = {k: JOB[k] for k in ("project", "revision", "run")}
        ok.update(shot="setting", key=JOB["shots"]["setting"]["key"])
        ok.update(dict.fromkeys(CHECKS, "approved"))
        self.assertEqual(check_shot(JOB, "setting", ok), "mock-ready")
        self.assertEqual(check_shot(JOB, "hero", ok), "hold")
        for field in CHECKS:
            self.assertEqual(check_shot(JOB, "setting", {**ok, field: "rejected"}),
                             "revise-" + field)
        for review in (None, {}, dict(ok, run="old"), dict(ok, project="demo-x"),
                       dict(ok, motion="unchecked"), dict(ok, revision="old")):
            self.assertEqual(check_shot(JOB, "setting", review), "hold")
        new = build(D, dict(B, hero=dict(B["hero"], camera="front")))
        self.assertEqual(check_shot(new, "setting", ok), "hold")

    def test_round_and_square_have_distinct_geometry(self):
        shape = dict(D, length=D["width"])
        a = plan(dict(shape, template="round-four"))
        b = plan(dict(shape, template="square-four"))
        self.assertNotEqual(a["geometry"], b["geometry"])
        self.assertRaises(ValueError, plan, dict(D, template="round-four"))

    def test_offline_studio(self):
        from studio import render
        html = render()
        self.assertEqual(html.count("<button "), 7)
        self.assertEqual(html.count("<svg "), 14)
        self.assertIn("不能用于制造", html)
        self.assertNotIn("https://", html)

    def test_accents_are_not_just_a_color(self):
        changed = self.changes(accent_pattern="spaced")
        self.assertEqual(changed["recompute"], ["accents", "assembly", "geometry_qa",
                                                "engineering_candidate", "display_mesh", "look"])
        self.assertRaises(ValueError, plan, dict(D, accent_pattern="unknown"))

    def test_presentation_cannot_release_engineering(self):
        a = JOB["branches"]["presentation"]
        b = JOB["branches"]["engineering"]
        self.assertEqual(a["source"], b["source"])
        self.assertNotEqual(a["mesh"], b["candidate"])
        self.assertEqual(b["state"], "blocked")
        self.assertIn("process_profile", b["missing"])
        self.assertEqual(JOB["branches"], build(dict(D, color="red"), B)["branches"])

    def test_frame_recovery(self):
        from workflow import pending_frames
        shot = JOB["shots"]["macro"]
        self.assertEqual(shot["proof_frames"], [121, 144, 168])
        review = {k: JOB[k] for k in ("project", "revision", "run")}
        review.update(shot="macro", key=shot["key"])
        review.update(dict.fromkeys(CHECKS, "approved"))
        verified = dict(key=shot["key"], frames=list(range(2, 48)))
        self.assertEqual(pending_frames(JOB, "macro", review, verified), [1, 48])
        for bad in ([1, 1], [True], [49], [0]):
            self.assertRaises(ValueError, pending_frames, JOB, "macro", review,
                              dict(verified, frames=bad))
        self.assertRaises(ValueError, pending_frames, JOB, "macro", review,
                          dict(verified, key="old"))
        self.assertRaises(ValueError, pending_frames, JOB, "macro", None, verified)

    def test_row_count_changes_support(self):
        delta = self.changes(accent_rows=3)
        self.assertIn("gallery", delta["recompute"])
        self.assertIn("accents", delta["recompute"])
        self.assertNotIn("stone", delta["recompute"])
        for bad in (0, 4, 1.0, True):
            self.assertRaises(ValueError, plan, dict(D, accent_rows=bad))

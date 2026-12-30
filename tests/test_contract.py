import json
from pathlib import Path
import tempfile
import unittest

from contract import plan, record, mock_delivery, unique

D = json.loads((Path(__file__).resolve().parents[1] / "examples/oval.json").read_text())
R = plan(D)


class Contract(unittest.TestCase):
    def test_replace_stone(self):
        for k in ("length", "width", "height"):
            new = plan(dict(D, **{k: D[k]+1}))
            self.assertNotEqual(R["geometry"], new["geometry"])
            self.assertEqual(R["appearance"], new["appearance"])

    def test_color(self):
        new = plan(dict(D, color="clear"))
        self.assertEqual(R["geometry"], new["geometry"])
        for k in ("appearance", "revision"):
            self.assertNotEqual(R[k], new[k])

    def test_invalid(self):
        for v in (0, -1, True, "9", None, float("nan"), float("inf"), 1001, 5):
            self.assertRaises(ValueError, plan, dict(D, length=v))
        for patch in (dict(unit="cm"), dict(mode="engineering"), dict(source="measured"),
                      dict(project="../"), dict(extra=True)):
            self.assertRaises(ValueError, plan, {**D, **patch})
        self.assertRaises(ValueError, unique, [("x", 1), ("x", 2)])

    def test_missing(self):
        for k in ("length", "width", "height"):
            d = D.copy()
            del d[k]
            self.assertRaises(ValueError, plan, d)
            self.assertEqual(plan(dict(d, mode="concept"))["status"], "simulation-only")

    def test_stable(self):
        self.assertEqual(R, plan(dict(reversed(list(dict(D, length=9.0).items())))))

    def test_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = [record(dict(D, project=p), Path(tmp))[1] for p in ("demo-a", "demo-b")]
            self.assertNotEqual(a.parent, b.parent)
            self.assertNotEqual(a.name, b.name)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state, path = record(D, root)
            self.assertEqual(state, "created")
            self.assertEqual(record(D, root), ("reused", path))
            record(dict(D, width=7), root)
            self.assertEqual(json.loads(path.read_text()), R)
            path.write_text("old")
            self.assertRaises(ValueError, record, D, root)
            self.assertEqual(path.read_text(), "old")

    def test_review(self):
        ok = dict(project=D["project"], revision=R["revision"], result="approved")
        self.assertTrue(mock_delivery(R, ok))
        for patch in (dict(result="failed"), dict(revision="old"), dict(project="demo-b")):
            self.assertFalse(mock_delivery(R, {**ok, **patch}))
        self.assertFalse(mock_delivery(R, None))

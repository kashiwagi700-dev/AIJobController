"""架空データで開始・終了・再取得の判定を検証する。"""
import unittest
from job_controller import Handoff, Record, Stop, assess, prepare_end, start, verify_end, verify_advance, verify_document


class ControllerTest(unittest.TestCase):
    """開発の進行を許容し、競合や未確認の保存を拒否することを確認する。"""

    def setUp(self):
        """開始版と確認済みの保存候補を用意する。"""
        self.old = Record("a", Handoff("1", (), ("順序",), "順序を確認"))
        self.new = Handoff("2", ("順序",), (), "表示を確認")
        self.plan = prepare_end(self.old, self.old, "2", self.new, reviewed=True)
        self.saved = Record("b", self.new)

    def test_cycle(self):
        """再開時に直前の作業内容を復元する。"""
        self.assertEqual(verify_end(self.plan, "b", self.saved, "2"), "COMPLETE")
        self.assertEqual(start(self.saved, "2").handoff, self.new)

    def test_start(self):
        """開発版の不一致で停止する。"""
        with self.assertRaisesRegex(Stop, "REVISION_MISMATCH"):
            start(self.old, "2")

    def test_prepare(self):
        """競合・未承認・古い更新案を拒否する。"""
        for current, head, reviewed in [(self.saved, "2", True), (self.old, "2", False),
                                        (self.old, "3", True)]:
            with self.subTest(head=head, reviewed=reviewed), self.assertRaises(Stop):
                prepare_end(self.old, current, head, self.new, reviewed=reviewed)

    def test_verify(self):
        """再取得時の版・内容・開発版の食い違いを検出する。"""
        for version, record, head in [("c", self.saved, "2"), ("a", self.old, "2"),
                                      ("b", self.saved, "3"), ("", self.saved, "2")]:
            with self.subTest(version=version, head=head), self.assertRaises(Stop):
                verify_end(self.plan, version, record, head)

    def test_fields(self):
        """引継ぎの矛盾と空欄を拒否する。"""
        with self.assertRaises(Stop):
            Handoff("1", ("項目",), ("項目",), "確認")
        with self.assertRaises(Stop):
            Handoff("1", (), (), " ")

    def test_assess(self):
        """The generic decision preserves start/end and fail-closed behavior."""
        self.assertEqual(assess("start", ()), "READY")
        self.assertEqual(assess("start", ("DEVELOPMENT_DIFF",)), "DIFF_STOP")
        self.assertEqual(assess("end", ()), "ACTION_REQUIRED")
        self.assertEqual(assess("end", ("CONCEPT_DIFF", "DEVELOPMENT_DIFF")), "DIFF_REVIEW_REQUIRED")
        self.assertEqual(assess("end", ("RULE_SHA_DIFF",)), "STOP")
        self.assertEqual(assess("end", ("DEVELOPMENT_DIFF", "UNKNOWN",)), "STOP")
        with self.assertRaisesRegex(Stop, "INVALID_PHASE"):
            assess("unknown", ())
        with self.assertRaisesRegex(Stop, "INVALID_ERRORS"):
            assess("end", ["DEVELOPMENT_DIFF"])

    def test_ancestry(self):
        ok = dict(base="a", head="b", ahead_by=2, behind_by=0,
                  verified_from_source=True)
        self.assertEqual(verify_advance("a", "b", ok), "FAST_FORWARD")
        same = dict(base="a", head="a", ahead_by=0, behind_by=0,
                    verified_from_source=True)
        self.assertEqual(verify_advance("a", "a", same), "UNCHANGED")
        for patch in ({"behind_by": 1}, {"ahead_by": 0},
                      {"verified_from_source": False}, {"head": "c"},
                      {"ahead_by": True}):
            with self.subTest(patch=patch), self.assertRaises(Stop):
                verify_advance("a", "b", {**ok, **patch})

    def test_document_readback(self):
        self.assertEqual(verify_document("body", "old", "new", "body", "new"), "VERIFIED")
        for args in (("body", "old", "new", "other", "new"),
                     ("body", "old", "new", "body", "wrong"),
                     ("body", "old", "old", "body", "old"),
                     ("", "old", "new", "", "new")):
            with self.subTest(args=args), self.assertRaises(Stop):
                verify_document(*args)

from unittest import TestCase
from job_controller import Stop, build_handoff, compact_result, summarize_compare


class SyncSummaryTests(TestCase):
    def setUp(self):
        self.args = dict(branch="demo", head="rev-3", implementation_commit="rev-2",
                         facts=dict(date="2026-01-01", phase="search", confirmed="sort",
                                    unverified="empty", next="check empty results",
                                    safety="keep fixtures", notes="demo"))

    def test_separate_versions(self):
        h = build_handoff(**self.args)
        self.assertEqual(h["latest_commit"], "rev-3")
        self.assertEqual(h["implementation"], ["rev-2"])
        self.assertEqual(h["implementation_head"], "rev-2")
        self.assertNotIn("approved_scope", h)

    def test_history(self):
        history = ["rev-1", "rev-2"]
        h = build_handoff(**self.args, implementation=history)
        history.clear()
        self.assertEqual(len(h["implementation"]), 2)
        for invalid in ([], ["other"], "rev-2", [" ", "rev-2"]):
            with self.assertRaises(Stop):
                build_handoff(**self.args, implementation=invalid)

    def test_fields(self):
        for change in ({"next": " "}, {"date": "2026-02-30"}, {"branch": "override"}):
            with self.assertRaises(Stop):
                build_handoff(**dict(self.args, facts={**self.args["facts"], **change}))
        del self.args["facts"]["confirmed"]
        with self.assertRaises(Stop):
            build_handoff(**self.args)

    def test_compare(self):
        data = dict(ahead_by=3, behind_by=1, files=[dict(status="added")] * 2)
        self.assertEqual(summarize_compare(data), dict(ahead_by=3, behind_by=1,
                         returned_files=2, by_status={"added": 2}))
        for change in ({"files": None}, {"ahead_by": True}, {"behind_by": -1}):
            with self.assertRaises(Stop):
                summarize_compare({**data, **change})

    def test_compact(self):
        result = dict(status="STOP", errors=["CONFLICT"], next_action="REVIEW",
                      checks=dict(doc=dict(match=False, content="omit"), write_performed=False),
                      update=dict(content="omit"))
        view = compact_result(result)
        self.assertEqual(view["mismatches"], ["doc"])
        self.assertEqual(view["errors"], ["CONFLICT"])
        self.assertEqual(view["next_action"], "REVIEW")
        self.assertNotIn("omit", str(view))
        view["errors"].clear()
        self.assertTrue(result["errors"])
        with self.assertRaises(Stop):
            compact_result({})

    def test_ready(self):
        result = dict(status="READY", checks=dict(handoff=dict(next="resume")))
        self.assertEqual(compact_result(result)["next_step"], "resume")

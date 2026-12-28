"""架空データで開始・終了・再取得の判定を検証する。"""
import unittest
from job_controller import Handoff, Record, Stop, assess, prepare_end, start, verify_end, verify_advance, verify_document, guarded_document_update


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

    def test_literal_sync_commands(self):
        for word, phase in (("開始", "start"), ("再開", "start"), ("終了", "end")):
            for space in ("", " ", "　"):
                command = word + space + "sync"
                for errors in ((), ("DEVELOPMENT_DIFF",), ("RULE_SHA_DIFF",)):
                    with self.subTest(command=command, errors=errors):
                        self.assertEqual(assess(command, errors), assess(phase, errors))

    def test_invalid_sync_commands(self):
        for value in ("sync", "開始", "開始sync 終了sync", "終了sync!", None, []):
            with self.subTest(value=value), self.assertRaisesRegex(Stop, "INVALID_PHASE"):
                assess(value, ())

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


class GuardedUpdateTest(unittest.TestCase):
    def test_success_once(self):
        calls = []
        def gate():
            calls.append("gate")
            return True
        def write():
            calls.append("write")
            return {"version": "new"}
        def read():
            calls.append("read")
            return {"version": "new", "content": "body"}
        self.assertEqual(guarded_document_update(
            authorize=gate, write_once=write, fetch_fresh=read,
            expected_content="body", previous_version="old",
            verify_receipt=lambda receipt, fetched: True), "VERIFIED")
        self.assertEqual(calls, ["gate", "write", "read"])

    def test_denied_never_writes(self):
        calls = []
        with self.assertRaisesRegex(Stop, "PREWRITE_NOT_AUTHORIZED"):
            guarded_document_update(
                authorize=lambda: False, write_once=lambda: calls.append("write"),
                fetch_fresh=lambda: calls.append("read"), expected_content="body",
                previous_version="old", verify_receipt=lambda a, b: True)
        self.assertEqual(calls, [])

    def test_ambiguous_write_never_retries(self):
        calls = []
        def write():
            calls.append("write")
            raise OSError("secret must not leak")
        with self.assertRaisesRegex(Stop, "^WRITE_RESULT_UNKNOWN$"):
            guarded_document_update(
                authorize=lambda: True, write_once=write,
                fetch_fresh=lambda: calls.append("read"),
                expected_content="body", previous_version="old",
                verify_receipt=lambda a, b: True)
        self.assertEqual(calls, ["write"])

    def test_readback_mismatch_stops(self):
        with self.assertRaisesRegex(Stop, "DOCUMENT_REVERIFY_FAILED"):
            guarded_document_update(
                authorize=lambda: True, write_once=lambda: {"version":"new"},
                fetch_fresh=lambda: {"version":"new","content":"tampered"},
                expected_content="body", previous_version="old",
                verify_receipt=lambda a,b: True)

    def test_receipt_gate_stops(self):
        with self.assertRaisesRegex(Stop, "RECEIPT_VERIFICATION_FAILED"):
            guarded_document_update(
                authorize=lambda: True, write_once=lambda: {"version":"new"},
                fetch_fresh=lambda: {"version":"new","content":"body"},
                expected_content="body", previous_version="old",
                verify_receipt=lambda a,b: False)


class ConnectorBridgeTest(unittest.TestCase):
    def setUp(self):
        from connector_bridge import execute_prepared_document
        self.execute = execute_prepared_document
        self.args = dict(repository_full_name="private/repo", branch="main",
                         path="existing.md", sha="old", content="new body", message="sync")
        self.target = {k: self.args[k] for k in ("repository_full_name", "branch", "path", "sha")}
        self.calls = []

    def run_bridge(self, **overrides):
        def prepare(snapshot, target, review):
            self.calls.append("gate")
            return dict(self.args)
        def update(**kwargs):
            self.calls.append("write")
            return dict(commit_sha="commit", content_sha="new")
        def fetch(args):
            self.calls.append("read")
            return dict(repository_full_name=args["repository_full_name"],
                        branch=args["branch"], path=args["path"],
                        content="new body", sha="new")
        def verify(args, receipt, fetched):
            self.calls.append("verify")
            if fetched["content"] != args["content"] or fetched["sha"] != receipt["content_sha"]:
                raise ValueError("mismatch")
            return receipt["commit_sha"]
        callbacks=dict(prepare_document=prepare, verify_document=verify,
                       snapshot={"docs": {}}, target=self.target,
                       review={"approved_scope": True}, update_file=update, fetch_file=fetch)
        callbacks.update(overrides)
        return self.execute(**callbacks)

    def test_verified_document_not_complete(self):
        result=self.run_bridge()
        self.assertEqual(result, {"status":"DOCUMENT_VERIFIED","commit_sha":"commit"})
        self.assertEqual(self.calls, ["gate","write","read","verify"])

    def test_canonical_gate_rejection(self):
        def reject(*args):
            self.calls.append("gate")
            raise PermissionError("private details")
        with self.assertRaisesRegex(Stop,"^CANONICAL_PREWRITE_STOP$"):
            self.run_bridge(prepare_document=reject)
        self.assertEqual(self.calls, ["gate"])

    def test_changed_target_blocks_write(self):
        self.target["path"]="other.md"
        with self.assertRaisesRegex(Stop,"PREPARED_TARGET_CHANGED"):
            self.run_bridge()
        self.assertEqual(self.calls, ["gate"])

    def test_ambiguous_write_blocks_retry(self):
        def fail(**kwargs):
            self.calls.append("write")
            raise TimeoutError("secret")
        with self.assertRaisesRegex(Stop,"WRITE_RESULT_UNKNOWN_REVERIFY_BEFORE_RETRY"):
            self.run_bridge(update_file=fail)
        self.assertEqual(self.calls, ["gate","write"])

    def test_readback_mismatch_blocks_completion(self):
        def wrong(args):
            self.calls.append("read")
            return {"content":"wrong","sha":"new"}
        with self.assertRaisesRegex(Stop,"CANONICAL_READBACK_STOP"):
            self.run_bridge(fetch_file=wrong)
        self.assertEqual(self.calls, ["gate","write","read","verify"])

    def test_missing_receipt_blocks_readback(self):
        def missing(**kwargs):
            self.calls.append("write")
            return {}
        with self.assertRaisesRegex(Stop,"WRITE_RESULT_UNKNOWN_REVERIFY_BEFORE_RETRY"):
            self.run_bridge(update_file=missing)
        self.assertEqual(self.calls, ["gate","write"])


class FinalRegistryBridgeTest(unittest.TestCase):
    def setUp(self):
        from connector_bridge import execute_final_registry
        self.execute=execute_final_registry
        self.calls=[]

    def run_final(self, update=True, **overrides):
        def prepare(s, r, h):
            self.calls.append("prepare")
            return {"status":"VERIFY_REQUIRED", "update":(
                dict(repository_full_name="private/registry", branch="main",
                     path="registry.json", sha="old", content="new", message="sync")
                if update else None)}
        def write(**kwargs):
            self.calls.append("write")
            return {"commit_sha":"commit","content_sha":"blob"}
        def fetch():
            self.calls.append("fetch")
            return {"fresh":True}
        def verify(prepared, receipt, fresh):
            self.calls.append("verify")
            return {"status":"COMPLETE"}
        kwargs=dict(prepare_end=prepare, verify_end=verify, snapshot={},
                    review={}, handoff={}, update_file=write, fetch_snapshot=fetch)
        kwargs.update(overrides)
        return self.execute(**kwargs)

    def test_final_write_and_reverify(self):
        self.assertEqual(self.run_final(), {"status":"COMPLETE","write_performed":True})
        self.assertEqual(self.calls, ["prepare","write","fetch","verify"])

    def test_final_noop_still_reverifies(self):
        self.assertEqual(self.run_final(update=False),
                         {"status":"COMPLETE","write_performed":False})
        self.assertEqual(self.calls, ["prepare","fetch","verify"])

    def test_prepare_rejection_prevents_write(self):
        def reject(*args):
            self.calls.append("prepare")
            raise PermissionError("private")
        with self.assertRaisesRegex(Stop,"CANONICAL_FINAL_PREPARE_STOP"):
            self.run_final(prepare_end=reject)
        self.assertEqual(self.calls,["prepare"])

    def test_write_unknown_never_retries(self):
        def fail(**kwargs):
            self.calls.append("write")
            raise TimeoutError("private")
        with self.assertRaisesRegex(Stop,"FINAL_WRITE_UNKNOWN_REVERIFY_BEFORE_RETRY"):
            self.run_final(update_file=fail)
        self.assertEqual(self.calls,["prepare","write"])

    def test_verify_stop_is_not_complete(self):
        def stop(*args):
            self.calls.append("verify")
            return {"status":"STOP"}
        with self.assertRaisesRegex(Stop,"CANONICAL_FINAL_VERIFY_STOP"):
            self.run_final(verify_end=stop)
        self.assertEqual(self.calls,["prepare","write","fetch","verify"])

    def test_noop_verify_stop(self):
        with self.assertRaisesRegex(Stop,"CANONICAL_FINAL_VERIFY_STOP"):
            self.run_final(update=False, verify_end=lambda *args: {"status":"STOP"})
        self.assertEqual(self.calls,["prepare","fetch"])

    def test_missing_receipt_prevents_readback(self):
        def missing(**kwargs):
            self.calls.append("write")
            return None
        with self.assertRaisesRegex(Stop,"FINAL_WRITE_UNKNOWN_REVERIFY_BEFORE_RETRY"):
            self.run_final(update_file=missing)
        self.assertEqual(self.calls,["prepare","write"])


class ProductionConnectorEntrypointTest(unittest.TestCase):
    def test_canonical_noop_full_cycle(self):
        from end_sync_integration import finish_live_end_sync
        calls=[]
        class Canonical:
            def run(self, phase, *, snapshot):
                calls.append("run")
                return {"status":"ACTION_REQUIRED","checks":{"sha":"same"}}
            def prepare_end(self, snapshot, review, handoff):
                calls.append("prepare")
                return {"status":"VERIFY_REQUIRED","update":None}
            def verify_end(self, prepared, receipt, snapshot):
                calls.append("verify")
                return {"status":"COMPLETE"}
        review={"approved_scope":True,"reviewed_changes":True,
                "prior_updates_verified":True,"checks":{"sha":"same"},
                "handoff":{"date":"2026-12-27"}}
        result=finish_live_end_sync(
            canonical=Canonical(),
            fetch_snapshot=lambda: calls.append("fetch") or {"docs":{}},
            update_file=lambda **kw: calls.append("write"),
            review=review, handoff=review["handoff"])
        self.assertEqual(result,{"status":"COMPLETE","write_performed":False})
        self.assertEqual(calls,["fetch","run","prepare","fetch","verify"])

    def test_missing_review_never_writes(self):
        from end_sync_integration import finish_live_end_sync
        calls=[]
        class Canonical:
            def run(self, *args, **kwargs): return {}
            def prepare_end(self, *args): return {}
            def verify_end(self, *args): return {}
        with self.assertRaisesRegex(Stop,"EXPLICIT_REVIEW_AND_HANDOFF_REQUIRED"):
            finish_live_end_sync(
                canonical=Canonical(),
                fetch_snapshot=lambda: calls.append("fetch"),
                update_file=lambda **kw: calls.append("write"),
                review={}, handoff={})
        self.assertEqual(calls,[])

    def test_stale_review_never_prepares(self):
        from end_sync_integration import finish_live_end_sync
        calls=[]
        class Canonical:
            def run(self, phase, *, snapshot):
                calls.append("run")
                return {"status":"ACTION_REQUIRED","checks":{"sha":"new"}}
            def prepare_end(self, *args):
                calls.append("prepare")
            def verify_end(self, *args):
                calls.append("verify")
        review={"approved_scope":True,"reviewed_changes":True,
                "prior_updates_verified":True,"checks":{"sha":"old"},
                "handoff":{"date":"2026-12-27"}}
        with self.assertRaisesRegex(Stop,"STALE_REVIEW_CHECKS"):
            finish_live_end_sync(
                canonical=Canonical(), fetch_snapshot=lambda: {},
                update_file=lambda **kw: calls.append("write"),
                review=review, handoff=review["handoff"])
        self.assertEqual(calls,["run"])

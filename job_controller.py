"""AIとの開発を再開・終了するための判定処理。Python標準ライブラリのみ使用。

呼出側が正本の読取・条件付き保存・再取得を担当する。
このモジュールは外部通信を行わず、例外には入力内容を含めない。
"""
from dataclasses import dataclass


class Stop(Exception):
    """処理を継続できない理由を固定の識別子で返す。"""


@dataclass(frozen=True)
class Handoff:
    """開発対象の版、確認済み事項、未確認事項、次回の作業を保持する。"""

    revision: str
    confirmed: tuple[str, ...]
    pending: tuple[str, ...]
    next_step: str

    def __post_init__(self):
        """空欄や矛盾を保存前に検出する。項目がない場合は空タプルを使う。"""
        if not all(isinstance(v, tuple) for v in (self.confirmed, self.pending)):
            raise Stop("INVALID_ITEMS")
        values = (self.revision, self.next_step, *self.confirmed, *self.pending)
        if any(not isinstance(v, str) or not v.strip() for v in values):
            raise Stop("MISSING_FIELD")
        if set(map(str.strip, self.confirmed)) & set(map(str.strip, self.pending)):
            raise Stop("CONFLICTING_ITEMS")


@dataclass(frozen=True)
class Record:
    """引継ぎ文書の版と開発対象の版を分けて保持する。"""

    version: str
    handoff: Handoff

    def __post_init__(self):
        """版の欠落や不正な引継ぎを拒否する。"""
        if not isinstance(self.version, str) or not self.version.strip():
            raise Stop("INVALID_VERSION")
        if not isinstance(self.handoff, Handoff):
            raise Stop("INVALID_HANDOFF")


def start(record: Record, head: str) -> Record:
    """正本と実際の開発版を照合し、一致した場合だけ開始時の記録を返す。"""
    if not isinstance(record, Record) or record.handoff.revision != head:
        raise Stop("REVISION_MISMATCH")
    return record


def prepare_end(opened: Record, current: Record, head: str, proposal: Handoff,
                *, reviewed: bool) -> Record:
    """開始後の正本競合を検出し、確認済みの変更だけを保存候補として返す。

    reviewed は呼出側による変更履歴・承認範囲の確認結果。権限の証明には使えない。
    戻り値の version は書込直前に保存先で照合する旧版。
    """
    if not isinstance(opened, Record) or current != opened:
        raise Stop("RECORD_CHANGED")
    if reviewed is not True:
        raise Stop("REVIEW_REQUIRED")
    if not isinstance(proposal, Handoff) or proposal.revision != head:
        raise Stop("STALE_PROPOSAL")
    return Record(current.version, proposal)


def verify_end(plan: Record, saved_version: str, fetched: Record, head: str) -> str:
    """保存応答と再取得した版・本文・開発版を照合する。失敗時は自動再送しない。"""
    if not isinstance(plan, Record) or fetched != Record(saved_version, plan.handoff):
        raise Stop("VERIFY_FAILED")
    if plan.handoff.revision != head:
        raise Stop("HEAD_CHANGED")
    return "COMPLETE"


SYNC_COMMANDS = {
    word + space + "sync": phase
    for word, phase in (("開始", "start"), ("再開", "start"), ("終了", "end"))
    for space in ("", " ", "　")
}


def assess(phase: str, errors: tuple[str, ...]) -> str:
    """Classify a verified snapshot without accessing repositories.

    Only version differences are reviewable at shutdown. Unknown failures,
    missing evidence and malformed input fail closed. This is a reusable
    decision, not an authorization to write.
    """
    if not isinstance(phase, str):
        raise Stop("INVALID_PHASE")
    phase = SYNC_COMMANDS.get(phase, phase)
    if phase not in ("start", "end"):
        raise Stop("INVALID_PHASE")
    if not isinstance(errors, tuple) or any(not isinstance(e, str) or not e for e in errors):
        raise Stop("INVALID_ERRORS")
    if phase == "start":
        return "DIFF_STOP" if errors else "READY"
    reviewable = {"RELATIONSHIP_DIFF", "CONCEPT_DIFF", "DEVELOPMENT_DIFF"}
    if any(e not in reviewable for e in errors):
        return "STOP"
    return "DIFF_REVIEW_REQUIRED" if errors else "ACTION_REQUIRED"


def verify_advance(base: str, head: str, evidence: dict) -> str:
    """Validate caller-supplied ancestry evidence, without trusting it as auth.

    The caller MUST obtain the evidence from a trusted version-control source.
    No network calls or repository-specific names are used here.
    """
    if not all(isinstance(v, str) and v.strip() for v in (base, head)):
        raise Stop("INVALID_REVISION")
    if not isinstance(evidence, dict):
        raise Stop("ANCESTRY_EVIDENCE_REQUIRED")
    if (evidence.get("base") != base or evidence.get("head") != head
            or evidence.get("verified_from_source") is not True
            or type(evidence.get("ahead_by")) is not int
            or type(evidence.get("behind_by")) is not int
            or evidence["behind_by"] != 0):
        raise Stop("ANCESTRY_EVIDENCE_INVALID")
    if base != head and evidence["ahead_by"] <= 0:
        raise Stop("ANCESTRY_EVIDENCE_INVALID")
    if base == head and evidence["ahead_by"] != 0:
        raise Stop("ANCESTRY_EVIDENCE_INVALID")
    return "UNCHANGED" if base == head else "FAST_FORWARD"


def verify_document(expected_content: str, expected_version: str,
                    receipt_version: str, fetched_content: str,
                    fetched_version: str) -> str:
    """Require receipt and fresh read-back to match exactly; never retry."""
    if (not all(isinstance(v, str) and v for v in
                (expected_content, expected_version, receipt_version,
                 fetched_content, fetched_version))
            or receipt_version != fetched_version
            or expected_content != fetched_content
            or receipt_version == expected_version):
        raise Stop("DOCUMENT_REVERIFY_FAILED")
    return "VERIFIED"


def guarded_document_update(*, authorize, write_once, fetch_fresh, expected_content,
                            previous_version, verify_receipt):
    """Run an externally authorized, single-attempt update with read-back.

    authorize is the caller's canonical prewrite gate, not a boolean flag.
    No retry is made after an ambiguous response. The caller must supply
    trusted connector operations and must not publish private data.
    """
    if not all(callable(fn) for fn in (authorize, write_once, fetch_fresh, verify_receipt)):
        raise Stop("OPERATIONS_REQUIRED")
    if not isinstance(expected_content, str) or not expected_content:
        raise Stop("CONTENT_REQUIRED")
    if not isinstance(previous_version, str) or not previous_version:
        raise Stop("VERSION_REQUIRED")
    if authorize() is not True:
        raise Stop("PREWRITE_NOT_AUTHORIZED")
    try:
        receipt = write_once()
    except Exception:
        raise Stop("WRITE_RESULT_UNKNOWN") from None
    if not isinstance(receipt, dict) or not isinstance(receipt.get("version"), str):
        raise Stop("WRITE_RESULT_UNKNOWN")
    try:
        fetched = fetch_fresh()
    except Exception:
        raise Stop("READBACK_FAILED") from None
    if not isinstance(fetched, dict):
        raise Stop("READBACK_FAILED")
    verify_document(expected_content, previous_version, receipt["version"],
                    fetched.get("content"), fetched.get("version"))
    if verify_receipt(receipt, fetched) is not True:
        raise Stop("RECEIPT_VERIFICATION_FAILED")
    return "VERIFIED"


def build_handoff(*, branch, head, implementation_commit, facts, implementation=None):
    """辞書形式の保存候補を作る。版の実取得、承認、保存は呼出側が担当する。"""
    from datetime import date

    fields = {"date", "phase", "confirmed", "unverified", "next", "safety", "notes"}
    if not isinstance(facts, dict) or set(facts) != fields:
        raise Stop("INVALID_HANDOFF_FIELDS")
    if implementation is None:
        implementation = [implementation_commit]
    if not isinstance(implementation, (list, tuple)) or not implementation:
        raise Stop("INVALID_IMPLEMENTATION_HISTORY")
    values = (branch, head, implementation_commit, *implementation, *facts.values())
    if any(not isinstance(v, str) or not v.strip() for v in values):
        raise Stop("MISSING_FIELD")
    if implementation[-1] != implementation_commit:
        raise Stop("IMPLEMENTATION_MISMATCH")
    try:
        if date.fromisoformat(facts["date"]).isoformat() != facts["date"]:
            raise ValueError
    except ValueError:
        raise Stop("INVALID_HANDOFF_DATE") from None
    return dict(facts, branch=branch, latest_commit=head,
                implementation_head=implementation_commit, implementation=list(implementation))


def summarize_compare(comparison):
    """比較応答で取得した範囲だけを集計する。差分の承認には使わない。"""
    if not isinstance(comparison, dict) or not isinstance(comparison.get("files"), list):
        raise Stop("INVALID_COMPARE")
    keys = ("ahead_by", "behind_by")
    if any(type(comparison.get(k)) is not int or comparison[k] < 0 for k in keys):
        raise Stop("INVALID_COMPARE")
    counts = {}
    for item in comparison["files"]:
        status = item.get("status") if isinstance(item, dict) else None
        if not isinstance(status, str) or not status.strip():
            raise Stop("INVALID_COMPARE")
        counts[status] = counts.get(status, 0) + 1
    return {**{k: comparison[k] for k in keys}, "returned_files": len(comparison["files"]),
            "by_status": counts}


def compact_result(result):
    """仲介者向けの表示専用要約。元の判定・証跡には手を加えない。"""
    from copy import deepcopy

    if not isinstance(result, dict) or not isinstance(result.get("status"), str) or not result["status"].strip():
        raise Stop("INVALID_RESULT")
    checks = result.get("checks", {})
    if not isinstance(checks, dict):
        raise Stop("INVALID_RESULT")
    view = {key: result[key] for key in ("status", "errors", "next_action") if key in result}
    view["checks"] = {key: checks[key] for key in ("write_performed",) if key in checks}
    view["mismatches"] = [key for key, value in checks.items()
                          if isinstance(value, dict) and value.get("match") is False]
    if result["status"] == "READY" and isinstance(checks.get("handoff"), dict):
        view["next_step"] = checks["handoff"].get("next")
    return deepcopy(view)

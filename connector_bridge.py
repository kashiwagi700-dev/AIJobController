"""Connector-only end-sync adapter.

The private canonical implementation owns prepare_document/verify_document.
This adapter does not read credentials, invoke GitHub APIs, or authorize writes.
The caller supplies freshly verified snapshot and explicit review evidence.
"""
from job_controller import Stop


def execute_prepared_document(*, prepare_document, verify_document, snapshot,
                              target, review, update_file, fetch_file):
    """Execute exactly one connector update after the canonical prewrite gate.

    Never retry on unknown write outcomes. All callbacks must be provided by
    the authenticated caller. A successful write is NOT end-sync COMPLETE.
    """
    if not all(callable(fn) for fn in (
            prepare_document, verify_document, update_file, fetch_file)):
        raise Stop("CONNECTOR_OPERATIONS_REQUIRED")
    if not isinstance(snapshot, dict) or not isinstance(target, dict) or not isinstance(review, dict):
        raise Stop("CONNECTOR_EVIDENCE_REQUIRED")
    try:
        args = prepare_document(snapshot, target, review)
    except Exception:
        raise Stop("CANONICAL_PREWRITE_STOP") from None
    if not isinstance(args, dict) or set(args) != {
            "repository_full_name", "branch", "path", "sha", "content", "message"}:
        raise Stop("PREPARED_ARGS_INVALID")
    if any(args.get(k) != target.get(k) for k in (
            "repository_full_name", "branch", "path", "sha")):
        raise Stop("PREPARED_TARGET_CHANGED")
    try:
        receipt = update_file(**args)
    except Exception:
        raise Stop("WRITE_RESULT_UNKNOWN_REVERIFY_BEFORE_RETRY") from None
    if not isinstance(receipt, dict) or not all(
            isinstance(receipt.get(k), str) and receipt[k]
            for k in ("commit_sha", "content_sha")):
        raise Stop("WRITE_RESULT_UNKNOWN_REVERIFY_BEFORE_RETRY")
    try:
        fetched = fetch_file(args)
    except Exception:
        raise Stop("READBACK_FAILED_NO_RETRY") from None
    try:
        commit = verify_document(args, receipt, fetched)
    except Exception:
        raise Stop("CANONICAL_READBACK_STOP") from None
    if commit != receipt["commit_sha"]:
        raise Stop("CANONICAL_RECEIPT_MISMATCH")
    return {"status": "DOCUMENT_VERIFIED", "commit_sha": commit}


def execute_final_registry(*, prepare_end, verify_end, snapshot, review,
                           handoff, update_file, fetch_snapshot):
    """Finalize the canonical registry via connector-only callbacks.

    A no-op update is supported, but still requires fresh full-snapshot
    verification. This never equates a document write with COMPLETE.
    """
    if not all(callable(fn) for fn in (prepare_end, verify_end, update_file, fetch_snapshot)):
        raise Stop("CONNECTOR_OPERATIONS_REQUIRED")
    if not isinstance(snapshot, dict) or not isinstance(review, dict) or not isinstance(handoff, dict):
        raise Stop("CONNECTOR_EVIDENCE_REQUIRED")
    try:
        prepared = prepare_end(snapshot, review, handoff)
    except Exception:
        raise Stop("CANONICAL_FINAL_PREPARE_STOP") from None
    if not isinstance(prepared, dict) or prepared.get("status") != "VERIFY_REQUIRED":
        raise Stop("FINAL_PREPARATION_NOT_READY")
    args = prepared.get("update")
    receipt = None
    if args is not None:
        if not isinstance(args, dict) or set(args) != {
                "repository_full_name", "branch", "path", "sha", "content", "message"}:
            raise Stop("FINAL_PREPARED_ARGS_INVALID")
        try:
            receipt = update_file(**args)
        except Exception:
            raise Stop("FINAL_WRITE_UNKNOWN_REVERIFY_BEFORE_RETRY") from None
        if not isinstance(receipt, dict) or not all(
                isinstance(receipt.get(k), str) and receipt[k]
                for k in ("commit_sha", "content_sha")):
            raise Stop("FINAL_WRITE_UNKNOWN_REVERIFY_BEFORE_RETRY")
    try:
        fresh = fetch_snapshot()
    except Exception:
        raise Stop("FINAL_READBACK_FAILED_NO_RETRY") from None
    try:
        result = verify_end(prepared, receipt, fresh)
    except Exception:
        raise Stop("CANONICAL_FINAL_VERIFY_STOP") from None
    if not isinstance(result, dict) or result.get("status") != "COMPLETE":
        raise Stop("CANONICAL_FINAL_VERIFY_STOP")
    return {"status": "COMPLETE", "write_performed": args is not None}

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

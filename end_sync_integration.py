"""Production connector entrypoint. Run ONLY in a private trusted Python host.

The host must install the canonical ContextEngine modules privately and provide
authenticated GitHub connector callbacks. Never run this in public Actions.
"""
from connector_bridge import execute_final_registry
from job_controller import Stop


def finish_live_end_sync(*, canonical, fetch_snapshot, update_file,
                         review, handoff):
    """Run actual canonical prepare_end/verify_end against fresh GitHub observations.

    Caller-supplied review is required. No inferred approval, no blind retry,
    and no fallback to the read-only public preflight.
    """
    if not all(callable(getattr(canonical, name, None))
               for name in ("run", "prepare_end", "verify_end")):
        raise Stop("PRIVATE_CANONICAL_RUNTIME_REQUIRED")
    if not callable(fetch_snapshot) or not callable(update_file):
        raise Stop("AUTHENTICATED_CONNECTOR_REQUIRED")
    if not isinstance(review, dict) or not isinstance(handoff, dict):
        raise Stop("EXPLICIT_REVIEW_AND_HANDOFF_REQUIRED")
    if not all(review.get(k) is True for k in
               ("approved_scope", "reviewed_changes", "prior_updates_verified")):
        raise Stop("EXPLICIT_REVIEW_AND_HANDOFF_REQUIRED")
    if review.get("handoff") != handoff:
        raise Stop("HANDOFF_REVIEW_MISMATCH")
    try:
        before = fetch_snapshot()
        observed = canonical.run("end", snapshot=before)
    except Exception:
        raise Stop("CANONICAL_LIVE_OBSERVATION_FAILED") from None
    if not isinstance(observed, dict) or observed.get("status") not in (
            "ACTION_REQUIRED", "DIFF_REVIEW_REQUIRED"):
        raise Stop("CANONICAL_LIVE_OBSERVATION_STOP")
    if review.get("checks") != observed.get("checks"):
        raise Stop("STALE_REVIEW_CHECKS")
    return execute_final_registry(
        prepare_end=canonical.prepare_end,
        verify_end=canonical.verify_end,
        snapshot=before, review=review, handoff=handoff,
        update_file=update_file, fetch_snapshot=fetch_snapshot)

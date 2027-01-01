"""Map observable symptoms to next checks without inferring customer content."""


def next_check(status, detail):
    failed = detail.get("failure")
    if status == 429:
        return "Check the local minute quota and wait for Retry-After."
    if detail.get("provider_status") == 429 and status >= 400:
        return "Provider throttled the request. Check quota and retry timing before replay."
    if failed == "database":
        return "Compare /health with /ready. Inspect database connectivity and migration state."
    if status == 403:
        return "Verify workspace role and document permissions. Do not widen access to troubleshoot."
    if status == 422:
        return "Check file format, size, extracted text and input screening with a synthetic example."
    if failed in {"embedding", "generation"}:
        return "Check provider configuration, response status and timeout at the failed stage."
    if detail.get("reason") == "missing_authority":
        return "Consult the approved policy owner. A stronger technical match cannot establish authority."
    if detail.get("decision") == "clarify":
        return "Compare candidate scores with the cutoff. Check document visibility and embedding model."
    if detail.get("unpriced"):
        return "Verify provider usage and per-million rates before estimating spend."
    stages = detail.get("stages_ms", {})
    if stages:
        name = max(
            (s for s in stages if s != "answer" or "generation" not in stages),
            key=stages.get,
        )
        return f"Compare {name} timing with a healthy request. Verify selected revisions against current sources."
    return "Compare the route and status with a successful request."

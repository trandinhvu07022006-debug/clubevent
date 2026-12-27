"""V7.3.4 report-only route taxonomy. It does not grade content or change the gate."""


def observed_route(row):
    if row["permission_assertion"] is False or row["status"] == "ERROR":
        return "unverified"
    if row["actual_intent"] in {"draft", "clarify"}:
        return row["actual_intent"]
    return row["actual_route"]

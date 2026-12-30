"""Bảng phân loại tuyến của V7.3.4, chỉ để báo cáo. Không chấm nội dung và không đổi cổng nghiệm thu."""


def observed_route(row):
    if row["permission_assertion"] is False or row["status"] == "ERROR":
        return "unverified"
    if row["actual_intent"] in {"draft", "clarify"}:
        return row["actual_intent"]
    return row["actual_route"]

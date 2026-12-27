"""Resolve the handover inventory and exercise framework admin admission with a synthetic guest."""
import argparse
import csv
from pathlib import Path
import re

import django
from django.apps import apps
from django.http import HttpRequest
from django.urls import Resolver404, resolve


def verify(plan):
    from django.contrib.auth.models import AnonymousUser
    from django.contrib import admin

    guest = HttpRequest()
    guest.user = AnonymousUser()
    for row in csv.DictReader(plan):
        path = re.sub(r"<(?:(\w+):)?(\w+)>",
                      lambda m: "00000000-0000-4000-8000-000000000001" if m[1] == "uuid" else "1",
                      row["route"])
        try:
            match = resolve("/" + path)
        except Resolver404:
            yield row["ID"], row["name"], "UNRESOLVED", "", "PARTIAL"
            continue
        named = match.view_name == row["name"]
        outcome = ""
        if row["wave"] == "C" and match.namespace == "admin":
            segments = path.split("/")
            if len(segments) >= 3:
                try:
                    model = apps.get_model(segments[1], segments[2])
                except LookupError:
                    model = None
                obj_admin = admin.site._registry.get(model)
                if obj_admin and not admin.site.has_permission(guest):
                    checks = (obj_admin.has_view_permission, obj_admin.has_add_permission,
                              obj_admin.has_change_permission, obj_admin.has_delete_permission)
                    outcome = "guest_denied" if not any(check(guest) for check in checks) else "review"
        yield row["ID"], row["name"], "MATCH" if named else "ALIAS_OR_SHADOW", outcome, "PARTIAL"


if __name__ == "__main__":
    django.setup()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with Path("docs/v734/route_acceptance_plan.csv").open(encoding="utf-8-sig") as plan:
        with args.out.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["ID", "name", "resolver", "admin_guest", "business_contract"])
            writer.writerows(verify(plan))

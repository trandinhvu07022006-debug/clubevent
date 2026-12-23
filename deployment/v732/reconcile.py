"""Read-only, in-memory comparison. Never emit row values or private digests."""
import hashlib
import json
import re
import sys

from .restore import backup, home, isolated


def snapshot(db):
    with db.cursor() as cursor:
        def rows(sql):
            cursor.execute(sql)
            return cursor.fetchall()

        rows("START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY")
        counts = backup.counts(db)
        data = {}
        for table in counts:
            fields = [r[0] for r in rows(f"SHOW COLUMNS FROM `{table}`")
                      if table != "social_chatmessage" or r[0] not in ("client_nonce", "edited_at")]
            cols = ",".join(f"`{f}`" for f in fields)
            data[table] = sorted(hashlib.sha256(repr(row).encode()).digest()
                                 for row in rows(f"SELECT {cols} FROM `{table}`"))
        fk = rows("SELECT table_name,column_name,referenced_table_name,referenced_column_name "
                  "FROM information_schema.key_column_usage WHERE table_schema=DATABASE() "
                  "AND referenced_table_name IS NOT NULL")
        orphans = sum(rows(f"SELECT COUNT(*) FROM `{t}` a LEFT JOIN `{r}` b ON a.`{i}`=b.`{j}` "
                           f"WHERE a.`{i}` IS NOT NULL AND b.`{j}` IS NULL")[0][0]
                      for t, i, r, j in fk)
        idx = rows("SELECT table_name,index_name,non_unique,seq_in_index,column_name,sub_part,index_type "
                   "FROM information_schema.statistics WHERE table_schema=DATABASE()")
        migrations = set(rows("SELECT app,name FROM django_migrations"))
        return counts, data, set(fk), orphans, set(idx), migrations


def compare(schema):
    if not re.fullmatch(r"v732_restore_[a-f0-9]{12}", schema):
        raise ValueError("Expected rehearsal")
    with backup.release.dbconn(backup.release.LIVE) as db:
        before, values, fk, errors, idx, old = snapshot(db)
    clone, _ = isolated()
    with clone:
        clone.select_db(schema)
        after, now, keys, missing, indexes, new = snapshot(clone)
        with clone.cursor() as q:
            q.execute("SHOW COLUMNS FROM social_chatmessage LIKE 'client_nonce'")
            migrated = bool(q.fetchone())
            if migrated:
                q.execute("SELECT COUNT(*) FROM social_chatmessage WHERE client_nonce IS NOT NULL "
                          "OR edited_at IS NOT NULL")
                if q.fetchone()[0]:
                    raise ValueError("Historical messages changed")
    delta = new - old
    changed = sorted(t for t in set(before) | set(after) if values.get(t) != now.get(t))
    added = indexes - idx
    print("tables/rows/FK/orphans/indexes", len(after), sum(after.values()), len(keys), missing,
          len({r[:2] for r in indexes}), "changed", changed, "extra migration rows", len(delta))
    print("added indexes", sorted(added))
    if (errors or missing or keys != fk or idx - indexes or old - new
            or changed != (["django_migrations"] if migrated else [])
            or not set(values["django_migrations"]).issubset(now["django_migrations"])
            or len(delta) != (11 if migrated else 0)
            or any(r[:3] != ("social_chatmessage", "chat_send_once", 0) for r in added)
            or len(added) != (3 if migrated else 0)):
        raise ValueError("Unexpected difference")
    return before, after, sorted(delta)


if __name__ == "__main__":
    compare(sys.argv[1] if len(sys.argv) > 1 else json.loads((home() / "profile.json").read_text())["schema"])

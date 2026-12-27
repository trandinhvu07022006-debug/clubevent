"""Exercise five local MySQL roles in a new QA schema. Requires the v732 instance guard."""
import json
import secrets

import pymysql

from deployment.v732.restore import isolated


def run():
    admin, _ = isolated()
    nonce = secrets.token_hex(6)
    schema = "v734_acl_" + nonce
    # Keep wildcard characters in the database name literal in GRANT patterns.
    grant_schema = schema.replace("_", r"\_")
    grants = {
        "runtime": "SELECT, INSERT, UPDATE, DELETE",
        "migration": "SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, DROP, REFERENCES",
        "backup": "SELECT, SHOW VIEW",
        "qa": "SELECT, INSERT, UPDATE, DELETE",
        "rehearsal": "SELECT",
    }
    roles = {}
    results = {}
    try:
        with admin.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE `{schema}`")
            cursor.execute(f"CREATE TABLE `{schema}`.fixture (id INT PRIMARY KEY)")
            for role, privileges in grants.items():
                user = role + "_" + nonce
                password = secrets.token_urlsafe(32)
                cursor.execute("CREATE USER %s@'127.0.0.1' IDENTIFIED BY %s", (user, password))
                roles[role] = (user, password)
                cursor.execute(f"GRANT {privileges} ON `{grant_schema}`.* TO %s@'127.0.0.1'", (user,))
        for role, (user, password) in roles.items():
            with pymysql.connect(host="127.0.0.1", port=18932, user=user, password=password,
                                 database=schema, autocommit=True) as session, session.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) FROM fixture")
                assert cursor.fetchone() == (0,)
                for action, sql, allowed in [
                    ("insert", "INSERT INTO fixture VALUES (1)", role in {"runtime", "qa", "migration"}),
                    ("update", "UPDATE fixture SET id=2 WHERE id=1", role in {"runtime", "qa", "migration"}),
                    ("delete", "DELETE FROM fixture WHERE id=2", role in {"runtime", "qa", "migration"}),
                    ("ddl", "CREATE TABLE stage (id INT)", role == "migration"),
                    ("admin", "SELECT User FROM mysql.user LIMIT 0", False),
                ]:
                    try:
                        cursor.execute(sql)
                        granted = True
                    except pymysql.MySQLError as exc:
                        if exc.args[0] != 1142:
                            raise
                        granted = False
                    if granted != allowed:
                        raise RuntimeError(f"Unexpected privilege for {role}/{action}")
                    results[role + "/" + action] = "allowed" if granted else "denied"
                    if action == "ddl" and granted:
                        cursor.execute("DROP TABLE stage")
    finally:
        with admin.cursor() as cursor:
            for user, _ in roles.values():
                cursor.execute("DROP USER %s@'127.0.0.1'", (user,))
            cursor.execute(f"DROP DATABASE IF EXISTS `{schema}`")
        admin.close()
    return results


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True))

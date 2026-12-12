"""Build marhaba/sql/marhabadb_full.sql: the complete v3 database (schema + data) for
MySQL Workbench / phpMyAdmin.

Data source: a mysqldump of the existing marhabadb (the data Amine edited himself).
It is loaded into a temporary SQLite database, upgraded with the same code the app
uses (marhaba.upgrade.migrate -> riad coordinates, photos, guide accounts) plus the
v3 demo content (chat, owner replies, review photos), then written back as MySQL.

    python tools/build_full_dump.py path/to/marhabadb.sql
    python tools/build_full_dump.py            # no dump given: fresh demo data from seed.py
"""
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from marhaba.db import Database, init_schema  # noqa: E402

TABLES = ["users", "cities", "riads", "rooms", "room_bookings", "guides", "guide_bookings",
          "payments", "reviews", "riad_photos", "messages", "review_photos", "password_resets"]
OUT = os.path.join(ROOT, "marhaba", "sql", "marhabadb_full.sql")


# ------------------------------------------------------------ read mysqldump
def parse_values(text):
    """Parse '(1,'a\\'b',NULL),(2,...)' into a list of tuples."""
    rows, row, i, n = [], None, 0, len(text)
    while i < n:
        c = text[i]
        if c == "(" and row is None:
            row, i = [], i + 1
            continue
        if row is None:
            i += 1
            continue
        if c == "'":
            buf, i = [], i + 1
            while text[i] != "'":
                if text[i] == "\\":
                    i += 1
                    buf.append({"n": "\n", "r": "\r", "t": "\t", "0": "\0"}.get(text[i], text[i]))
                else:
                    buf.append(text[i])
                i += 1
            row.append("".join(buf))
            i += 1
        elif c in ",\n ":
            i += 1
        elif c == ")":
            rows.append(tuple(row))
            row, i = None, i + 1
        else:
            m = re.match(r"NULL|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", text[i:])
            tok = m.group(0)
            row.append(None if tok == "NULL" else (float(tok) if any(x in tok for x in ".eE") else int(tok)))
            i += len(tok)
    return rows


def load_mysqldump(path, db):
    sql = open(path, encoding="utf-8").read()
    columns = {}
    for name, body in re.findall(r"CREATE TABLE `(\w+)` \((.*?)\n\)", sql, re.S):
        columns[name] = re.findall(r"^\s+`(\w+)`", body, re.M)
    counts = {}
    for name in TABLES:
        for values in re.findall(rf"INSERT INTO `{name}` VALUES (.*?);\n", sql, re.S):
            cols = columns[name]
            marks = ",".join("?" for _ in cols)
            for row in parse_values(values):
                db.execute(f"INSERT INTO {name} ({','.join(cols)}) VALUES ({marks})", row)
                counts[name] = counts.get(name, 0) + 1
    db.commit()
    return counts


# ------------------------------------------------------------ write MySQL
def literal(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return str(int(v))
    if isinstance(v, (int, float)):
        return repr(v)
    s = str(v).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n").replace("\r", "\\r")
    return f"'{s}'"


def write_mysql(db, out):
    schema = open(os.path.join(ROOT, "marhaba", "sql", "schema_mysql.sql"), encoding="utf-8").read()
    lines = [
        "-- Marhaba: Riad & Local Guide Booking Platform — complete database (version 3)",
        "-- Schema + data. Import in MySQL Workbench: Server > Data Import > Import from Self-Contained File,",
        "-- or: mysql -u root -p < marhabadb_full.sql",
        "-- Works on MySQL 8.0+ and MariaDB 10.4+ (XAMPP).",
        "",
        "CREATE DATABASE IF NOT EXISTS marhabadb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;",
        "USE marhabadb;",
        "SET NAMES utf8mb4;",
        "",
        schema.strip(),
        "",
        "-- ------------------------------------------------------------- data",
        "SET FOREIGN_KEY_CHECKS = 0;",
    ]
    total = {}
    for t in TABLES:
        rows = db.query(f"SELECT * FROM {t} ORDER BY id")
        total[t] = len(rows)
        if not rows:
            continue
        cols = list(rows[0].keys())
        lines.append(f"\n-- {t} ({len(rows)} rows)")
        for k in range(0, len(rows), 50):
            chunk = rows[k:k + 50]
            vals = ",\n".join("(" + ",".join(literal(r[c]) for c in cols) + ")" for r in chunk)
            lines.append(f"INSERT INTO {t} ({','.join(cols)}) VALUES\n{vals};")
    lines += ["", "SET FOREIGN_KEY_CHECKS = 1;", ""]
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return total


def main():
    tmp = os.path.join(tempfile.mkdtemp(), "build.db")
    db = Database("sqlite:///" + tmp)
    init_schema(db)
    if len(sys.argv) > 1:
        print("Loaded from dump:", load_mysqldump(sys.argv[1], db))
        from marhaba.seed import demo_extras
        from marhaba.upgrade import migrate
        print("Upgrade:", migrate(db))
        demo = db.scalar("SELECT id FROM users WHERE username = 'tourist'")
        li_na = db.scalar("SELECT id FROM guides WHERE name LIKE 'Li Na%' ORDER BY id")
        if demo and li_na:
            demo_extras(db, demo, li_na)
    else:
        from marhaba.seed import seed
        seed(db)
    print("Written:", write_mysql(db, OUT), "->", OUT)
    db.close()


if __name__ == "__main__":
    main()

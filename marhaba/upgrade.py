"""Version 2 of the database: riad photos, real locations, guide accounts,
tourist–guide messages and reviews with photos / replies.

`migrate(db)` upgrades an existing database (e.g. your marhabadb) WITHOUT
deleting any data. It is safe to run many times; run.py calls it at start-up.
`apply_v2_data(db)` fills the new columns/tables for riads and guides that
do not have the data yet.
"""
import os
import re

from werkzeug.security import generate_password_hash

from . import services as svc

SQL_DIR = os.path.join(os.path.dirname(__file__), "sql")

# photos in static/img/photos, chosen per city
PHOTOS = {
    "arcade": ("img/photos/riad-arcade-courtyard.jpg", "Arcaded courtyard with lanterns"),
    "pool": ("img/photos/riad-pool-patio.jpg", "Patio with zellige plunge pool"),
    "salon": ("img/photos/riad-salon.jpg", "Moroccan salon with fireplace"),
    "kasbah": ("img/photos/kasbah-sunset.jpg", "Kasbah at sunset"),
    "chaouen": ("img/photos/chefchaouen-terrace.jpg", "Terrace over the blue medina"),
    "fountain": ("img/photos/riad-night-fountain.jpg", "Courtyard fountain at night"),
    "atrium": ("img/photos/riad-green-atrium.jpg", "Atrium with green-tiled galleries"),
    "suite": ("img/photos/riad-suite.jpg", "Suite with carved headboard"),
}
CITY_PHOTOS = {
    "Chefchaouen": ["chaouen", "pool", "salon", "suite", "arcade"],
    "Marrakech": ["pool", "arcade", "suite", "salon", "fountain"],
    "Fès": ["atrium", "fountain", "arcade", "suite", "salon"],
    "Essaouira": ["pool", "salon", "suite", "arcade"],
    "Merzouga": ["kasbah", "salon", "suite", "pool"],
    "Rabat": ["arcade", "fountain", "suite", "salon"],
}
DEFAULT_PHOTOS = ["arcade", "pool", "suite", "salon"]

# (fictional) riads placed inside the real medinas
RIAD_COORDS = {
    "Dar Azraq": (35.16880, -5.26360), "Riad Ras El Ma": (35.17160, -5.25850),
    "Riad Yasmine Rouge": (31.62950, -7.98900), "Dar Koutoubia": (31.62580, -7.99300),
    "Riad Palmeraie": (31.66800, -7.96000), "Dar Fassia": (34.06400, -4.97700),
    "Riad Karaouiyine": (34.06470, -4.97330), "Dar Mogador": (31.51250, -9.77000),
    "Riad Alizé": (31.51400, -9.76800), "Kasbah Erg Chebbi": (31.14500, -4.02000),
    "Desert Star Camp": (31.12000, -3.98000), "Riad Oudaya": (34.03100, -6.83600),
}
GUIDE_PASSWORD = "Guide123"


def _username_for(name, taken):
    base = re.sub(r"[^a-z]", "", name.split("(")[0].split()[0].lower()) or "guide"
    if base == "li":
        base = "lina"
    user, n = base, 1
    while user in taken:
        n += 1
        user = f"{base}{n}"
    return user


def apply_v2_data(db, now=None):
    now = now or svc.now_str()
    changed = False
    riads = db.query("SELECT r.id, r.name, r.lat, r.lng, c.name_en AS city FROM riads r JOIN cities c ON c.id = r.city_id ORDER BY r.id")
    for r in riads:
        if r["lat"] is None or r["lng"] is None:
            lat, lng = RIAD_COORDS.get(r["name"], (None, None))
            if lat is None:
                lon_c, lat_c = svc.CITY_COORDS.get(r["city"], (-6.8, 33.0))
                lat, lng = lat_c + (r["id"] % 5 - 2) * 0.002, lon_c + (r["id"] % 3 - 1) * 0.002
            db.execute("UPDATE riads SET lat = ?, lng = ? WHERE id = ?", (lat, lng, r["id"]))
            changed = True
        if not db.scalar("SELECT COUNT(*) AS n FROM riad_photos WHERE riad_id = ?", (r["id"],)):
            keys = CITY_PHOTOS.get(r["city"], DEFAULT_PHOTOS)
            start = r["id"] % 2  # neighbouring riads start with different photos
            order = keys[start:] + keys[:start]
            for k, key in enumerate(order):
                path, caption = PHOTOS[key]
                db.execute("INSERT INTO riad_photos (riad_id, path, caption, sort_order, created_at) VALUES (?, ?, ?, ?, ?)",
                           (r["id"], path, caption, k, now))
            changed = True
    taken = {u["username"] for u in db.query("SELECT username FROM users")}
    for gd in db.query("SELECT id, name FROM guides WHERE user_id IS NULL ORDER BY id"):
        username = _username_for(gd["name"], taken)
        taken.add(username)
        uid = db.execute(
            "INSERT INTO users (username, email, password_hash, full_name, phone, nationality, role, is_active, created_at)"
            " VALUES (?, ?, ?, ?, '', 'Morocco', 'guide', 1, ?)",
            (username, f"{username}@guides.marhaba.ma", generate_password_hash(GUIDE_PASSWORD), gd["name"], now))
        db.execute("UPDATE guides SET user_id = ? WHERE id = ?", (uid, gd["id"]))
        changed = True
    db.commit()
    return changed


# ------------------------------------------------------------- schema upgrade
def _has_column(db, table, column):
    try:
        db.query(f"SELECT {column} FROM {table} LIMIT 1")
        return True
    except Exception:  # noqa: BLE001
        db.rollback()
        return False


def _has_table(db, table):
    return _has_column(db, table, "id")


def _create_statements(kind, tables):
    with open(os.path.join(SQL_DIR, f"schema_{kind}.sql"), encoding="utf-8") as f:
        text = f.read()
    out = []
    for t in tables:
        m = re.search(rf"CREATE TABLE {t} \(.*?\)( ENGINE=InnoDB DEFAULT CHARSET=utf8mb4)?;", text, re.S)
        out.append(m.group(0).replace(f"CREATE TABLE {t}", f"CREATE TABLE IF NOT EXISTS {t}"))
        for idx in re.findall(rf"CREATE INDEX \w+ ON {t}\(.*?\);", text):
            out.append(idx.replace("CREATE INDEX", "CREATE INDEX IF NOT EXISTS"))
    return out


def migrate(db):
    """Bring an existing older database to the current version. Returns a list of what was done."""
    done = []
    mysql = db.kind == "mysql"
    add = [("riads", "lat", "DECIMAL(9,6)" if mysql else "REAL"), ("riads", "lng", "DECIMAL(9,6)" if mysql else "REAL"),
           ("guides", "user_id", "INT" if mysql else "INTEGER"), ("reviews", "reply", "VARCHAR(600)"),
           ("reviews", "reply_by", "INT" if mysql else "INTEGER"), ("reviews", "replied_at", "DATETIME" if mysql else "TEXT")]
    for table, col, typ in add:
        if not _has_column(db, table, col):
            db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
            done.append(f"{table}.{col}")
    if mysql and "guides.user_id" in done:
        for stmt in ("ALTER TABLE guides ADD CONSTRAINT uq_guides_user UNIQUE (user_id)",
                     "ALTER TABLE guides ADD CONSTRAINT fk_guides_user FOREIGN KEY (user_id) REFERENCES users(id)",
                     "ALTER TABLE reviews ADD CONSTRAINT fk_rev_reply_by FOREIGN KEY (reply_by) REFERENCES users(id)"):
            try:
                db.execute(stmt)
            except Exception:  # noqa: BLE001
                db.rollback()
    missing = [t for t in ("riad_photos", "messages", "review_photos", "password_resets") if not _has_table(db, t)]
    if missing:
        for stmt in _create_statements("mysql" if mysql else "sqlite", missing):
            db.execute(stmt)
        done += missing
    if mysql:
        allows_guide = db.scalar(
            "SELECT COUNT(*) AS n FROM information_schema.CHECK_CONSTRAINTS"
            " WHERE CONSTRAINT_SCHEMA = DATABASE() AND CONSTRAINT_NAME = 'chk_users_role' AND CHECK_CLAUSE LIKE ?",
            ("%guide%",))
        if not allows_guide:
            for stmt in ("ALTER TABLE users DROP CHECK chk_users_role", "ALTER TABLE users DROP CONSTRAINT chk_users_role"):
                try:
                    db.execute(stmt)
                    break
                except Exception:  # noqa: BLE001
                    db.rollback()
            db.execute("ALTER TABLE users ADD CONSTRAINT chk_users_role CHECK (role IN ('tourist', 'admin', 'guide'))")
            done.append("users.role += guide")
    db.commit()
    if apply_v2_data(db):
        done.append("photos / locations / guide accounts")
    return done

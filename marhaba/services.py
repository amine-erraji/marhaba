"""Business logic of the platform.

Every function receives a ``Database`` object so it can be unit-tested
without going through HTTP. Functions raise ``ServiceError`` with a
translation key when a business rule is violated; routes turn that into a
flash message in the user's language.
"""
import datetime
import hashlib
import random
import re
import secrets
import string

from werkzeug.security import check_password_hash, generate_password_hash

ACTIVE_STATUSES = ("pending", "confirmed")
PAYMENT_METHODS = ("alipay", "wechat", "unionpay", "card")
BOOKING_STATUSES = ("pending", "confirmed", "completed", "cancelled")
MAX_NIGHTS = 30
MAX_ADVANCE_DAYS = 365


class ServiceError(Exception):
    """A business-rule violation. ``key`` is an i18n message key."""

    def __init__(self, key, **params):
        super().__init__(key)
        self.key = key
        self.params = params


# --------------------------------------------------------------- helpers
def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today():
    return datetime.date.today()


def parse_date(value):
    if isinstance(value, datetime.date):
        return value
    try:
        return datetime.datetime.strptime(str(value).strip(), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ServiceError("err_invalid_date")


def make_code(prefix):
    stamp = datetime.datetime.now().strftime("%y%m%d%H%M%S")
    tail = "".join(random.choices(string.digits, k=4))
    return f"{prefix}{stamp}{tail}"


def to_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------ module 1: users
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def validate_password(password):
    if len(password or "") < 6 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise ServiceError("err_password_weak")


def register_user(db, username, email, password, full_name, phone="", nationality="", role="tourist"):
    username = (username or "").strip()
    email = (email or "").strip().lower()
    full_name = (full_name or "").strip()
    if not USERNAME_RE.match(username):
        raise ServiceError("err_username_format")
    if not EMAIL_RE.match(email):
        raise ServiceError("err_email_format")
    if not full_name or len(full_name) > 80:
        raise ServiceError("err_full_name")
    validate_password(password)
    if db.query("SELECT id FROM users WHERE username = ?", (username,), one=True):
        raise ServiceError("err_username_taken")
    if db.query("SELECT id FROM users WHERE email = ?", (email,), one=True):
        raise ServiceError("err_email_taken")
    user_id = db.execute(
        "INSERT INTO users (username, email, password_hash, full_name, phone, nationality, role, is_active, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)",
        (username, email, generate_password_hash(password), full_name,
         (phone or "").strip(), (nationality or "").strip(), role, now_str()),
    )
    db.commit()
    return user_id


def authenticate(db, login, password):
    login = (login or "").strip()
    user = db.query(
        "SELECT * FROM users WHERE username = ? OR email = ?", (login, login.lower()), one=True
    )
    if not user or not check_password_hash(user["password_hash"], password or ""):
        raise ServiceError("err_login_failed")
    if not user["is_active"]:
        raise ServiceError("err_account_disabled")
    return user


def update_profile(db, user_id, full_name, phone, nationality):
    full_name = (full_name or "").strip()
    if not full_name or len(full_name) > 80:
        raise ServiceError("err_full_name")
    db.execute(
        "UPDATE users SET full_name = ?, phone = ?, nationality = ? WHERE id = ?",
        (full_name, (phone or "").strip(), (nationality or "").strip(), user_id),
    )
    db.commit()


# ------------------------------------------------------------ forgotten password
RESET_MINUTES = 30          # a reset link is valid for 30 minutes
RESET_MAX_PER_HOUR = 3      # protects the mailbox of the user from spam


def _token_hash(token):
    return hashlib.sha256((token or "").encode()).hexdigest()


def request_password_reset(db, email, now=None):
    """Create a one-time reset token for the account that owns this email.

    Returns (user, token) or (None, None) when no active account uses the email. Only the
    SHA-256 hash of the token is stored, so a copy of the database cannot be used to reset.
    """
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email):
        raise ServiceError("err_email_format")
    user = db.query("SELECT id, username, full_name, email, is_active FROM users WHERE LOWER(email) = ?",
                    (email,), one=True)
    if not user or not user["is_active"]:
        return None, None
    now = now or datetime.datetime.now()
    hour_ago = (now - datetime.timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
    recent = db.scalar("SELECT COUNT(*) FROM password_resets WHERE user_id = ? AND created_at > ?", (user["id"], hour_ago))
    if recent >= RESET_MAX_PER_HOUR:
        raise ServiceError("err_reset_too_many")
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    token = secrets.token_urlsafe(32)
    db.execute("UPDATE password_resets SET used_at = ? WHERE user_id = ? AND used_at IS NULL", (stamp, user["id"]))
    db.execute("INSERT INTO password_resets (user_id, token_hash, expires_at, created_at) VALUES (?, ?, ?, ?)",
               (user["id"], _token_hash(token),
                (now + datetime.timedelta(minutes=RESET_MINUTES)).strftime("%Y-%m-%d %H:%M:%S"), stamp))
    db.commit()
    return user, token


def user_for_reset_token(db, token, now=None):
    """The user of a valid (not used, not expired) token, else None."""
    if not token:
        return None
    now = (now or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    return db.query(
        "SELECT u.id, u.username, u.full_name, u.email, p.id AS reset_id FROM password_resets p"
        " JOIN users u ON u.id = p.user_id"
        " WHERE p.token_hash = ? AND p.used_at IS NULL AND p.expires_at > ? AND u.is_active = 1",
        (_token_hash(token), now), one=True)


def reset_password(db, token, new_password, confirm_password, now=None):
    user = user_for_reset_token(db, token, now)
    if not user:
        raise ServiceError("err_reset_invalid")
    if new_password != confirm_password:
        raise ServiceError("err_password_mismatch")
    validate_password(new_password)
    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (generate_password_hash(new_password), user["id"]))
    db.execute("UPDATE password_resets SET used_at = ? WHERE user_id = ? AND used_at IS NULL",
               ((now or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M:%S"), user["id"]))
    db.commit()
    return user


def change_password(db, user_id, old_password, new_password):
    user = db.query("SELECT password_hash FROM users WHERE id = ?", (user_id,), one=True)
    if not user or not check_password_hash(user["password_hash"], old_password or ""):
        raise ServiceError("err_old_password")
    validate_password(new_password)
    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (generate_password_hash(new_password), user_id))
    db.commit()


# ---------------------------------------------------- module 2: riads & search
def rating_summary(db, target_type, target_id):
    row = db.query(
        "SELECT COUNT(*) AS n, AVG(rating) AS avg FROM reviews"
        " WHERE target_type = ? AND target_id = ? AND is_visible = 1",
        (target_type, target_id), one=True,
    )
    return {"count": row["n"] or 0, "avg": round(float(row["avg"]), 1) if row["avg"] else None}


def search_riads(db, city_id=None, keyword="", guests=None, max_price=None,
                 check_in=None, check_out=None, sort="recommended"):
    """Return active riads matching the filters with their min price and rating."""
    sql = (
        "SELECT r.*, c.name_en AS city_en, c.name_fr AS city_fr, c.name_zh AS city_zh,"
        " c.name_ar AS city_ar, c.theme AS theme,"
        " (SELECT MIN(price_per_night) FROM rooms m WHERE m.riad_id = r.id AND m.is_active = 1) AS min_price,"
        " (SELECT MAX(capacity) FROM rooms m WHERE m.riad_id = r.id AND m.is_active = 1) AS max_capacity"
        " FROM riads r JOIN cities c ON c.id = r.city_id WHERE r.is_active = 1"
    )
    params = []
    if city_id:
        sql += " AND r.city_id = ?"
        params.append(city_id)
    if keyword:
        sql += " AND (r.name LIKE ? OR r.description LIKE ? OR r.address LIKE ?)"
        like = f"%{keyword.strip()}%"
        params += [like, like, like]
    riads = db.query(sql, params)

    result = []
    for r in riads:
        if r["min_price"] is None:
            continue
        rooms = db.query("SELECT * FROM rooms WHERE riad_id = ? AND is_active = 1", (r["id"],))
        if guests:
            rooms = [m for m in rooms if m["capacity"] >= guests]
        if max_price:
            rooms = [m for m in rooms if m["price_per_night"] <= max_price]
        if check_in and check_out:
            rooms = [m for m in rooms if is_room_available(db, m["id"], check_in, check_out)]
        if not rooms:
            continue
        r["match_price"] = min(m["price_per_night"] for m in rooms)
        r["rating"] = rating_summary(db, "riad", r["id"])
        result.append(r)

    if sort == "price_asc":
        result.sort(key=lambda r: r["match_price"])
    elif sort == "price_desc":
        result.sort(key=lambda r: -r["match_price"])
    elif sort == "rating":
        result.sort(key=lambda r: -(r["rating"]["avg"] or 0))
    else:  # recommended: stars, then rating
        result.sort(key=lambda r: (-r["stars"], -(r["rating"]["avg"] or 0)))
    return result


def validate_riad(data):
    name = (data.get("name") or "").strip()
    address = (data.get("address") or "").strip()
    stars = to_int(data.get("stars"), 0)
    city_id = to_int(data.get("city_id"))
    if not name or len(name) > 100:
        raise ServiceError("err_riad_name")
    if not address:
        raise ServiceError("err_riad_address")
    if not 1 <= stars <= 5:
        raise ServiceError("err_riad_stars")
    if not city_id:
        raise ServiceError("err_city_required")
    def coord(key, lo, hi):
        raw = (data.get(key) or "").strip() if isinstance(data.get(key), str) else data.get(key)
        if raw in (None, ""):
            return None
        try:
            v = float(raw)
        except (TypeError, ValueError):
            raise ServiceError("err_coords")
        if not lo <= v <= hi:
            raise ServiceError("err_coords")
        return v

    return {
        "name": name, "address": address, "stars": stars, "city_id": city_id,
        "description": (data.get("description") or "").strip(),
        "amenities": (data.get("amenities") or "").strip(),
        "lat": coord("lat", 20, 37), "lng": coord("lng", -18, 0),
    }


def save_riad(db, data, riad_id=None, image=None):
    v = validate_riad(data)
    if riad_id:
        db.execute(
            "UPDATE riads SET city_id=?, name=?, address=?, description=?, amenities=?, stars=?, lat=?, lng=? WHERE id=?",
            (v["city_id"], v["name"], v["address"], v["description"], v["amenities"], v["stars"], v["lat"], v["lng"], riad_id),
        )
    else:
        riad_id = db.execute(
            "INSERT INTO riads (city_id, name, address, description, amenities, stars, lat, lng, is_active, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)",
            (v["city_id"], v["name"], v["address"], v["description"], v["amenities"], v["stars"], v["lat"], v["lng"], now_str()),
        )
    if image:
        n = db.scalar("SELECT COALESCE(MIN(sort_order), 0) AS n FROM riad_photos WHERE riad_id = ?", (riad_id,))
        db.execute("INSERT INTO riad_photos (riad_id, path, caption, sort_order, created_at) VALUES (?, ?, ?, ?, ?)",
                   (riad_id, image, v["name"], (n or 0) - 1, now_str()))
    db.commit()
    return riad_id


ROOM_TYPES = ("single", "double", "twin", "family", "suite")


def save_room(db, riad_id, data, room_id=None):
    name = (data.get("name") or "").strip()
    room_type = data.get("room_type")
    capacity = to_int(data.get("capacity"), 0)
    try:
        price = float(data.get("price_per_night"))
    except (TypeError, ValueError):
        price = 0
    if not name:
        raise ServiceError("err_room_name")
    if room_type not in ROOM_TYPES:
        raise ServiceError("err_room_type")
    if not 1 <= capacity <= 10:
        raise ServiceError("err_room_capacity")
    if price <= 0:
        raise ServiceError("err_price")
    if room_id:
        db.execute(
            "UPDATE rooms SET name=?, room_type=?, capacity=?, price_per_night=? WHERE id=? AND riad_id=?",
            (name, room_type, capacity, price, room_id, riad_id),
        )
    else:
        room_id = db.execute(
            "INSERT INTO rooms (riad_id, name, room_type, capacity, price_per_night, is_active)"
            " VALUES (?, ?, ?, ?, ?, 1)",
            (riad_id, name, room_type, capacity, price),
        )
    db.commit()
    return room_id


# ------------------------------------------------- module 3: room booking
def nights_between(check_in, check_out):
    return (parse_date(check_out) - parse_date(check_in)).days


def is_room_available(db, room_id, check_in, check_out, exclude_booking_id=None):
    """Two stays overlap when existing.check_in < new.check_out AND existing.check_out > new.check_in."""
    ci, co = parse_date(check_in).isoformat(), parse_date(check_out).isoformat()
    sql = (
        "SELECT COUNT(*) AS n FROM room_bookings WHERE room_id = ? AND status IN ('pending','confirmed')"
        " AND check_in < ? AND check_out > ?"
    )
    params = [room_id, co, ci]
    if exclude_booking_id:
        sql += " AND id <> ?"
        params.append(exclude_booking_id)
    return db.scalar(sql, params) == 0


def quote_room(db, room_id, check_in, check_out, guests, on_date=None):
    """Validate a stay request and return (room, nights, total). Raises ServiceError."""
    on_date = on_date or today()
    ci, co = parse_date(check_in), parse_date(check_out)
    room = db.query(
        "SELECT m.*, r.is_active AS riad_active, r.name AS riad_name FROM rooms m"
        " JOIN riads r ON r.id = m.riad_id WHERE m.id = ?", (room_id,), one=True,
    )
    if not room or not room["is_active"] or not room["riad_active"]:
        raise ServiceError("err_room_not_found")
    if ci < on_date:
        raise ServiceError("err_date_past")
    if (ci - on_date).days > MAX_ADVANCE_DAYS:
        raise ServiceError("err_date_too_far")
    nights = (co - ci).days
    if nights <= 0:
        raise ServiceError("err_checkout_before_checkin")
    if nights > MAX_NIGHTS:
        raise ServiceError("err_too_many_nights", max=MAX_NIGHTS)
    guests = to_int(guests, 0)
    if guests < 1 or guests > room["capacity"]:
        raise ServiceError("err_guests_capacity", capacity=room["capacity"])
    if not is_room_available(db, room_id, ci, co):
        raise ServiceError("err_room_unavailable")
    return room, nights, round(nights * room["price_per_night"], 2)


def create_room_booking(db, user_id, room_id, check_in, check_out, guests, on_date=None):
    room, nights, total = quote_room(db, room_id, check_in, check_out, guests, on_date)
    booking_no = make_code("RB")
    booking_id = db.execute(
        "INSERT INTO room_bookings (booking_no, user_id, room_id, check_in, check_out, guests, total_price, status, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
        (booking_no, user_id, room_id, parse_date(check_in).isoformat(), parse_date(check_out).isoformat(),
         int(guests), total, now_str()),
    )
    db.commit()
    return booking_id


# ------------------------------------------------- module 4: guide booking
def is_guide_available(db, guide_id, tour_date):
    n = db.scalar(
        "SELECT COUNT(*) AS n FROM guide_bookings WHERE guide_id = ? AND tour_date = ?"
        " AND status IN ('pending','confirmed')",
        (guide_id, parse_date(tour_date).isoformat()),
    )
    return n == 0


def guide_busy_dates(db, guide_id, start=None, days=60):
    start = start or today()
    end = start + datetime.timedelta(days=days)
    rows = db.query(
        "SELECT tour_date FROM guide_bookings WHERE guide_id = ? AND status IN ('pending','confirmed')"
        " AND tour_date >= ? AND tour_date <= ?",
        (guide_id, start.isoformat(), end.isoformat()),
    )
    return sorted(r["tour_date"] for r in rows)


def guide_price(guide, people):
    """Day rate covers up to 4 people; each extra person adds 15%."""
    extra = max(0, people - 4)
    return round(guide["price_per_day"] * (1 + 0.15 * extra), 2)


def create_guide_booking(db, user_id, guide_id, tour_date, people, note="", on_date=None):
    on_date = on_date or today()
    d = parse_date(tour_date)
    guide = db.query("SELECT * FROM guides WHERE id = ?", (guide_id,), one=True)
    if not guide or not guide["is_active"]:
        raise ServiceError("err_guide_not_found")
    if d <= on_date:
        raise ServiceError("err_tour_date_future")
    if (d - on_date).days > MAX_ADVANCE_DAYS:
        raise ServiceError("err_date_too_far")
    people = to_int(people, 0)
    if people < 1 or people > guide["max_group"]:
        raise ServiceError("err_group_size", max=guide["max_group"])
    note = (note or "").strip()
    if len(note) > 300:
        raise ServiceError("err_note_long")
    if not is_guide_available(db, guide_id, d):
        raise ServiceError("err_guide_unavailable")
    total = guide_price(guide, people)
    booking_id = db.execute(
        "INSERT INTO guide_bookings (booking_no, user_id, guide_id, tour_date, people, total_price, note, status, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
        (make_code("GB"), user_id, guide_id, d.isoformat(), people, total, note, now_str()),
    )
    db.commit()
    return booking_id


def save_guide(db, data, guide_id=None, photo=None):
    name = (data.get("name") or "").strip()
    license_no = (data.get("license_no") or "").strip().upper()
    languages = (data.get("languages") or "").strip()
    city_id = to_int(data.get("city_id"))
    max_group = to_int(data.get("max_group"), 0)
    try:
        price = float(data.get("price_per_day"))
    except (TypeError, ValueError):
        price = 0
    if not name:
        raise ServiceError("err_guide_name")
    if not re.match(r"^[A-Z0-9-]{4,30}$", license_no):
        raise ServiceError("err_license")
    if not languages:
        raise ServiceError("err_languages")
    if not city_id:
        raise ServiceError("err_city_required")
    if price <= 0:
        raise ServiceError("err_price")
    if not 1 <= max_group <= 20:
        raise ServiceError("err_group_size", max=20)
    dup = db.query("SELECT id FROM guides WHERE license_no = ?", (license_no,), one=True)
    if dup and dup["id"] != guide_id:
        raise ServiceError("err_license_taken")
    values = (city_id, name, license_no, languages, (data.get("speciality") or "").strip(),
              (data.get("bio") or "").strip(), price, max_group)
    if guide_id:
        db.execute(
            "UPDATE guides SET city_id=?, name=?, license_no=?, languages=?, speciality=?, bio=?,"
            " price_per_day=?, max_group=? WHERE id=?", values + (guide_id,),
        )
    else:
        guide_id = db.execute(
            "INSERT INTO guides (city_id, name, license_no, languages, speciality, bio, price_per_day, max_group, is_active)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)", values,
        )
    if photo:
        db.execute("UPDATE guides SET photo = ? WHERE id = ?", (photo, guide_id))
    db.commit()
    return guide_id


# --------------------------------------------- payments & booking lifecycle
TABLES = {"room": "room_bookings", "guide": "guide_bookings"}


def get_booking(db, booking_type, booking_id):
    if booking_type not in TABLES:
        raise ServiceError("err_booking_not_found")
    return db.query(f"SELECT * FROM {TABLES[booking_type]} WHERE id = ?", (booking_id,), one=True)


def pay_booking(db, user_id, booking_type, booking_id, method):
    """Simulated payment (Alipay / WeChat Pay / UnionPay / card). No real money moves."""
    if method not in PAYMENT_METHODS:
        raise ServiceError("err_payment_method")
    booking = get_booking(db, booking_type, booking_id)
    if not booking or booking["user_id"] != user_id:
        raise ServiceError("err_booking_not_found")
    if booking["status"] != "pending":
        raise ServiceError("err_booking_not_payable")
    tx = make_code("TX" + method[:2].upper())
    db.execute(
        "INSERT INTO payments (transaction_no, user_id, booking_type, booking_id, method, amount, status, paid_at)"
        " VALUES (?, ?, ?, ?, ?, ?, 'paid', ?)",
        (tx, user_id, booking_type, booking_id, method, booking["total_price"], now_str()),
    )
    db.execute(f"UPDATE {TABLES[booking_type]} SET status = 'confirmed' WHERE id = ?", (booking_id,))
    db.commit()
    return tx


def booking_start(booking_type, booking):
    return parse_date(booking["check_in"] if booking_type == "room" else booking["tour_date"])


def cancel_booking(db, booking_type, booking_id, user_id=None, on_date=None, by_admin=False):
    """Tourists may cancel before the start date; admins at any time before completion.
    A paid booking is refunded."""
    on_date = on_date or today()
    booking = get_booking(db, booking_type, booking_id)
    if not booking or (not by_admin and booking["user_id"] != user_id):
        raise ServiceError("err_booking_not_found")
    if booking["status"] not in ACTIVE_STATUSES:
        raise ServiceError("err_booking_not_cancellable")
    if not by_admin and booking_start(booking_type, booking) <= on_date:
        raise ServiceError("err_cancel_too_late")
    db.execute(f"UPDATE {TABLES[booking_type]} SET status = 'cancelled' WHERE id = ?", (booking_id,))
    db.execute(
        "UPDATE payments SET status = 'refunded' WHERE booking_type = ? AND booking_id = ? AND status = 'paid'",
        (booking_type, booking_id),
    )
    db.commit()


def set_booking_status(db, booking_type, booking_id, status):
    """Admin workflow: pending -> confirmed -> completed, or cancel."""
    if status not in BOOKING_STATUSES:
        raise ServiceError("err_status")
    booking = get_booking(db, booking_type, booking_id)
    if not booking:
        raise ServiceError("err_booking_not_found")
    if status == "cancelled":
        return cancel_booking(db, booking_type, booking_id, by_admin=True)
    allowed = {"pending": ("confirmed",), "confirmed": ("completed",)}
    if status not in allowed.get(booking["status"], ()):
        raise ServiceError("err_status_transition")
    db.execute(f"UPDATE {TABLES[booking_type]} SET status = ? WHERE id = ?", (status, booking_id))
    db.commit()


# ------------------------------------------------- module 5: reviews
def can_review(db, user_id, target_type, target_id, on_date=None):
    """A tourist can review a riad / guide after a stay or tour that has ended."""
    on_date = (on_date or today()).isoformat()
    if target_type == "riad":
        n = db.scalar(
            "SELECT COUNT(*) AS n FROM room_bookings b JOIN rooms m ON m.id = b.room_id"
            " WHERE b.user_id = ? AND m.riad_id = ? AND (b.status = 'completed'"
            " OR (b.status = 'confirmed' AND b.check_out <= ?))",
            (user_id, target_id, on_date),
        )
    elif target_type == "guide":
        n = db.scalar(
            "SELECT COUNT(*) AS n FROM guide_bookings WHERE user_id = ? AND guide_id = ?"
            " AND (status = 'completed' OR (status = 'confirmed' AND tour_date < ?))",
            (user_id, target_id, on_date),
        )
    else:
        return False
    return n > 0


def has_reviewed(db, user_id, target_type, target_id):
    return bool(db.query(
        "SELECT id FROM reviews WHERE user_id = ? AND target_type = ? AND target_id = ?",
        (user_id, target_type, target_id), one=True,
    ))


def add_review(db, user_id, target_type, target_id, rating, comment, on_date=None):
    rating = to_int(rating, 0)
    comment = (comment or "").strip()
    if not 1 <= rating <= 5:
        raise ServiceError("err_rating")
    if len(comment) < 5 or len(comment) > 500:
        raise ServiceError("err_comment_length")
    if not can_review(db, user_id, target_type, target_id, on_date):
        raise ServiceError("err_review_not_allowed")
    if has_reviewed(db, user_id, target_type, target_id):
        raise ServiceError("err_review_duplicate")
    rid = db.execute(
        "INSERT INTO reviews (user_id, target_type, target_id, rating, comment, is_visible, created_at)"
        " VALUES (?, ?, ?, ?, ?, 1, ?)",
        (user_id, target_type, target_id, rating, comment, now_str()),
    )
    db.commit()
    return rid


def list_reviews(db, target_type, target_id):
    return db.query(
        "SELECT v.*, u.full_name, u.nationality FROM reviews v JOIN users u ON u.id = v.user_id"
        " WHERE v.target_type = ? AND v.target_id = ? AND v.is_visible = 1 ORDER BY v.created_at DESC",
        (target_type, target_id),
    )


# ------------------------------------------------- module 6: statistics
def dashboard_stats(db):
    kpi = {
        "users": db.scalar("SELECT COUNT(*) AS n FROM users WHERE role = 'tourist'"),
        "riads": db.scalar("SELECT COUNT(*) AS n FROM riads WHERE is_active = 1"),
        "guides": db.scalar("SELECT COUNT(*) AS n FROM guides WHERE is_active = 1"),
        "room_bookings": db.scalar("SELECT COUNT(*) AS n FROM room_bookings"),
        "guide_bookings": db.scalar("SELECT COUNT(*) AS n FROM guide_bookings"),
        "revenue": db.scalar("SELECT COALESCE(SUM(amount), 0) AS s FROM payments WHERE status = 'paid'") or 0,
        "pending": db.scalar("SELECT COUNT(*) AS n FROM room_bookings WHERE status = 'pending'")
        + db.scalar("SELECT COUNT(*) AS n FROM guide_bookings WHERE status = 'pending'"),
    }

    # bookings per month (last 6 months)
    months = []
    d = today().replace(day=1)
    for _ in range(6):
        months.append(d.strftime("%Y-%m"))
        d = (d - datetime.timedelta(days=1)).replace(day=1)
    months.reverse()
    per_month = {"months": months, "room": [], "guide": [], "revenue": []}
    for m in months:
        like = m + "%"
        per_month["room"].append(db.scalar("SELECT COUNT(*) AS n FROM room_bookings WHERE created_at LIKE ?", (like,)))
        per_month["guide"].append(db.scalar("SELECT COUNT(*) AS n FROM guide_bookings WHERE created_at LIKE ?", (like,)))
        per_month["revenue"].append(float(db.scalar(
            "SELECT COALESCE(SUM(amount), 0) AS s FROM payments WHERE status = 'paid' AND paid_at LIKE ?", (like,)) or 0))

    by_city = db.query(
        "SELECT c.name_en AS city, c.name_zh AS city_zh, COUNT(b.id) AS bookings,"
        " COALESCE(SUM(CASE WHEN b.status IN ('confirmed','completed') THEN b.total_price ELSE 0 END), 0) AS revenue"
        " FROM cities c LEFT JOIN riads r ON r.city_id = c.id LEFT JOIN rooms m ON m.riad_id = r.id"
        " LEFT JOIN room_bookings b ON b.room_id = m.id GROUP BY c.id, c.name_en, c.name_zh ORDER BY revenue DESC"
    )
    methods = db.query(
        "SELECT method, COUNT(*) AS n, SUM(amount) AS total FROM payments WHERE status = 'paid' GROUP BY method"
    )
    nationalities = db.query(
        "SELECT nat AS nationality, COUNT(*) AS n FROM (SELECT COALESCE(NULLIF(nationality, ''), 'Unknown') AS nat"
        " FROM users WHERE role = 'tourist') t GROUP BY nat ORDER BY n DESC"
    )
    top_riads = db.query(
        "SELECT r.name, COUNT(b.id) AS bookings FROM riads r JOIN rooms m ON m.riad_id = r.id"
        " JOIN room_bookings b ON b.room_id = m.id WHERE b.status <> 'cancelled'"
        " GROUP BY r.id, r.name ORDER BY bookings DESC LIMIT 5"
    )
    status_mix = db.query(
        "SELECT status, COUNT(*) AS n FROM (SELECT status FROM room_bookings UNION ALL"
        " SELECT status FROM guide_bookings) t GROUP BY status"
    )
    return {"kpi": kpi, "per_month": per_month, "by_city": by_city, "methods": methods,
            "nationalities": nationalities, "top_riads": top_riads, "status_mix": status_mix}


# ------------------------------------------------- premium home page data
SERVICE_FEE_RATE = 0.05      # platform service fee
CITY_TAX_PER_NIGHT = 25.0    # tourist tax per guest per night (MAD, estimate)
AMENITY_KEYWORDS = {
    "pool": ("pool", "plunge"), "wifi": ("wi-fi", "wifi"), "breakfast": ("breakfast",),
    "rooftop": ("rooftop", "terrace"), "hammam": ("hammam",), "view": ("view",),
    "dinner": ("dinner",), "parking": ("parking",),
}
CITY_COORDS = {  # lon, lat
    "Chefchaouen": (-5.27, 35.17), "Marrakech": (-7.99, 31.63), "Fès": (-5.00, 34.03),
    "Essaouira": (-9.77, 31.51), "Merzouga": (-4.01, 31.08), "Rabat": (-6.84, 34.02),
    "Tangier": (-5.81, 35.76), "Casablanca": (-7.59, 33.57), "Agadir": (-9.60, 30.42), "Oujda": (-1.91, 34.68),
}


def amenity_flags(text):
    t = (text or "").lower()
    return [k for k, words in AMENITY_KEYWORDS.items() if any(w in t for w in words)]


def price_with_fees(price_per_night, nights, guests):
    base = round(price_per_night * nights, 2)
    service = round(base * SERVICE_FEE_RATE, 2)
    tax = round(CITY_TAX_PER_NIGHT * guests * nights, 2)
    return {"nights": nights, "base": base, "service": service, "tax": tax, "total": round(base + service + tax, 2)}


def default_stay(on_date=None):
    """Next Friday → Sunday (2 nights), used when the visitor has not chosen dates."""
    d = on_date or today()
    friday = d + datetime.timedelta(days=(4 - d.weekday()) % 7 or 7)
    return friday, friday + datetime.timedelta(days=2)


def next_free(db, rooms, nights, start, horizon=90):
    for k in range(horizon):
        ci = start + datetime.timedelta(days=k)
        co = ci + datetime.timedelta(days=nights)
        if any(is_room_available(db, m["id"], ci, co) for m in rooms):
            return ci
    return None


def handpicked_stays(db, check_in=None, check_out=None, guests=2, limit=None):
    ci, co = (parse_date(check_in), parse_date(check_out)) if check_in and check_out else default_stay()
    nights = max(1, (co - ci).days)
    rows = db.query(
        "SELECT r.*, c.name_en AS city_en, c.name_fr AS city_fr, c.name_zh AS city_zh, c.name_ar AS city_ar,"
        " c.theme AS theme FROM riads r JOIN cities c ON c.id = r.city_id WHERE r.is_active = 1 ORDER BY r.id")
    result = []
    for r in rows:
        rooms = db.query("SELECT * FROM rooms WHERE riad_id = ? AND is_active = 1 ORDER BY price_per_night", (r["id"],))
        if not rooms:
            continue
        fitting = [m for m in rooms if m["capacity"] >= guests] or rooms
        free = [m for m in fitting if is_room_available(db, m["id"], ci, co)]
        r["rating"] = rating_summary(db, "riad", r["id"])
        r["bedrooms"] = len(rooms)
        r["max_guests"] = sum(m["capacity"] for m in rooms)
        r["amenities_list"] = amenity_flags(r["amenities"])
        r["guest_favorite"] = bool(r["rating"]["avg"] and r["rating"]["avg"] >= 4.5 and r["rating"]["count"] >= 2)
        r["free_rooms"] = len(free)
        r["from_price"] = (free or fitting)[0]["price_per_night"]
        r["quote"] = price_with_fees(r["from_price"], nights, guests)
        r["next_free"] = None if free else next_free(db, fitting, nights, ci)
        r["coords"] = CITY_COORDS.get(r["city_en"])
        result.append(r)
    result.sort(key=lambda x: (not x["guest_favorite"], -(x["rating"]["avg"] or 0), -x["stars"]))
    return (result[:limit] if limit else result), ci, co, nights


# ================================================================ version 2
# ---------------------------------------------- availability calendar
def room_calendar(db, room_id, year, month, on_date=None):
    """Every day of a month with availability and price, for the calendar widget."""
    on_date = on_date or today()
    room = db.query("SELECT * FROM rooms WHERE id = ?", (room_id,), one=True)
    if not room:
        raise ServiceError("err_room_not_found")
    first = datetime.date(year, month, 1)
    nxt = (first + datetime.timedelta(days=32)).replace(day=1)
    booked = db.query(
        "SELECT check_in, check_out FROM room_bookings WHERE room_id = ? AND status IN ('pending','confirmed')"
        " AND check_in < ? AND check_out > ?", (room_id, nxt.isoformat(), first.isoformat()))
    taken = set()
    for b in booked:
        d, end = parse_date(b["check_in"]), parse_date(b["check_out"])
        while d < end:  # the check-out day itself is free for a new arrival
            taken.add(d)
            d += datetime.timedelta(days=1)
    days = []
    d = first
    while d < nxt:
        weekend = d.weekday() in (4, 5)  # Friday & Saturday nights
        days.append({"date": d.isoformat(), "day": d.day, "past": d < on_date, "booked": d in taken,
                     "price": round(room["price_per_night"] * (1.1 if weekend else 1.0)), "weekend": weekend})
        d += datetime.timedelta(days=1)
    return {"room": room["name"], "year": year, "month": month, "first_weekday": first.weekday(), "days": days}


# ---------------------------------------------- recommendations
def also_liked(db, riad_id, limit=3):
    """'Tourists who booked this riad also liked…' — riads booked by the same tourists."""
    rows = db.query(
        "SELECT m2.riad_id AS id, COUNT(DISTINCT b2.user_id) AS score"
        " FROM room_bookings b1 JOIN rooms m1 ON m1.id = b1.room_id"
        " JOIN room_bookings b2 ON b2.user_id = b1.user_id JOIN rooms m2 ON m2.id = b2.room_id"
        " JOIN riads r2 ON r2.id = m2.riad_id"
        " WHERE m1.riad_id = ? AND m2.riad_id <> ? AND b1.status <> 'cancelled' AND b2.status <> 'cancelled'"
        " AND r2.is_active = 1 GROUP BY m2.riad_id ORDER BY score DESC, m2.riad_id LIMIT ?",
        (riad_id, riad_id, limit))
    ids = [r["id"] for r in rows]
    if len(ids) < limit:  # not enough history: fill with the best rated riads
        best = db.query("SELECT r.id, (SELECT AVG(rating) FROM reviews v WHERE v.target_type = 'riad' AND v.target_id = r.id"
                        " AND v.is_visible = 1) AS avg FROM riads r WHERE r.is_active = 1 AND r.id <> ? ORDER BY avg DESC",
                        (riad_id,))
        ids += [b["id"] for b in best if b["id"] not in ids][:limit - len(ids)]
    return ids


# ---------------------------------------------- guides as users
def guide_of_user(db, user_id):
    return db.query("SELECT * FROM guides WHERE user_id = ?", (user_id,), one=True)


# ---------------------------------------------- tourist ↔ guide messages
def booking_parties(db, booking_id):
    return db.query(
        "SELECT b.id, b.user_id AS tourist_id, g.user_id AS guide_user_id, b.status FROM guide_bookings b"
        " JOIN guides g ON g.id = b.guide_id WHERE b.id = ?", (booking_id,), one=True)


def can_chat(db, booking_id, user):
    p = booking_parties(db, booking_id)
    if not p or not user:
        return False
    return user["role"] == "admin" or user["id"] in (p["tourist_id"], p["guide_user_id"])


def list_messages(db, booking_id, user, after_id=0):
    if not can_chat(db, booking_id, user):
        raise ServiceError("err_booking_not_found")
    rows = db.query(
        "SELECT m.*, u.full_name, u.role FROM messages m JOIN users u ON u.id = m.sender_id"
        " WHERE m.guide_booking_id = ? AND m.id > ? ORDER BY m.id", (booking_id, after_id or 0))
    db.execute("UPDATE messages SET is_read = 1 WHERE guide_booking_id = ? AND sender_id <> ? AND is_read = 0",
               (booking_id, user["id"]))
    db.commit()
    return rows


def send_message(db, booking_id, user, body):
    body = (body or "").strip()
    if not can_chat(db, booking_id, user):
        raise ServiceError("err_booking_not_found")
    if not 1 <= len(body) <= 1000:
        raise ServiceError("err_message_length")
    p = booking_parties(db, booking_id)
    if p["status"] == "cancelled":
        raise ServiceError("err_chat_closed")
    mid = db.execute("INSERT INTO messages (guide_booking_id, sender_id, body, is_read, created_at) VALUES (?, ?, ?, 0, ?)",
                     (booking_id, user["id"], body, now_str()))
    db.commit()
    return mid


def unread_count(db, user):
    if not user:
        return 0
    return db.scalar(
        "SELECT COUNT(*) AS n FROM messages m JOIN guide_bookings b ON b.id = m.guide_booking_id"
        " JOIN guides g ON g.id = b.guide_id WHERE m.is_read = 0 AND m.sender_id <> ?"
        " AND (b.user_id = ? OR g.user_id = ?)", (user["id"], user["id"], user["id"])) or 0


# ---------------------------------------------- reviews: photos + replies
MAX_REVIEW_PHOTOS = 3


def add_review_photos(db, review_id, paths):
    for p in paths[:MAX_REVIEW_PHOTOS]:
        db.execute("INSERT INTO review_photos (review_id, path, created_at) VALUES (?, ?, ?)", (review_id, p, now_str()))
    db.commit()


def can_reply(db, review_id, user):
    v = db.query("SELECT * FROM reviews WHERE id = ?", (review_id,), one=True)
    if not v or not user:
        return False
    if user["role"] == "admin":
        return True
    if user["role"] == "guide" and v["target_type"] == "guide":
        g = guide_of_user(db, user["id"])
        return bool(g and g["id"] == v["target_id"])
    return False


def reply_review(db, review_id, user, text):
    text = (text or "").strip()
    if not can_reply(db, review_id, user):
        raise ServiceError("forbidden")
    if not 2 <= len(text) <= 600:
        raise ServiceError("err_comment_length")
    db.execute("UPDATE reviews SET reply = ?, reply_by = ?, replied_at = ? WHERE id = ?", (text, user["id"], now_str(), review_id))
    db.commit()


def review_photos_for(db, review_ids):
    if not review_ids:
        return {}
    marks = ",".join("?" for _ in review_ids)
    out = {}
    for p in db.query(f"SELECT * FROM review_photos WHERE review_id IN ({marks}) ORDER BY id", list(review_ids)):
        out.setdefault(p["review_id"], []).append(p["path"])
    return out


# ---------------------------------------------- admin live notifications
def notifications_since(db, since):
    """New bookings, payments and reviews created after `since` (YYYY-MM-DD HH:MM:SS)."""
    events = []
    for r in db.query("SELECT b.id, b.booking_no, b.total_price, b.created_at, u.full_name, r.name AS item FROM room_bookings b"
                      " JOIN users u ON u.id = b.user_id JOIN rooms m ON m.id = b.room_id JOIN riads r ON r.id = m.riad_id"
                      " WHERE b.created_at > ? ORDER BY b.created_at", (since,)):
        events.append({"key": f"rb{r['id']}", "type": "room", "at": r["created_at"], "who": r["full_name"],
                       "item": r["item"], "amount": r["total_price"], "ref": r["booking_no"], "id": r["id"]})
    for r in db.query("SELECT b.id, b.booking_no, b.total_price, b.created_at, u.full_name, g.name AS item FROM guide_bookings b"
                      " JOIN users u ON u.id = b.user_id JOIN guides g ON g.id = b.guide_id"
                      " WHERE b.created_at > ? ORDER BY b.created_at", (since,)):
        events.append({"key": f"gb{r['id']}", "type": "guide", "at": r["created_at"], "who": r["full_name"],
                       "item": r["item"], "amount": r["total_price"], "ref": r["booking_no"], "id": r["id"]})
    for r in db.query("SELECT p.id, p.method, p.amount, p.paid_at, u.full_name FROM payments p JOIN users u ON u.id = p.user_id"
                      " WHERE p.paid_at > ? AND p.status = 'paid' ORDER BY p.paid_at", (since,)):
        events.append({"key": f"pay{r['id']}", "type": "payment", "at": r["paid_at"], "who": r["full_name"],
                       "item": r["method"], "amount": r["amount"], "ref": "", "id": r["id"]})
    for r in db.query("SELECT v.id, v.rating, v.created_at, u.full_name FROM reviews v JOIN users u ON u.id = v.user_id"
                      " WHERE v.created_at > ? ORDER BY v.created_at", (since,)):
        events.append({"key": f"rev{r['id']}", "type": "review", "at": r["created_at"], "who": r["full_name"],
                       "item": "★" * r["rating"], "amount": None, "ref": "", "id": r["id"]})
    events.sort(key=lambda e: e["at"])
    return events

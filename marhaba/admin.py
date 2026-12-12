"""Background (administrator) module: dashboard, CRUD, booking workflow, moderation."""
import os
import uuid

from flask import (Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template, request,
                   url_for)

from . import services as svc
from .auth import admin_required, error_message
from .db import get_db
from .i18n import translate

bp = Blueprint("admin", __name__, url_prefix="/admin")

THEMES = ("blue", "terracotta", "green", "teal", "sand")


def save_upload(file_storage):
    """Store an uploaded image under static/uploads and return its static path."""
    if not file_storage or not file_storage.filename:
        return None
    ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
    if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        raise svc.ServiceError("err_image")
    name = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
    return f"uploads/{name}"


def ok(key="saved"):
    flash(translate(key), "success")


# ---------------------------------------------------------------- dashboard
@bp.route("/")
@admin_required
def dashboard():
    db = get_db()
    stats = svc.dashboard_stats(db)
    recent = db.query(
        "SELECT * FROM (SELECT 'room' AS btype, b.id, b.booking_no, u.full_name, r.name AS item, b.total_price,"
        " b.status, b.created_at FROM room_bookings b JOIN users u ON u.id = b.user_id"
        " JOIN rooms m ON m.id = b.room_id JOIN riads r ON r.id = m.riad_id"
        " UNION ALL SELECT 'guide' AS btype, b.id, b.booking_no, u.full_name, gd.name AS item, b.total_price,"
        " b.status, b.created_at FROM guide_bookings b JOIN users u ON u.id = b.user_id"
        " JOIN guides gd ON gd.id = b.guide_id) t ORDER BY created_at DESC LIMIT 8")
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


@bp.route("/api/stats")
@admin_required
def api_stats():
    return jsonify(svc.dashboard_stats(get_db()))


# ------------------------------------------------------------------- cities
@bp.route("/cities", methods=["GET", "POST"])
@admin_required
def cities():
    db = get_db()
    edit_id = svc.to_int(request.args.get("edit"))
    if request.method == "POST":
        f = request.form
        names = [(f.get(k) or "").strip() for k in ("name_en", "name_fr", "name_zh", "name_ar", "region")]
        theme = f.get("theme") if f.get("theme") in THEMES else "blue"
        if not all(names):
            flash(translate("err_city_name"), "error")
        else:
            cid = svc.to_int(f.get("id"))
            if cid:
                db.execute("UPDATE cities SET name_en=?, name_fr=?, name_zh=?, name_ar=?, region=?, theme=?,"
                           " description=? WHERE id=?", (*names, theme, f.get("description", "").strip(), cid))
            else:
                db.execute("INSERT INTO cities (name_en, name_fr, name_zh, name_ar, region, theme, description)"
                           " VALUES (?, ?, ?, ?, ?, ?, ?)", (*names, theme, f.get("description", "").strip()))
            db.commit()
            ok()
            return redirect(url_for("admin.cities"))
    rows = db.query(
        "SELECT c.*, (SELECT COUNT(*) FROM riads r WHERE r.city_id = c.id) AS riad_count,"
        " (SELECT COUNT(*) FROM guides gd WHERE gd.city_id = c.id) AS guide_count FROM cities c ORDER BY c.id")
    editing = next((c for c in rows if c["id"] == edit_id), None)
    return render_template("admin/cities.html", cities=rows, editing=editing, themes=THEMES)


@bp.route("/cities/<int:city_id>/delete", methods=["POST"])
@admin_required
def city_delete(city_id):
    db = get_db()
    used = db.scalar("SELECT COUNT(*) AS n FROM riads WHERE city_id = ?", (city_id,)) + \
        db.scalar("SELECT COUNT(*) AS n FROM guides WHERE city_id = ?", (city_id,))
    if used:
        flash(translate("err_city_in_use"), "error")
    else:
        db.execute("DELETE FROM cities WHERE id = ?", (city_id,))
        db.commit()
        ok("deleted")
    return redirect(url_for("admin.cities"))


# -------------------------------------------------------------------- riads
@bp.route("/riads")
@admin_required
def riads():
    db = get_db()
    q = (request.args.get("q") or "").strip()
    sql = ("SELECT r.*, c.name_en, c.name_fr, c.name_zh, c.name_ar, c.theme,"
           " (SELECT COUNT(*) FROM rooms m WHERE m.riad_id = r.id) AS room_count,"
           " (SELECT MIN(price_per_night) FROM rooms m WHERE m.riad_id = r.id) AS min_price"
           " FROM riads r JOIN cities c ON c.id = r.city_id")
    params = []
    if q:
        sql += " WHERE r.name LIKE ? OR r.address LIKE ?"
        params = [f"%{q}%", f"%{q}%"]
    rows = db.query(sql + " ORDER BY r.id", params)
    return render_template("admin/riads.html", riads=rows, q=q)


@bp.route("/riads/new", methods=["GET", "POST"])
@bp.route("/riads/<int:riad_id>/edit", methods=["GET", "POST"])
@admin_required
def riad_form(riad_id=None):
    db = get_db()
    riad = db.query("SELECT * FROM riads WHERE id = ?", (riad_id,), one=True) if riad_id else None
    if riad_id and not riad:
        abort(404)
    if request.method == "POST":
        try:
            image = save_upload(request.files.get("image"))
            new_id = svc.save_riad(db, request.form, riad_id, image)
            ok()
            return redirect(url_for("admin.rooms", riad_id=new_id) if not riad_id else url_for("admin.riads"))
        except svc.ServiceError as e:
            flash(error_message(e), "error")
            riad = {**(riad or {}), **request.form.to_dict()}
    cities = db.query("SELECT * FROM cities ORDER BY id")
    photos = db.query("SELECT * FROM riad_photos WHERE riad_id = ? ORDER BY sort_order, id", (riad_id,)) if riad_id else []
    return render_template("admin/riad_form.html", riad=riad or {}, cities=cities, riad_id=riad_id, photos=photos)


@bp.route("/riads/<int:riad_id>/toggle", methods=["POST"])
@admin_required
def riad_toggle(riad_id):
    db = get_db()
    db.execute("UPDATE riads SET is_active = 1 - is_active WHERE id = ?", (riad_id,))
    db.commit()
    ok("updated")
    return redirect(url_for("admin.riads"))


@bp.route("/riads/<int:riad_id>/rooms", methods=["GET", "POST"])
@admin_required
def rooms(riad_id):
    db = get_db()
    riad = db.query("SELECT * FROM riads WHERE id = ?", (riad_id,), one=True)
    if not riad:
        abort(404)
    edit_id = svc.to_int(request.args.get("edit"))
    if request.method == "POST":
        try:
            svc.save_room(db, riad_id, request.form, svc.to_int(request.form.get("id")))
            ok()
            return redirect(url_for("admin.rooms", riad_id=riad_id))
        except svc.ServiceError as e:
            flash(error_message(e), "error")
    room_list = db.query(
        "SELECT m.*, (SELECT COUNT(*) FROM room_bookings b WHERE b.room_id = m.id AND b.status <> 'cancelled')"
        " AS bookings FROM rooms m WHERE m.riad_id = ? ORDER BY m.price_per_night", (riad_id,))
    editing = next((m for m in room_list if m["id"] == edit_id), None)
    return render_template("admin/rooms.html", riad=riad, rooms=room_list, editing=editing,
                           room_types=svc.ROOM_TYPES)


@bp.route("/rooms/<int:room_id>/toggle", methods=["POST"])
@admin_required
def room_toggle(room_id):
    db = get_db()
    room = db.query("SELECT riad_id FROM rooms WHERE id = ?", (room_id,), one=True)
    if not room:
        abort(404)
    db.execute("UPDATE rooms SET is_active = 1 - is_active WHERE id = ?", (room_id,))
    db.commit()
    ok("updated")
    return redirect(url_for("admin.rooms", riad_id=room["riad_id"]))


# ------------------------------------------------------------------- guides
@bp.route("/guides")
@admin_required
def guides():
    rows = get_db().query(
        "SELECT gd.*, c.name_en, c.name_fr, c.name_zh, c.name_ar,"
        " (SELECT COUNT(*) FROM guide_bookings b WHERE b.guide_id = gd.id AND b.status <> 'cancelled') AS bookings"
        " FROM guides gd JOIN cities c ON c.id = gd.city_id ORDER BY gd.id")
    return render_template("admin/guides.html", guides=rows)


@bp.route("/guides/new", methods=["GET", "POST"])
@bp.route("/guides/<int:guide_id>/edit", methods=["GET", "POST"])
@admin_required
def guide_form(guide_id=None):
    db = get_db()
    guide = db.query("SELECT * FROM guides WHERE id = ?", (guide_id,), one=True) if guide_id else None
    if guide_id and not guide:
        abort(404)
    if request.method == "POST":
        try:
            photo = save_upload(request.files.get("photo"))
            svc.save_guide(db, request.form, guide_id, photo)
            ok()
            return redirect(url_for("admin.guides"))
        except svc.ServiceError as e:
            flash(error_message(e), "error")
            guide = {**(guide or {}), **request.form.to_dict()}
    return render_template("admin/guide_form.html", guide=guide or {}, guide_id=guide_id,
                           cities=db.query("SELECT * FROM cities ORDER BY id"))


@bp.route("/guides/<int:guide_id>/toggle", methods=["POST"])
@admin_required
def guide_toggle(guide_id):
    db = get_db()
    db.execute("UPDATE guides SET is_active = 1 - is_active WHERE id = ?", (guide_id,))
    db.commit()
    ok("updated")
    return redirect(url_for("admin.guides"))


# ----------------------------------------------------------------- bookings
@bp.route("/bookings")
@admin_required
def bookings():
    db = get_db()
    btype = request.args.get("type") or ""
    status = request.args.get("status") or ""
    q = (request.args.get("q") or "").strip()
    parts, params = [], []
    if btype in ("", "room"):
        parts.append(
            "SELECT 'room' AS btype, b.id, b.booking_no, u.full_name, u.email, r.name AS item, m.name AS sub,"
            " b.check_in AS start_date, b.check_out AS end_date, b.guests AS people, b.total_price, b.status,"
            " b.created_at FROM room_bookings b JOIN users u ON u.id = b.user_id JOIN rooms m ON m.id = b.room_id"
            " JOIN riads r ON r.id = m.riad_id")
    if btype in ("", "guide"):
        parts.append(
            "SELECT 'guide' AS btype, b.id, b.booking_no, u.full_name, u.email, gd.name AS item, gd.license_no AS sub,"
            " b.tour_date AS start_date, b.tour_date AS end_date, b.people, b.total_price, b.status, b.created_at"
            " FROM guide_bookings b JOIN users u ON u.id = b.user_id JOIN guides gd ON gd.id = b.guide_id")
    sql = "SELECT * FROM (" + " UNION ALL ".join(parts) + ") t WHERE 1 = 1"
    if status in svc.BOOKING_STATUSES:
        sql += " AND status = ?"
        params.append(status)
    if q:
        sql += " AND (booking_no LIKE ? OR full_name LIKE ? OR item LIKE ?)"
        params += [f"%{q}%"] * 3
    rows = db.query(sql + " ORDER BY created_at DESC, id DESC", params)
    return render_template("admin/bookings.html", bookings=rows, btype=btype, status=status, q=q,
                           statuses=svc.BOOKING_STATUSES)


@bp.route("/bookings/<btype>/<int:booking_id>/status", methods=["POST"])
@admin_required
def booking_status(btype, booking_id):
    try:
        svc.set_booking_status(get_db(), btype, booking_id, request.form.get("status"))
        ok("updated")
    except svc.ServiceError as e:
        flash(error_message(e), "error")
    return redirect(request.referrer or url_for("admin.bookings"))


# -------------------------------------------------------------------- users
@bp.route("/users")
@admin_required
def users():
    db = get_db()
    q = (request.args.get("q") or "").strip()
    sql = ("SELECT u.*, (SELECT COUNT(*) FROM room_bookings b WHERE b.user_id = u.id)"
           " + (SELECT COUNT(*) FROM guide_bookings b WHERE b.user_id = u.id) AS booking_count FROM users u")
    params = []
    if q:
        sql += " WHERE u.username LIKE ? OR u.email LIKE ? OR u.full_name LIKE ?"
        params = [f"%{q}%"] * 3
    return render_template("admin/users.html", users=db.query(sql + " ORDER BY u.id", params), q=q)


@bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def user_toggle(user_id):
    if user_id == g.user["id"]:
        flash(translate("err_self_disable"), "error")
    else:
        db = get_db()
        db.execute("UPDATE users SET is_active = 1 - is_active WHERE id = ?", (user_id,))
        db.commit()
        ok("updated")
    return redirect(url_for("admin.users"))


# ------------------------------------------------------------------ reviews
@bp.route("/reviews")
@admin_required
def reviews():
    rows = get_db().query(
        "SELECT v.*, u.full_name, (SELECT COUNT(*) FROM review_photos p WHERE p.review_id = v.id) AS photo_count,"
        " CASE WHEN v.target_type = 'riad' THEN"
        " (SELECT name FROM riads WHERE id = v.target_id) ELSE (SELECT name FROM guides WHERE id = v.target_id)"
        " END AS target_name FROM reviews v JOIN users u ON u.id = v.user_id ORDER BY v.created_at DESC")
    return render_template("admin/reviews.html", reviews=rows)


@bp.route("/reviews/<int:review_id>/toggle", methods=["POST"])
@admin_required
def review_toggle(review_id):
    db = get_db()
    db.execute("UPDATE reviews SET is_visible = 1 - is_visible WHERE id = ?", (review_id,))
    db.commit()
    ok("updated")
    return redirect(url_for("admin.reviews"))


@bp.route("/reviews/<int:review_id>/delete", methods=["POST"])
@admin_required
def review_delete(review_id):
    db = get_db()
    db.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    db.commit()
    ok("deleted")
    return redirect(url_for("admin.reviews"))


# ------------------------------------------------------------ riad photos
@bp.route("/riads/<int:riad_id>/photos", methods=["POST"])
@admin_required
def riad_photos_upload(riad_id):
    db = get_db()
    try:
        n = db.scalar("SELECT COALESCE(MAX(sort_order), 0) AS n FROM riad_photos WHERE riad_id = ?", (riad_id,)) or 0
        for f in request.files.getlist("photos"):
            path = save_upload(f)
            if path:
                n += 1
                db.execute("INSERT INTO riad_photos (riad_id, path, caption, sort_order, created_at) VALUES (?, ?, ?, ?, ?)",
                           (riad_id, path, request.form.get("caption", ""), n, svc.now_str()))
        db.commit()
        ok()
    except svc.ServiceError as e:
        flash(error_message(e), "error")
    return redirect(url_for("admin.riad_form", riad_id=riad_id) + "#photos")


@bp.route("/photos/<int:photo_id>/delete", methods=["POST"])
@admin_required
def riad_photo_delete(photo_id):
    db = get_db()
    row = db.query("SELECT riad_id FROM riad_photos WHERE id = ?", (photo_id,), one=True)
    if not row:
        abort(404)
    db.execute("DELETE FROM riad_photos WHERE id = ?", (photo_id,))
    db.commit()
    ok("deleted")
    return redirect(url_for("admin.riad_form", riad_id=row["riad_id"]) + "#photos")


@bp.route("/photos/<int:photo_id>/cover", methods=["POST"])
@admin_required
def riad_photo_cover(photo_id):
    db = get_db()
    row = db.query("SELECT riad_id FROM riad_photos WHERE id = ?", (photo_id,), one=True)
    if not row:
        abort(404)
    low = db.scalar("SELECT MIN(sort_order) AS n FROM riad_photos WHERE riad_id = ?", (row["riad_id"],)) or 0
    db.execute("UPDATE riad_photos SET sort_order = ? WHERE id = ?", (low - 1, photo_id))
    db.commit()
    ok("updated")
    return redirect(url_for("admin.riad_form", riad_id=row["riad_id"]) + "#photos")


# ---------------------------------------------------- live notifications
@bp.route("/api/notifications")
@admin_required
def api_notifications():
    since = request.args.get("since") or svc.now_str()
    return jsonify(now=svc.now_str(), events=svc.notifications_since(get_db(), since))


# ------------------------------------------------------- review replies
@bp.route("/reviews/<int:review_id>/reply", methods=["POST"])
@admin_required
def review_reply(review_id):
    try:
        svc.reply_review(get_db(), review_id, g.user, request.form.get("reply"))
        ok()
    except svc.ServiceError as e:
        flash(error_message(e), "error")
    return redirect(url_for("admin.reviews"))

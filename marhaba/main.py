"""Tourist-facing (foreground) pages: browsing, booking, payment, reviews."""
from flask import Blueprint, Response, abort, flash, g, jsonify, redirect, render_template, request, url_for

from . import services as svc
from .auth import error_message, login_required
from .db import get_db
from .i18n import translate
from .media import hero_images, riad_photo_rows, riad_photos
from .pdfdoc import booking_pdf as make_pdf, qr_svg
from .admin import save_upload

bp = Blueprint("main", __name__)


def all_cities(db):
    return db.query(
        "SELECT c.*, (SELECT COUNT(*) FROM riads r WHERE r.city_id = c.id AND r.is_active = 1) AS riad_count,"
        " (SELECT COUNT(*) FROM guides gd WHERE gd.city_id = c.id AND gd.is_active = 1) AS guide_count"
        " FROM cities c ORDER BY c.id"
    )


def guides_with_rating(db, city_id=None, language=None, limit=None):
    sql = ("SELECT gd.*, c.name_en AS city_en, c.name_fr AS city_fr, c.name_zh AS city_zh, c.name_ar AS city_ar,"
           " c.theme AS theme FROM guides gd JOIN cities c ON c.id = gd.city_id WHERE gd.is_active = 1")
    params = []
    if city_id:
        sql += " AND gd.city_id = ?"
        params.append(city_id)
    if language:
        sql += " AND gd.languages LIKE ?"
        params.append(f"%{language}%")
    sql += " ORDER BY gd.id"
    guides = db.query(sql, params)
    for gd in guides:
        gd["rating"] = svc.rating_summary(db, "guide", gd["id"])
    guides.sort(key=lambda x: -(x["rating"]["avg"] or 0))
    return guides[:limit] if limit else guides


def city_label_for(row):
    from .i18n import get_lang
    lang = get_lang()
    return row.get(f"name_{lang}") or row.get("name_en")


GUIDE_LANGUAGES = ["Arabic", "Darija", "Tamazight", "French", "English", "Spanish", "Chinese"]


@bp.route("/")
def index():
    db = get_db()
    a = request.args
    guests = svc.to_int(a.get("guests"), 2) or 2
    try:
        stays, ci, co, nights = svc.handpicked_stays(db, a.get("check_in"), a.get("check_out"), guests)
    except svc.ServiceError:
        stays, ci, co, nights = svc.handpicked_stays(db, guests=guests)
    for r in stays:
        r["photos"] = riad_photos(r)
    guides = guides_with_rating(db, limit=4)
    cities = all_cities(db)
    for c in cities:
        c["coords"] = svc.CITY_COORDS.get(c["name_en"])
        prices = [r["from_price"] for r in stays if r["city_id"] == c["id"]]
        c["from_price"] = min(prices) if prices else None
    stats = {
        "riads": len(stays), "guides": db.scalar("SELECT COUNT(*) AS n FROM guides WHERE is_active = 1"),
        "cities": len(cities), "reviews": db.scalar("SELECT COUNT(*) AS n FROM reviews WHERE is_visible = 1"),
    }
    map_points = {
        "cities": [{"id": c["id"], "name": city_label_for(c), "lon": c["coords"][0], "lat": c["coords"][1],
                    "price": c["from_price"], "riads": c["riad_count"]} for c in cities if c["coords"]],
        "riads": [{"id": r["id"], "city": r["city_id"], "name": r["name"], "lat": r["lat"], "lon": r["lng"],
                   "price": r["from_price"], "photo": r["photos"][0], "stars": r["stars"],
                   "url": url_for("main.riad_detail", riad_id=r["id"])} for r in stays if r.get("lat")],
    }
    return render_template("index.html", cities=cities, stays=stays[:6], all_stays=stays, guides=guides, map_points=map_points,
                           hero=hero_images(), ci=ci, co=co, nights=nights, guests=guests, stats=stats,
                           fee_rate=svc.SERVICE_FEE_RATE, city_tax=svc.CITY_TAX_PER_NIGHT)


@bp.route("/api/riads")
def api_riads():
    """Riad cards as JSON (used by the wishlist page)."""
    db = get_db()
    stays, ci, co, nights = svc.handpicked_stays(db)
    lang = request.args.get("lang")
    out = []
    for r in stays:
        out.append({
            "id": r["id"], "name": r["name"], "city": r.get(f"city_{lang}") or r["city_en"], "stars": r["stars"],
            "rating": r["rating"], "price": r["from_price"], "bedrooms": r["bedrooms"], "guests": r["max_guests"],
            "photos": riad_photos(r), "url": url_for("main.riad_detail", riad_id=r["id"]),
            "favorite": r["guest_favorite"], "amenities": r["amenities_list"],
        })
    return jsonify(out)


@bp.route("/wishlist")
def wishlist():
    return render_template("wishlist.html")


@bp.route("/riads")
def riads():
    db = get_db()
    a = request.args
    filters = {
        "city_id": svc.to_int(a.get("city")),
        "keyword": (a.get("q") or "").strip(),
        "guests": svc.to_int(a.get("guests")),
        "max_price": svc.to_int(a.get("max_price")),
        "check_in": a.get("check_in") or None,
        "check_out": a.get("check_out") or None,
        "sort": a.get("sort") or "recommended",
    }
    if filters["check_in"] and filters["check_out"]:
        try:
            if svc.nights_between(filters["check_in"], filters["check_out"]) <= 0:
                raise svc.ServiceError("err_checkout_before_checkin")
        except svc.ServiceError as e:
            flash(error_message(e), "error")
            filters["check_in"] = filters["check_out"] = None
    else:
        filters["check_in"] = filters["check_out"] = None
    results = svc.search_riads(db, **filters)
    return render_template("riads.html", riads=results, cities=all_cities(db), f=filters, args=a)


@bp.route("/riads/<int:riad_id>")
def riad_detail(riad_id):
    db = get_db()
    riad = db.query(
        "SELECT r.*, c.name_en, c.name_fr, c.name_zh, c.name_ar, c.theme, c.id AS city_id FROM riads r"
        " JOIN cities c ON c.id = r.city_id WHERE r.id = ? AND r.is_active = 1", (riad_id,), one=True)
    if not riad:
        abort(404)
    rooms = db.query("SELECT * FROM rooms WHERE riad_id = ? AND is_active = 1 ORDER BY price_per_night", (riad_id,))
    reviews = svc.list_reviews(db, "riad", riad_id)
    rating = svc.rating_summary(db, "riad", riad_id)
    can_review = bool(g.user and svc.can_review(db, g.user["id"], "riad", riad_id)
                      and not svc.has_reviewed(db, g.user["id"], "riad", riad_id))
    nearby_guides = guides_with_rating(db, city_id=riad["city_id"], limit=3)
    photos = riad_photo_rows(riad_id)
    if riad.get("image"):
        photos = [{"path": riad["image"], "caption": riad["name"]}] + photos
    # "Tourists who booked this riad also liked…"
    stays, ci, co, nights = svc.handpicked_stays(db)
    by_id = {r["id"]: r for r in stays}
    also = [by_id[i] for i in svc.also_liked(db, riad_id) if i in by_id]
    for r in also:
        r["photos"] = riad_photos(r)
    return render_template("riad_detail.html", riad=riad, rooms=rooms, reviews=reviews, rating=rating,
                           can_review=can_review, guides=nearby_guides, args=request.args, photos=photos,
                           also=also, review_photos=svc.review_photos_for(db, [v["id"] for v in reviews]),
                           ci=ci, co=co, fee_rate=svc.SERVICE_FEE_RATE, guests=2,
                           coords=(riad["lat"], riad["lng"]) if riad.get("lat") else None)


@bp.route("/api/calendar")
def api_calendar():
    """Month view of one room: booked days, past days and price per night."""
    a = request.args
    try:
        year, month = [int(x) for x in (a.get("month") or svc.today().strftime("%Y-%m")).split("-")]
        return jsonify(svc.room_calendar(get_db(), svc.to_int(a.get("room_id")), year, month))
    except (ValueError, svc.ServiceError):
        return jsonify(error=True), 400


@bp.route("/api/quote")
def api_quote():
    """AJAX price & availability check used on the riad page."""
    db = get_db()
    a = request.args
    try:
        room, nights, total = svc.quote_room(db, svc.to_int(a.get("room_id")), a.get("check_in"),
                                             a.get("check_out"), a.get("guests"))
        return jsonify(ok=True, nights=nights, total=total, price=room["price_per_night"],
                       total_cny=round(total * current_rate(), 0))
    except svc.ServiceError as e:
        return jsonify(ok=False, error=error_message(e))


def current_rate():
    from flask import current_app
    return current_app.config["RATE_MAD_TO_CNY"]


@bp.route("/cities")
def cities():
    return render_template("cities.html", cities=all_cities(get_db()))


@bp.route("/cities/<int:city_id>")
def city_detail(city_id):
    db = get_db()
    city = db.query("SELECT * FROM cities WHERE id = ?", (city_id,), one=True)
    if not city:
        abort(404)
    return render_template("city_detail.html", city=city, riads=svc.search_riads(db, city_id=city_id),
                           guides=guides_with_rating(db, city_id=city_id))


@bp.route("/guides")
def guides():
    db = get_db()
    city_id = svc.to_int(request.args.get("city"))
    language = request.args.get("language") or None
    if language not in GUIDE_LANGUAGES:
        language = None
    return render_template("guides.html", guides=guides_with_rating(db, city_id, language),
                           cities=all_cities(db), guide_languages=GUIDE_LANGUAGES,
                           sel_city=city_id, sel_lang=language)


@bp.route("/guides/<int:guide_id>")
def guide_detail(guide_id):
    db = get_db()
    guide = db.query(
        "SELECT gd.*, c.name_en, c.name_fr, c.name_zh, c.name_ar, c.theme FROM guides gd"
        " JOIN cities c ON c.id = gd.city_id WHERE gd.id = ? AND gd.is_active = 1", (guide_id,), one=True)
    if not guide:
        abort(404)
    can_review = bool(g.user and svc.can_review(db, g.user["id"], "guide", guide_id)
                      and not svc.has_reviewed(db, g.user["id"], "guide", guide_id))
    reviews = svc.list_reviews(db, "guide", guide_id)
    return render_template("guide_detail.html", guide=guide, reviews=reviews,
                           review_photos=svc.review_photos_for(db, [v["id"] for v in reviews]),
                           rating=svc.rating_summary(db, "guide", guide_id), can_review=can_review,
                           busy=svc.guide_busy_dates(db, guide_id), today=svc.today())


# ------------------------------------------------------------------ booking
@bp.route("/book/room", methods=["POST"])
@login_required
def book_room():
    db = get_db()
    f = request.form
    room_id = svc.to_int(f.get("room_id"))
    try:
        booking_id = svc.create_room_booking(db, g.user["id"], room_id, f.get("check_in"),
                                             f.get("check_out"), f.get("guests"))
        flash(translate("booking_created"), "success")
        return redirect(url_for("main.booking_detail", btype="room", booking_id=booking_id))
    except svc.ServiceError as e:
        flash(error_message(e), "error")
        room = db.query("SELECT riad_id FROM rooms WHERE id = ?", (room_id,), one=True)
        if room:
            return redirect(url_for("main.riad_detail", riad_id=room["riad_id"], check_in=f.get("check_in"),
                                    check_out=f.get("check_out"), guests=f.get("guests"), room=room_id) + "#book")
        return redirect(url_for("main.riads"))


@bp.route("/book/guide", methods=["POST"])
@login_required
def book_guide():
    db = get_db()
    f = request.form
    guide_id = svc.to_int(f.get("guide_id"))
    try:
        booking_id = svc.create_guide_booking(db, g.user["id"], guide_id, f.get("tour_date"),
                                              f.get("people"), f.get("note"))
        flash(translate("booking_created"), "success")
        return redirect(url_for("main.booking_detail", btype="guide", booking_id=booking_id))
    except svc.ServiceError as e:
        flash(error_message(e), "error")
        return redirect(url_for("main.guide_detail", guide_id=guide_id or 0) + "#book")


def load_booking_view(db, btype, booking_id):
    if btype == "room":
        b = db.query(
            "SELECT b.*, m.name AS room_name, m.room_type, r.id AS riad_id, r.name AS riad_name, r.address,"
            " c.name_en, c.name_fr, c.name_zh, c.name_ar FROM room_bookings b"
            " JOIN rooms m ON m.id = b.room_id JOIN riads r ON r.id = m.riad_id JOIN cities c ON c.id = r.city_id"
            " WHERE b.id = ?", (booking_id,), one=True)
        if b:
            b["nights"] = svc.nights_between(b["check_in"], b["check_out"])
    elif btype == "guide":
        b = db.query(
            "SELECT b.*, gd.name AS guide_name, gd.id AS guide_id, gd.languages,"
            " c.name_en, c.name_fr, c.name_zh, c.name_ar FROM guide_bookings b"
            " JOIN guides gd ON gd.id = b.guide_id JOIN cities c ON c.id = gd.city_id WHERE b.id = ?",
            (booking_id,), one=True)
    else:
        b = None
    return b


@bp.route("/booking/<btype>/<int:booking_id>", methods=["GET", "POST"])
@login_required
def booking_detail(btype, booking_id):
    db = get_db()
    b = load_booking_view(db, btype, booking_id)
    is_guide = btype == "guide" and b and svc.can_chat(db, booking_id, g.user)
    if not b or (b["user_id"] != g.user["id"] and g.user["role"] != "admin" and not is_guide):
        abort(404)
    if request.method == "POST":
        try:
            svc.pay_booking(db, g.user["id"], btype, booking_id, request.form.get("method"))
            flash(translate("payment_success"), "success")
        except svc.ServiceError as e:
            flash(error_message(e), "error")
        return redirect(url_for("main.booking_detail", btype=btype, booking_id=booking_id))
    payment = db.query(
        "SELECT * FROM payments WHERE booking_type = ? AND booking_id = ? ORDER BY id DESC",
        (btype, booking_id), one=True)
    verify = url_for("main.verify", booking_no=b["booking_no"], _external=True)
    return render_template("booking_detail.html", b=b, btype=btype, payment=payment,
                           methods=svc.PAYMENT_METHODS, qr=qr_svg(verify, 150) if b["status"] != "pending" else None,
                           can_chat=btype == "guide" and svc.can_chat(db, booking_id, g.user))


@bp.route("/booking/<btype>/<int:booking_id>/pdf")
@login_required
def booking_pdf(btype, booking_id):
    """Downloadable confirmation (PDF) with a QR code."""
    db = get_db()
    b = load_booking_view(db, btype, booking_id)
    if not b or (b["user_id"] != g.user["id"] and g.user["role"] != "admin"):
        abort(404)
    if b["status"] == "pending":
        abort(404)
    payment = db.query("SELECT * FROM payments WHERE booking_type = ? AND booking_id = ? ORDER BY id DESC",
                       (btype, booking_id), one=True)
    guest = db.query("SELECT full_name, email FROM users WHERE id = ?", (b["user_id"],), one=True)
    if btype == "room":
        lines = [("Guest", guest["full_name"]), ("Riad", b["riad_name"]), ("Address", b["address"]),
                 ("City", b["name_en"]), ("Room", f'{b["room_name"]} ({b["room_type"]})'),
                 ("Check-in", b["check_in"]), ("Check-out", b["check_out"]),
                 ("Nights / guests", f'{b["nights"]} / {b["guests"]}'), ("Total", f'{b["total_price"]:,.2f} MAD')]
    else:
        lines = [("Guest", guest["full_name"]), ("Guide", b["guide_name"]), ("City", b["name_en"]),
                 ("Tour date", b["tour_date"]), ("People", b["people"]), ("Languages", b["languages"]),
                 ("Total", f'{b["total_price"]:,.2f} MAD')]
    paid = (f'Paid with {payment["method"].title()} - transaction {payment["transaction_no"]} - {payment["paid_at"]}'
            + (" (refunded)" if payment["status"] == "refunded" else "")) if payment else None
    pdf = make_pdf(b, lines, url_for("main.verify", booking_no=b["booking_no"], _external=True),
                   b["status"].title(), paid)
    return Response(pdf, mimetype="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="Marhaba-{b["booking_no"]}.pdf"'})


@bp.route("/verify/<booking_no>")
def verify(booking_no):
    """Public page opened by scanning the QR code: shows whether a booking number is valid."""
    db = get_db()
    row = db.query("SELECT 'room' AS btype, b.booking_no, b.status, b.check_in AS start, r.name AS item FROM room_bookings b"
                   " JOIN rooms m ON m.id = b.room_id JOIN riads r ON r.id = m.riad_id WHERE b.booking_no = ?",
                   (booking_no,), one=True) or db.query(
                   "SELECT 'guide' AS btype, b.booking_no, b.status, b.tour_date AS start, g.name AS item"
                   " FROM guide_bookings b JOIN guides g ON g.id = b.guide_id WHERE b.booking_no = ?", (booking_no,), one=True)
    return render_template("verify.html", row=row, booking_no=booking_no), (200 if row else 404)


# ----------------------------------------------------------- chat (API)
@bp.route("/api/messages/<int:booking_id>", methods=["GET", "POST"])
@login_required
def api_messages(booking_id):
    db = get_db()
    try:
        if request.method == "POST":
            svc.send_message(db, booking_id, g.user, request.form.get("body"))
        rows = svc.list_messages(db, booking_id, g.user, svc.to_int(request.args.get("after"), 0))
    except svc.ServiceError as e:
        return jsonify(ok=False, error=error_message(e)), 400
    return jsonify(ok=True, me=g.user["id"], messages=[
        {"id": m["id"], "mine": m["sender_id"] == g.user["id"], "name": m["full_name"], "role": m["role"],
         "body": m["body"], "at": m["created_at"][:16]} for m in rows])


@bp.route("/bookings")
@login_required
def my_bookings():
    db = get_db()
    uid = g.user["id"]
    rooms = db.query(
        "SELECT b.*, m.name AS room_name, r.id AS riad_id, r.name AS riad_name, r.image,"
        " c.name_en, c.name_fr, c.name_zh, c.name_ar, c.theme FROM room_bookings b"
        " JOIN rooms m ON m.id = b.room_id JOIN riads r ON r.id = m.riad_id JOIN cities c ON c.id = r.city_id"
        " WHERE b.user_id = ? ORDER BY b.created_at DESC, b.id DESC", (uid,))
    tours = db.query(
        "SELECT b.*, gd.name AS guide_name, gd.id AS guide_id, gd.photo, c.name_en, c.name_fr, c.name_zh, c.name_ar,"
        " c.theme FROM guide_bookings b JOIN guides gd ON gd.id = b.guide_id JOIN cities c ON c.id = gd.city_id"
        " WHERE b.user_id = ? ORDER BY b.created_at DESC, b.id DESC", (uid,))
    today = svc.today().isoformat()
    for b in rooms:
        b["nights"] = svc.nights_between(b["check_in"], b["check_out"])
        b["cancellable"] = b["status"] in svc.ACTIVE_STATUSES and b["check_in"] > today
        b["reviewable"] = svc.can_review(db, uid, "riad", b["riad_id"]) and not svc.has_reviewed(db, uid, "riad", b["riad_id"])
    for b in tours:
        b["cancellable"] = b["status"] in svc.ACTIVE_STATUSES and b["tour_date"] > today
        b["reviewable"] = svc.can_review(db, uid, "guide", b["guide_id"]) and not svc.has_reviewed(db, uid, "guide", b["guide_id"])
    return render_template("my_bookings.html", rooms=rooms, tours=tours, tab=request.args.get("tab", "rooms"))


@bp.route("/booking/<btype>/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel(btype, booking_id):
    try:
        svc.cancel_booking(get_db(), btype, booking_id, user_id=g.user["id"])
        flash(translate("booking_cancelled"), "success")
    except svc.ServiceError as e:
        flash(error_message(e), "error")
    return redirect(url_for("main.my_bookings", tab="guides" if btype == "guide" else "rooms"))


@bp.route("/reviews/<target_type>/<int:target_id>", methods=["POST"])
@login_required
def add_review(target_type, target_id):
    if target_type not in ("riad", "guide"):
        abort(404)
    db = get_db()
    try:
        files = [f for f in request.files.getlist("photos") if f and f.filename][:svc.MAX_REVIEW_PHOTOS]
        paths = [save_upload(f) for f in files]  # validates the image type first
        rid = svc.add_review(db, g.user["id"], target_type, target_id,
                             request.form.get("rating"), request.form.get("comment"))
        svc.add_review_photos(db, rid, [p for p in paths if p])
        flash(translate("saved"), "success")
    except svc.ServiceError as e:
        flash(error_message(e), "error")
    endpoint = "main.riad_detail" if target_type == "riad" else "main.guide_detail"
    key = "riad_id" if target_type == "riad" else "guide_id"
    return redirect(url_for(endpoint, **{key: target_id}) + "#reviews")


@bp.route("/reviews/<int:review_id>/reply", methods=["POST"])
@login_required
def reply_review(review_id):
    """Owner reply: the platform (admin) for riads, the guide himself for guide reviews."""
    db = get_db()
    v = db.query("SELECT target_type, target_id FROM reviews WHERE id = ?", (review_id,), one=True)
    if not v:
        abort(404)
    try:
        svc.reply_review(db, review_id, g.user, request.form.get("reply"))
        flash(translate("saved"), "success")
    except svc.ServiceError as e:
        if e.key == "forbidden":
            abort(403)
        flash(error_message(e), "error")
    back = request.form.get("next")
    if back and back.startswith("/") and not back.startswith("//"):
        return redirect(back)
    endpoint = "main.riad_detail" if v["target_type"] == "riad" else "main.guide_detail"
    return redirect(url_for(endpoint, **{"riad_id" if v["target_type"] == "riad" else "guide_id": v["target_id"]}) + "#reviews")

"""Guide portal: a licensed guide logs in to see his tours, chat with tourists and reply to reviews."""
import functools

from flask import Blueprint, abort, g, render_template

from . import services as svc
from .auth import login_required
from .db import get_db

bp = Blueprint("guide", __name__, url_prefix="/guide")


def guide_required(view):
    @functools.wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "guide":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@bp.route("/")
@guide_required
def dashboard():
    db = get_db()
    guide = svc.guide_of_user(db, g.user["id"])
    if not guide:
        abort(403)
    tours = db.query(
        "SELECT b.*, u.full_name, u.nationality,"
        " (SELECT COUNT(*) FROM messages m WHERE m.guide_booking_id = b.id AND m.is_read = 0 AND m.sender_id <> ?) AS unread,"
        " (SELECT COUNT(*) FROM messages m WHERE m.guide_booking_id = b.id) AS msg_count"
        " FROM guide_bookings b JOIN users u ON u.id = b.user_id WHERE b.guide_id = ?"
        " ORDER BY CASE WHEN b.status IN ('pending','confirmed') THEN 0 ELSE 1 END, b.tour_date",
        (g.user["id"], guide["id"]))
    reviews = svc.list_reviews(db, "guide", guide["id"])
    stats = {
        "upcoming": sum(1 for t in tours if t["status"] in ("pending", "confirmed") and t["tour_date"] >= svc.today().isoformat()),
        "done": sum(1 for t in tours if t["status"] == "completed"),
        "earned": sum(t["total_price"] for t in tours if t["status"] in ("confirmed", "completed")),
        "rating": svc.rating_summary(db, "guide", guide["id"]),
    }
    return render_template("guide/dashboard.html", guide=guide, tours=tours, reviews=reviews, stats=stats,
                           review_photos=svc.review_photos_for(db, [v["id"] for v in reviews]))

"""Version 3 features: availability calendar, recommendations, tourist-guide chat,
review photos & owner replies, booking PDF/QR + verification, admin live
notifications, currency display and the database upgrade (migration)."""
import datetime

import pytest

from marhaba import services as svc
from marhaba.db import Database
from conftest import (ADMIN, GUIDE_HASSAN, GUIDE_SALMA, LIHUA, ROOM_DOUBLE, ROOM_SUITE, SOPHIE,
                      TODAY, d, future, login)


def user(db, uid):
    return db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)


def make_guide_user(db):
    """Give guide Salma a login account (role 'guide') linked through guides.user_id."""
    uid = svc.register_user(db, "salma", "salma@test.ma", "Guide123", "Salma", role="guide")
    db.execute("UPDATE guides SET user_id = ? WHERE id = ?", (uid, GUIDE_SALMA))
    db.commit()
    return uid


def guide_booking(db, user_id=LIHUA, guide=GUIDE_SALMA, days=10):
    return svc.create_guide_booking(db, user_id, guide, d(days), 2, "Hello", on_date=TODAY)


# ------------------------------------------------------------------ calendar
class TestCalendar:
    def test_month_has_every_day(self, db):
        cal = svc.room_calendar(db, ROOM_DOUBLE, 2026, 2, on_date=TODAY)
        assert len(cal["days"]) == 28 and cal["days"][0]["date"] == "2026-02-01"

    def test_booked_nights_crossed_but_checkout_day_free(self, db):
        svc.create_room_booking(db, LIHUA, ROOM_DOUBLE, "2026-03-10", "2026-03-12", 2, on_date=TODAY)
        days = {x["date"]: x for x in svc.room_calendar(db, ROOM_DOUBLE, 2026, 3, on_date=TODAY)["days"]}
        assert days["2026-03-10"]["booked"] and days["2026-03-11"]["booked"]
        assert not days["2026-03-12"]["booked"] and not days["2026-03-09"]["booked"]

    def test_cancelled_booking_frees_days(self, db):
        bid = svc.create_room_booking(db, LIHUA, ROOM_DOUBLE, "2026-03-10", "2026-03-12", 2, on_date=TODAY)
        svc.cancel_booking(db, "room", bid, user_id=LIHUA, on_date=TODAY)
        days = {x["date"]: x for x in svc.room_calendar(db, ROOM_DOUBLE, 2026, 3, on_date=TODAY)["days"]}
        assert not days["2026-03-10"]["booked"]

    def test_weekend_price_and_past_days(self, db):
        days = {x["date"]: x for x in svc.room_calendar(db, ROOM_DOUBLE, 2026, 3, on_date=TODAY)["days"]}
        assert days["2026-03-06"]["weekend"] and days["2026-03-06"]["price"] == 550  # Friday +10 %
        assert days["2026-03-09"]["price"] == 500
        assert not days["2026-03-01"]["past"]
        feb = svc.room_calendar(db, ROOM_DOUBLE, 2026, 2, on_date=TODAY)["days"]
        assert all(x["past"] for x in feb)

    def test_unknown_room(self, db):
        with pytest.raises(svc.ServiceError):
            svc.room_calendar(db, 999, 2026, 3)

    def test_api(self, client):
        r = client.get("/api/calendar?room_id=1&month=2026-12")
        assert r.status_code == 200 and len(r.get_json()["days"]) == 31
        assert client.get("/api/calendar?room_id=1&month=bad").status_code == 400


# ------------------------------------------------------------ recommendations
class TestAlsoLiked:
    def test_co_booking_first(self, db):
        svc.save_riad(db, {"name": "Dar Three", "address": "Derb 3", "stars": 3, "city_id": 1, "amenities": ""})
        svc.save_room(db, 3, {"name": "Three Room", "room_type": "double", "capacity": 2, "price_per_night": 300})
        svc.create_room_booking(db, LIHUA, ROOM_DOUBLE, d(5), d(6), 1, on_date=TODAY)
        svc.create_room_booking(db, LIHUA, ROOM_SUITE, d(8), d(9), 1, on_date=TODAY)
        assert svc.also_liked(db, 1, limit=2)[0] == 2  # Li Hua booked riad 1 and riad 2

    def test_never_recommends_itself_and_fills_up(self, db):
        ids = svc.also_liked(db, 1, limit=3)
        assert 1 not in ids and ids == [2]

    def test_inactive_excluded(self, db):
        db.execute("UPDATE riads SET is_active = 0 WHERE id = 2")
        db.commit()
        assert svc.also_liked(db, 1) == []


# ------------------------------------------------------------------- chat
class TestMessages:
    def test_parties_can_chat_others_cannot(self, db):
        gid = make_guide_user(db)
        bid = guide_booking(db)
        assert svc.can_chat(db, bid, user(db, LIHUA))
        assert svc.can_chat(db, bid, user(db, gid))
        assert svc.can_chat(db, bid, user(db, ADMIN))
        assert not svc.can_chat(db, bid, user(db, SOPHIE))
        with pytest.raises(svc.ServiceError):
            svc.send_message(db, bid, user(db, SOPHIE), "hi")

    def test_send_list_and_unread(self, db):
        gid = make_guide_user(db)
        bid = guide_booking(db)
        svc.send_message(db, bid, user(db, LIHUA), "Where do we meet?")
        assert svc.unread_count(db, user(db, gid)) == 1
        assert svc.unread_count(db, user(db, LIHUA)) == 0
        rows = svc.list_messages(db, bid, user(db, gid))
        assert [m["body"] for m in rows] == ["Where do we meet?"]
        assert svc.unread_count(db, user(db, gid)) == 0  # reading marks as read

    @pytest.mark.parametrize("body", ["", "   ", "x" * 1001], ids=["empty", "spaces", "too_long"])
    def test_length(self, db, body):
        bid = guide_booking(db)
        with pytest.raises(svc.ServiceError) as e:
            svc.send_message(db, bid, user(db, LIHUA), body)
        assert e.value.key == "err_message_length"

    def test_closed_after_cancel(self, db):
        bid = guide_booking(db)
        svc.cancel_booking(db, "guide", bid, user_id=LIHUA, on_date=TODAY)
        with pytest.raises(svc.ServiceError) as e:
            svc.send_message(db, bid, user(db, LIHUA), "still there?")
        assert e.value.key == "err_chat_closed"

    def test_after_id(self, db):
        bid = guide_booking(db)
        m1 = svc.send_message(db, bid, user(db, LIHUA), "one")
        svc.send_message(db, bid, user(db, LIHUA), "two")
        assert [m["body"] for m in svc.list_messages(db, bid, user(db, LIHUA), after_id=m1)] == ["two"]

    def test_http_api(self, client, db):
        bid = guide_booking(db)
        assert client.get(f"/api/messages/{bid}").status_code in (302, 401)  # login required
        login(client, "lihua", "Pass1234")
        r = client.post(f"/api/messages/{bid}", data={"body": "你好!"})
        data = r.get_json()
        assert data["ok"] and data["messages"][-1]["body"] == "你好!" and data["messages"][-1]["mine"]
        client.get("/auth/logout")
        login(client, "sophie", "Pass1234")
        assert client.get(f"/api/messages/{bid}").status_code == 400


# ---------------------------------------------------- review photos & replies
class TestReviewExtras:
    def review(self, db, target_type="riad", target_id=1):
        db.execute("INSERT INTO reviews (user_id, target_type, target_id, rating, comment, is_visible, created_at)"
                   " VALUES (?, ?, ?, 5, 'Lovely place', 1, ?)", (LIHUA, target_type, target_id, svc.now_str()))
        db.commit()
        return db.scalar("SELECT MAX(id) FROM reviews")

    def test_photos_max_three(self, db):
        rid = self.review(db)
        svc.add_review_photos(db, rid, [f"uploads/p{i}.jpg" for i in range(5)])
        assert len(svc.review_photos_for(db, [rid])[rid]) == svc.MAX_REVIEW_PHOTOS == 3

    def test_admin_replies_to_riad_review(self, db):
        rid = self.review(db)
        svc.reply_review(db, rid, user(db, ADMIN), "Thank you, come back soon!")
        row = db.query("SELECT reply, reply_by FROM reviews WHERE id = ?", (rid,), one=True)
        assert row["reply"].startswith("Thank you") and row["reply_by"] == ADMIN

    def test_guide_replies_only_to_own_reviews(self, db):
        gid = make_guide_user(db)
        own = self.review(db, "guide", GUIDE_SALMA)
        other = self.review(db, "guide", GUIDE_HASSAN)
        riad = self.review(db, "riad", 1)
        assert svc.can_reply(db, own, user(db, gid))
        assert not svc.can_reply(db, other, user(db, gid))
        assert not svc.can_reply(db, riad, user(db, gid))

    def test_tourist_cannot_reply(self, db):
        rid = self.review(db)
        with pytest.raises(svc.ServiceError):
            svc.reply_review(db, rid, user(db, SOPHIE), "Fake owner reply")

    def test_reply_length(self, db):
        rid = self.review(db)
        with pytest.raises(svc.ServiceError):
            svc.reply_review(db, rid, user(db, ADMIN), "x")


# ------------------------------------------------------------ PDF, QR, verify
class TestConfirmationPdf:
    def paid_booking(self, client, db):
        login(client, "lihua", "Pass1234")
        r = client.post("/book/room", data={"room_id": ROOM_DOUBLE, "check_in": future(40),
                                            "check_out": future(42), "guests": 2})
        bid = int(r.location.rstrip("/").split("/")[-1])
        return bid, r.location

    def test_pdf_only_after_payment(self, client, db):
        bid, url = self.paid_booking(client, db)
        assert client.get(f"/booking/room/{bid}/pdf").status_code == 404  # still pending
        client.post(url, data={"method": "alipay"})
        r = client.get(f"/booking/room/{bid}/pdf")
        assert r.status_code == 200 and r.mimetype == "application/pdf" and r.data[:4] == b"%PDF"
        assert b"<svg" in client.get(url).data  # QR code on the booking page

    def test_pdf_private(self, client, db):
        bid, url = self.paid_booking(client, db)
        client.post(url, data={"method": "wechat"})
        client.get("/auth/logout")
        login(client, "sophie", "Pass1234")
        assert client.get(f"/booking/room/{bid}/pdf").status_code == 404

    def test_verify_page(self, client, db):
        bid, _ = self.paid_booking(client, db)
        no = db.scalar("SELECT booking_no FROM room_bookings WHERE id = ?", (bid,))
        assert client.get(f"/verify/{no}").status_code == 200
        assert client.get("/verify/RB000NOPE").status_code == 404


# --------------------------------------------------------- live notifications
class TestNotifications:
    def test_events_since(self, db):
        since = "2000-01-01 00:00:00"
        bid = svc.create_room_booking(db, LIHUA, ROOM_DOUBLE, d(5), d(6), 1, on_date=TODAY)
        svc.pay_booking(db, LIHUA, "room", bid, "alipay")
        types = [e["type"] for e in svc.notifications_since(db, since)]
        assert "room" in types and "payment" in types
        assert svc.notifications_since(db, "2999-01-01 00:00:00") == []
        assert svc.notifications_since(db, since)[0]["who"] == "Li Hua"

    def test_admin_only(self, client):
        login(client, "lihua", "Pass1234")
        assert client.get("/admin/api/notifications").status_code in (302, 403)
        client.get("/auth/logout")
        login(client, "admin", "Admin123")
        r = client.get("/admin/api/notifications?since=2000-01-01 00:00:00")
        assert r.status_code == 200 and "events" in r.get_json()


# ----------------------------------------------------------- currency & pages
class TestCurrencyAndPages:
    def test_prices_carry_mad_value_for_switcher(self, client):
        html = client.get("/riads/1").get_data(as_text=True)
        assert 'class="money" data-mad="500' in html
        assert "currency" in html

    def test_riad_page_sections(self, client):
        html = client.get("/riads/1").get_data(as_text=True)
        for marker in ('id="calendar"', "lightbox"):
            assert marker in html


# --------------------------------------------------------------- migration
class TestMigration:
    def test_migrate_is_idempotent(self, app):
        from marhaba.upgrade import migrate
        db = Database(app.config["DATABASE_URL"])
        migrate(db)
        assert migrate(db) == []  # second run has nothing left to do
        for table in ("riad_photos", "messages", "review_photos"):
            assert db.scalar(f"SELECT COUNT(*) FROM {table}") is not None
        db.close()

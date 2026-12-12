"""Payments (Alipay / WeChat / UnionPay / card simulation), booking lifecycle,
module 5 (reviews) and module 6 (statistics dashboard)."""
import datetime

import pytest

from marhaba import services as svc
from conftest import GUIDE_SALMA, LIHUA, ROOM_DOUBLE, SOPHIE, TODAY, d, future, login


def room_booking(db, user=LIHUA, ci=10, co=12):
    return svc.create_room_booking(db, user, ROOM_DOUBLE, d(ci), d(co), 2, on_date=TODAY)


class TestPayment:
    @pytest.mark.parametrize("method", svc.PAYMENT_METHODS)
    def test_pay_confirms_booking(self, db, method):
        bid = room_booking(db)
        tx = svc.pay_booking(db, LIHUA, "room", bid, method)
        assert db.scalar("SELECT status FROM room_bookings WHERE id = ?", (bid,)) == "confirmed"
        p = db.query("SELECT * FROM payments WHERE transaction_no = ?", (tx,), one=True)
        assert p["method"] == method and p["amount"] == 1000 and p["status"] == "paid"

    def test_cannot_pay_twice(self, db):
        bid = room_booking(db)
        svc.pay_booking(db, LIHUA, "room", bid, "alipay")
        with pytest.raises(svc.ServiceError) as e:
            svc.pay_booking(db, LIHUA, "room", bid, "wechat")
        assert e.value.key == "err_booking_not_payable"

    def test_cannot_pay_someone_elses_booking(self, db):
        bid = room_booking(db, user=SOPHIE)
        with pytest.raises(svc.ServiceError) as e:
            svc.pay_booking(db, LIHUA, "room", bid, "alipay")
        assert e.value.key == "err_booking_not_found"

    def test_unknown_method(self, db):
        bid = room_booking(db)
        with pytest.raises(svc.ServiceError) as e:
            svc.pay_booking(db, LIHUA, "room", bid, "bitcoin")
        assert e.value.key == "err_payment_method"

    def test_http_pay(self, client, db):
        login(client, "lihua", "Pass1234")
        r = client.post("/book/room", data={"room_id": ROOM_DOUBLE, "check_in": future(50),
                                            "check_out": future(51), "guests": 1})
        client.post(r.location, data={"method": "wechat"})
        assert db.scalar("SELECT method FROM payments") == "wechat"


class TestCancellation:
    def test_cancel_paid_booking_refunds(self, db):
        bid = room_booking(db)
        svc.pay_booking(db, LIHUA, "room", bid, "unionpay")
        svc.cancel_booking(db, "room", bid, user_id=LIHUA, on_date=TODAY)
        assert db.scalar("SELECT status FROM room_bookings WHERE id = ?", (bid,)) == "cancelled"
        assert db.scalar("SELECT status FROM payments WHERE booking_id = ?", (bid,)) == "refunded"

    def test_cannot_cancel_on_or_after_start(self, db):
        bid = room_booking(db, ci=10, co=12)
        with pytest.raises(svc.ServiceError) as e:
            svc.cancel_booking(db, "room", bid, user_id=LIHUA, on_date=TODAY + datetime.timedelta(days=10))
        assert e.value.key == "err_cancel_too_late"

    def test_admin_status_workflow(self, db):
        bid = room_booking(db)
        with pytest.raises(svc.ServiceError):
            svc.set_booking_status(db, "room", bid, "completed")  # must be confirmed first
        svc.set_booking_status(db, "room", bid, "confirmed")
        svc.set_booking_status(db, "room", bid, "completed")
        with pytest.raises(svc.ServiceError):
            svc.set_booking_status(db, "room", bid, "cancelled")  # completed is final


class TestReviews:
    def _finished_stay(self, db, user=LIHUA):
        bid = room_booking(db, user=user, ci=1, co=3)
        svc.pay_booking(db, user, "room", bid, "alipay")
        return TODAY + datetime.timedelta(days=5)  # a day after the stay

    def test_cannot_review_without_finished_stay(self, db):
        room_booking(db)  # future, unpaid
        with pytest.raises(svc.ServiceError) as e:
            svc.add_review(db, LIHUA, "riad", 1, 5, "Lovely place!", on_date=TODAY)
        assert e.value.key == "err_review_not_allowed"

    def test_review_after_stay_and_rating_average(self, db):
        later = self._finished_stay(db)
        svc.add_review(db, LIHUA, "riad", 1, 5, "Lovely rooftop!", on_date=later)
        bid = svc.create_room_booking(db, SOPHIE, 2, d(1), d(2), 2, on_date=TODAY)
        svc.set_booking_status(db, "room", bid, "confirmed")
        svc.set_booking_status(db, "room", bid, "completed")
        svc.add_review(db, SOPHIE, "riad", 1, 4, "Très bien !", on_date=later)
        assert svc.rating_summary(db, "riad", 1) == {"count": 2, "avg": 4.5}

    def test_one_review_per_user(self, db):
        later = self._finished_stay(db)
        svc.add_review(db, LIHUA, "riad", 1, 5, "Lovely rooftop!", on_date=later)
        with pytest.raises(svc.ServiceError) as e:
            svc.add_review(db, LIHUA, "riad", 1, 4, "Second try", on_date=later)
        assert e.value.key == "err_review_duplicate"

    @pytest.mark.parametrize("rating,comment,key", [(0, "Good stay", "err_rating"), (6, "Good stay", "err_rating"),
                                                    (5, "ok", "err_comment_length"), (5, "x" * 501, "err_comment_length")])
    def test_review_validation(self, db, rating, comment, key):
        later = self._finished_stay(db)
        with pytest.raises(svc.ServiceError) as e:
            svc.add_review(db, LIHUA, "riad", 1, rating, comment, on_date=later)
        assert e.value.key == key

    def test_hidden_review_not_counted(self, db):
        later = self._finished_stay(db)
        rid = svc.add_review(db, LIHUA, "riad", 1, 1, "Not for me", on_date=later)
        db.execute("UPDATE reviews SET is_visible = 0 WHERE id = ?", (rid,))
        db.commit()
        assert svc.rating_summary(db, "riad", 1)["count"] == 0
        assert svc.list_reviews(db, "riad", 1) == []

    def test_guide_review_after_tour(self, db):
        bid = svc.create_guide_booking(db, LIHUA, GUIDE_SALMA, d(3), 2, on_date=TODAY)
        svc.pay_booking(db, LIHUA, "guide", bid, "wechat")
        svc.add_review(db, LIHUA, "guide", GUIDE_SALMA, 5, "讲解非常专业！", on_date=TODAY + datetime.timedelta(days=4))
        assert svc.rating_summary(db, "guide", GUIDE_SALMA)["avg"] == 5


class TestDashboard:
    def test_stats_reflect_payments(self, db):
        bid = room_booking(db)
        svc.pay_booking(db, LIHUA, "room", bid, "alipay")
        gid = svc.create_guide_booking(db, SOPHIE, GUIDE_SALMA, d(4), 5, on_date=TODAY)
        svc.pay_booking(db, SOPHIE, "guide", gid, "card")
        s = svc.dashboard_stats(db)
        assert s["kpi"]["revenue"] == 1000 + 460
        assert s["kpi"]["users"] == 2 and s["kpi"]["room_bookings"] == 1
        assert {m["method"] for m in s["methods"]} == {"alipay", "card"}
        assert len(s["per_month"]["months"]) == 6
        assert sum(n["n"] for n in s["nationalities"]) == 2

    def test_stats_api_admin_only(self, client):
        login(client, "lihua", "Pass1234")
        assert client.get("/admin/api/stats").status_code == 403
        client.post("/auth/logout")
        login(client, "admin", "Admin123")
        assert "kpi" in client.get("/admin/api/stats").get_json()


class TestI18n:
    @pytest.mark.parametrize("lang,text", [("zh", "庭院民宿"), ("fr", "Riads"), ("ar", "dir=\"rtl\"")])
    def test_language_switch(self, client, lang, text):
        r = client.get(f"/?lang={lang}")
        assert text in r.get_data(as_text=True)

    def test_every_key_has_four_languages(self):
        from marhaba.i18n import T
        assert all(len(v) == 4 and all(v) for v in T.values())

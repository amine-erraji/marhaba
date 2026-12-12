"""Module 4 — local guide booking."""
import pytest

from marhaba import services as svc
from conftest import GUIDE_HASSAN, GUIDE_SALMA, LIHUA, SOPHIE, TODAY, d, future, login


def book(db, user=LIHUA, guide=GUIDE_SALMA, day=5, people=2, note=""):
    return svc.create_guide_booking(db, user, guide, d(day), people, note, on_date=TODAY)


def test_guide_booking_created(db):
    bid = book(db)
    b = db.query("SELECT * FROM guide_bookings WHERE id = ?", (bid,), one=True)
    assert b["status"] == "pending" and b["total_price"] == 400 and b["booking_no"].startswith("GB")


@pytest.mark.parametrize("people,expected", [(1, 400), (4, 400), (5, 460), (8, 640)])
def test_price_rule(db, people, expected):
    bid = book(db, people=people)
    assert db.scalar("SELECT total_price FROM guide_bookings WHERE id = ?", (bid,)) == expected


def test_guide_only_once_per_day(db):
    book(db, day=5)
    with pytest.raises(svc.ServiceError) as e:
        book(db, user=SOPHIE, day=5)
    assert e.value.key == "err_guide_unavailable"
    book(db, user=SOPHIE, day=6)
    book(db, user=SOPHIE, guide=GUIDE_HASSAN, day=5)


def test_busy_dates_listed(db):
    book(db, day=5)
    book(db, day=9)
    assert svc.guide_busy_dates(db, GUIDE_SALMA, start=TODAY) == [d(5), d(9)]


@pytest.mark.parametrize("day,people,key", [
    (0, 2, "err_tour_date_future"),
    (-3, 2, "err_tour_date_future"),
    (5, 0, "err_group_size"),
    (5, 9, "err_group_size"),
])
def test_invalid_guide_requests(db, day, people, key):
    with pytest.raises(svc.ServiceError) as e:
        book(db, day=day, people=people)
    assert e.value.key == key


def test_note_too_long(db):
    with pytest.raises(svc.ServiceError) as e:
        book(db, note="x" * 301)
    assert e.value.key == "err_note_long"


def test_language_filter_finds_chinese_speaking_guide(client):
    r = client.get("/guides?language=Chinese")
    assert b"Salma" in r.data and b"Hassan" not in r.data


def test_guide_crud_validation(db):
    with pytest.raises(svc.ServiceError) as e:
        svc.save_guide(db, {"name": "X", "license_no": "MA-GT-0001", "languages": "Arabic",
                            "city_id": 1, "price_per_day": 100, "max_group": 5})
    assert e.value.key == "err_license_taken"
    with pytest.raises(svc.ServiceError) as e:
        svc.save_guide(db, {"name": "X", "license_no": "bad licence!", "languages": "Arabic",
                            "city_id": 1, "price_per_day": 100, "max_group": 5})
    assert e.value.key == "err_license"


def test_http_guide_booking(client, db):
    login(client, "lihua", "Pass1234")
    r = client.post("/book/guide", data={"guide_id": GUIDE_HASSAN, "tour_date": future(20), "people": 3})
    assert "/booking/guide/" in r.location
    assert db.scalar("SELECT COUNT(*) FROM guide_bookings") == 1

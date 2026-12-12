"""Module 3 — room booking with date-conflict checking."""
import pytest

from marhaba import services as svc
from conftest import LIHUA, ROOM_DOUBLE, ROOM_FAMILY, SOPHIE, TODAY, d, future, login


def book(db, user=LIHUA, room=ROOM_DOUBLE, ci=10, co=13, guests=2):
    return svc.create_room_booking(db, user, room, d(ci), d(co), guests, on_date=TODAY)


def test_booking_created_pending_with_correct_total(db):
    bid = book(db)
    b = db.query("SELECT * FROM room_bookings WHERE id = ?", (bid,), one=True)
    assert b["status"] == "pending"
    assert b["total_price"] == 3 * 500
    assert b["booking_no"].startswith("RB")


@pytest.mark.parametrize("ci,co", [(10, 13), (11, 12), (9, 11), (12, 15), (8, 16)])
def test_overlapping_stays_are_rejected(db, ci, co):
    book(db, ci=10, co=13)
    with pytest.raises(svc.ServiceError) as e:
        book(db, user=SOPHIE, ci=ci, co=co)
    assert e.value.key == "err_room_unavailable"


def test_back_to_back_stays_are_allowed(db):
    book(db, ci=10, co=13)
    book(db, user=SOPHIE, ci=13, co=15)  # check-in on the previous check-out day
    book(db, user=SOPHIE, ci=7, co=10)


def test_same_dates_other_room_allowed(db):
    book(db, room=ROOM_DOUBLE)
    book(db, user=SOPHIE, room=ROOM_FAMILY)


def test_cancelled_booking_frees_the_room(db):
    bid = book(db)
    svc.cancel_booking(db, "room", bid, user_id=LIHUA, on_date=TODAY)
    book(db, user=SOPHIE)


@pytest.mark.parametrize("ci,co,guests,key", [
    (-1, 2, 2, "err_date_past"),
    (5, 5, 2, "err_checkout_before_checkin"),
    (6, 4, 2, "err_checkout_before_checkin"),
    (1, 40, 2, "err_too_many_nights"),
    (1, 2, 3, "err_guests_capacity"),
    (1, 2, 0, "err_guests_capacity"),
    (400, 401, 2, "err_date_too_far"),
])
def test_invalid_requests(db, ci, co, guests, key):
    with pytest.raises(svc.ServiceError) as e:
        book(db, ci=ci, co=co, guests=guests)
    assert e.value.key == key


def test_invalid_date_format(db):
    with pytest.raises(svc.ServiceError) as e:
        svc.create_room_booking(db, LIHUA, ROOM_DOUBLE, "31/12/2026", "2027-01-02", 2, on_date=TODAY)
    assert e.value.key == "err_invalid_date"


def test_inactive_room_cannot_be_booked(db):
    db.execute("UPDATE rooms SET is_active = 0 WHERE id = ?", (ROOM_DOUBLE,))
    db.commit()
    with pytest.raises(svc.ServiceError) as e:
        book(db)
    assert e.value.key == "err_room_not_found"


def test_http_booking_flow(client, db):
    login(client, "lihua", "Pass1234")
    r = client.post("/book/room", data={"room_id": ROOM_DOUBLE, "check_in": future(40),
                                        "check_out": future(42), "guests": 2})
    assert r.status_code == 302 and "/booking/room/" in r.location
    assert client.get(r.location).status_code == 200
    # a second identical request must fail and not create a booking
    client.post("/book/room", data={"room_id": ROOM_DOUBLE, "check_in": future(41),
                                    "check_out": future(43), "guests": 2})
    assert db.scalar("SELECT COUNT(*) FROM room_bookings") == 1


def test_other_users_booking_is_private(client, db):
    bid = book(db, user=SOPHIE)
    login(client, "lihua", "Pass1234")
    assert client.get(f"/booking/room/{bid}").status_code == 404

"""Module 2 — riad information management and search."""
import pytest

from marhaba import services as svc
from conftest import LIHUA, ROOM_DOUBLE, TODAY, d, future, login


def names(rows):
    return [r["name"] for r in rows]


class TestSearch:
    def test_all_active_riads(self, db):
        assert set(names(svc.search_riads(db))) == {"Dar Azraq", "Riad Rouge"}

    def test_filter_by_city(self, db):
        assert names(svc.search_riads(db, city_id=2)) == ["Riad Rouge"]

    def test_filter_by_keyword(self, db):
        assert names(svc.search_riads(db, keyword="azraq")) == ["Dar Azraq"]

    def test_filter_by_guests_uses_room_capacity(self, db):
        assert names(svc.search_riads(db, guests=4)) == ["Dar Azraq"]  # only Blue Family fits 4

    def test_filter_by_max_price_and_match_price(self, db):
        rows = svc.search_riads(db, max_price=600)
        assert names(rows) == ["Dar Azraq"]
        assert rows[0]["match_price"] == 500

    def test_sort_by_price(self, db):
        assert names(svc.search_riads(db, sort="price_asc")) == ["Dar Azraq", "Riad Rouge"]
        assert names(svc.search_riads(db, sort="price_desc")) == ["Riad Rouge", "Dar Azraq"]

    def test_dates_exclude_fully_booked_riad(self, db):
        svc.create_room_booking(db, LIHUA, 3, d(10), d(12), 2, on_date=TODAY)  # the only room of Riad Rouge
        assert names(svc.search_riads(db, check_in=d(11), check_out=d(13))) == ["Dar Azraq"]
        assert len(svc.search_riads(db, check_in=d(12), check_out=d(14))) == 2

    def test_inactive_riad_hidden(self, db):
        db.execute("UPDATE riads SET is_active = 0 WHERE id = 2")
        db.commit()
        assert names(svc.search_riads(db)) == ["Dar Azraq"]

    def test_search_page_http(self, client):
        r = client.get("/riads?city=1&guests=2")
        assert r.status_code == 200 and b"Dar Azraq" in r.data and b"Riad Rouge" not in r.data

    def test_quote_api(self, client):
        r = client.get(f"/api/quote?room_id={ROOM_DOUBLE}&check_in={future(30)}&check_out={future(33)}&guests=2")
        assert r.get_json()["ok"] and r.get_json()["total"] == 1500


class TestRiadCrud:
    def test_create_and_update_riad(self, db):
        rid = svc.save_riad(db, {"name": "Dar Fès", "address": "Talaa", "stars": "3", "city_id": "1"})
        svc.save_riad(db, {"name": "Dar Fès Palace", "address": "Talaa", "stars": "5", "city_id": "1"}, rid)
        row = db.query("SELECT * FROM riads WHERE id = ?", (rid,), one=True)
        assert row["name"] == "Dar Fès Palace" and row["stars"] == 5

    @pytest.mark.parametrize("data,key", [
        ({"name": "", "address": "a", "stars": 3, "city_id": 1}, "err_riad_name"),
        ({"name": "x", "address": "", "stars": 3, "city_id": 1}, "err_riad_address"),
        ({"name": "x", "address": "a", "stars": 6, "city_id": 1}, "err_riad_stars"),
        ({"name": "x", "address": "a", "stars": 3, "city_id": ""}, "err_city_required"),
    ])
    def test_riad_validation(self, db, data, key):
        with pytest.raises(svc.ServiceError) as e:
            svc.save_riad(db, data)
        assert e.value.key == key

    @pytest.mark.parametrize("data,key", [
        ({"name": "", "room_type": "double", "capacity": 2, "price_per_night": 100}, "err_room_name"),
        ({"name": "x", "room_type": "castle", "capacity": 2, "price_per_night": 100}, "err_room_type"),
        ({"name": "x", "room_type": "double", "capacity": 11, "price_per_night": 100}, "err_room_capacity"),
        ({"name": "x", "room_type": "double", "capacity": 2, "price_per_night": 0}, "err_price"),
    ])
    def test_room_validation(self, db, data, key):
        with pytest.raises(svc.ServiceError) as e:
            svc.save_room(db, 1, data)
        assert e.value.key == key

    def test_admin_creates_riad_over_http(self, client, db):
        login(client, "admin", "Admin123")
        r = client.post("/admin/riads/new", data={"name": "Dar Test", "address": "Rue 1", "stars": "4", "city_id": "2"})
        assert r.status_code == 302
        assert db.scalar("SELECT COUNT(*) FROM riads WHERE name = 'Dar Test'") == 1

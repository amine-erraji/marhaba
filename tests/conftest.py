"""Shared pytest fixtures: a fresh SQLite database per test with a small, known data set."""
import datetime
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from marhaba import create_app, services as svc  # noqa: E402
from marhaba.config import TestConfig  # noqa: E402
from marhaba.db import Database, init_schema  # noqa: E402

TODAY = datetime.date(2026, 3, 1)  # fixed "today" used by service-level tests


def d(days):
    """A date `days` after the fixed TODAY, as ISO string."""
    return (TODAY + datetime.timedelta(days=days)).isoformat()


@pytest.fixture
def app(tmp_path):
    url = "sqlite:///" + str(tmp_path / "test.db")
    application = create_app(TestConfig, DATABASE_URL=url, UPLOAD_FOLDER=str(tmp_path / "uploads"))
    db = Database(url)
    init_schema(db)
    build_fixture_data(db)
    db.close()
    yield application


@pytest.fixture
def db(app):
    database = Database(app.config["DATABASE_URL"])
    yield database
    database.close()


@pytest.fixture
def client(app):
    return app.test_client()


def build_fixture_data(db):
    """2 cities, 2 riads (3 rooms), 2 guides, 1 admin, 2 tourists."""
    db.execute("INSERT INTO cities (name_en, name_fr, name_zh, name_ar, region, theme) VALUES "
               "('Chefchaouen','Chefchaouen','舍夫沙万','شفشاون','Tanger','blue')")
    db.execute("INSERT INTO cities (name_en, name_fr, name_zh, name_ar, region, theme) VALUES "
               "('Marrakech','Marrakech','马拉喀什','مراكش','Marrakech-Safi','terracotta')")
    db.commit()
    svc.save_riad(db, {"name": "Dar Azraq", "address": "Derb 1", "stars": 4, "city_id": 1, "amenities": "Rooftop"})
    svc.save_riad(db, {"name": "Riad Rouge", "address": "Derb 2", "stars": 5, "city_id": 2, "amenities": "Pool"})
    svc.save_room(db, 1, {"name": "Blue Double", "room_type": "double", "capacity": 2, "price_per_night": 500})
    svc.save_room(db, 1, {"name": "Blue Family", "room_type": "family", "capacity": 4, "price_per_night": 900})
    svc.save_room(db, 2, {"name": "Red Suite", "room_type": "suite", "capacity": 3, "price_per_night": 2000})
    svc.save_guide(db, {"name": "Salma", "license_no": "MA-GT-0001", "languages": "Arabic, Chinese",
                        "city_id": 1, "price_per_day": 400, "max_group": 8})
    svc.save_guide(db, {"name": "Hassan", "license_no": "MA-GT-0002", "languages": "French, English",
                        "city_id": 2, "price_per_day": 600, "max_group": 6})
    svc.register_user(db, "admin", "admin@test.ma", "Admin123", "Admin", role="admin")
    svc.register_user(db, "lihua", "lihua@test.cn", "Pass1234", "Li Hua", nationality="China")
    svc.register_user(db, "sophie", "sophie@test.fr", "Pass1234", "Sophie", nationality="France")


# ids from build_fixture_data
ADMIN, LIHUA, SOPHIE = 1, 2, 3
ROOM_DOUBLE, ROOM_FAMILY, ROOM_SUITE = 1, 2, 3
GUIDE_SALMA, GUIDE_HASSAN = 1, 2


def future(days):
    """A real future date (for HTTP tests, which use the real today)."""
    return (datetime.date.today() + datetime.timedelta(days=days)).isoformat()


def login(client, username, password):
    return client.post("/auth/login", data={"login": username, "password": password})

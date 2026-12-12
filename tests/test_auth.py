"""Module 1 — unified identity authentication."""
import pytest

from marhaba import create_app, services as svc
from marhaba.config import TestConfig
from conftest import ADMIN, LIHUA, login


class TestRegister:
    def test_register_success_stores_hashed_password(self, db):
        uid = svc.register_user(db, "wangwei", "wang@test.cn", "Secret99", "Wang Wei", "+86", "China")
        user = db.query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
        assert user["role"] == "tourist"
        assert user["password_hash"] != "Secret99"
        assert user["password_hash"].startswith(("scrypt:", "pbkdf2:"))

    @pytest.mark.parametrize("username", ["ab", "with space", "x" * 21, "bad-char!"])
    def test_register_rejects_bad_username(self, db, username):
        with pytest.raises(svc.ServiceError) as e:
            svc.register_user(db, username, "a@b.com", "Secret99", "Name")
        assert e.value.key == "err_username_format"

    @pytest.mark.parametrize("password", ["abc12", "onlyletters", "12345678", ""])
    def test_register_rejects_weak_password(self, db, password):
        with pytest.raises(svc.ServiceError) as e:
            svc.register_user(db, "newuser", "n@b.com", password, "Name")
        assert e.value.key == "err_password_weak"

    def test_register_rejects_bad_email(self, db):
        with pytest.raises(svc.ServiceError) as e:
            svc.register_user(db, "newuser", "not-an-email", "Secret99", "Name")
        assert e.value.key == "err_email_format"

    def test_register_rejects_duplicates(self, db):
        with pytest.raises(svc.ServiceError) as e:
            svc.register_user(db, "lihua", "other@test.cn", "Secret99", "X")
        assert e.value.key == "err_username_taken"
        with pytest.raises(svc.ServiceError) as e:
            svc.register_user(db, "other", "LIHUA@test.cn", "Secret99", "X")
        assert e.value.key == "err_email_taken"


class TestLogin:
    def test_authenticate_by_username_or_email(self, db):
        assert svc.authenticate(db, "lihua", "Pass1234")["id"] == LIHUA
        assert svc.authenticate(db, "lihua@test.cn", "Pass1234")["id"] == LIHUA

    def test_wrong_password(self, db):
        with pytest.raises(svc.ServiceError) as e:
            svc.authenticate(db, "lihua", "wrong")
        assert e.value.key == "err_login_failed"

    def test_disabled_account_cannot_login(self, db):
        db.execute("UPDATE users SET is_active = 0 WHERE id = ?", (LIHUA,))
        db.commit()
        with pytest.raises(svc.ServiceError) as e:
            svc.authenticate(db, "lihua", "Pass1234")
        assert e.value.key == "err_account_disabled"

    def test_http_login_and_logout(self, client):
        r = login(client, "lihua", "Pass1234")
        assert r.status_code == 302
        assert client.get("/bookings").status_code == 200
        client.post("/auth/logout")
        assert client.get("/bookings").status_code == 302  # redirected to login

    def test_admin_redirected_to_dashboard(self, client):
        r = login(client, "admin", "Admin123")
        assert r.location.endswith("/admin/")


class TestAccessControl:
    def test_login_required_redirects(self, client):
        r = client.get("/bookings")
        assert r.status_code == 302 and "/auth/login" in r.location

    def test_tourist_cannot_open_admin(self, client):
        login(client, "lihua", "Pass1234")
        assert client.get("/admin/").status_code == 403
        assert client.post("/admin/riads/1/toggle").status_code == 403

    def test_admin_can_open_admin(self, client):
        login(client, "admin", "Admin123")
        assert client.get("/admin/").status_code == 200

    def test_open_redirect_is_blocked(self, client):
        r = client.post("/auth/login?next=//evil.example.com", data={"login": "lihua", "password": "Pass1234"})
        assert "evil" not in r.location


class TestProfile:
    def test_change_password(self, db):
        svc.change_password(db, LIHUA, "Pass1234", "NewPass88")
        assert svc.authenticate(db, "lihua", "NewPass88")
        with pytest.raises(svc.ServiceError):
            svc.change_password(db, LIHUA, "wrong-old", "Another99")

    def test_update_profile(self, db):
        svc.update_profile(db, ADMIN, "Boss", "+212", "Morocco")
        assert db.scalar("SELECT full_name FROM users WHERE id = ?", (ADMIN,)) == "Boss"


def test_csrf_blocks_post_without_token(app):
    secured = create_app(TestConfig, DATABASE_URL=app.config["DATABASE_URL"], CSRF_ENABLED=True)
    c = secured.test_client()
    r = c.post("/auth/login", data={"login": "lihua", "password": "Pass1234"})
    assert r.status_code == 302
    with c.session_transaction() as s:
        assert "user_id" not in s  # login was refused
    c.get("/auth/login")  # page render creates the token
    with c.session_transaction() as s:
        token = s["csrf_token"]
    c.post("/auth/login", data={"login": "lihua", "password": "Pass1234", "csrf_token": token})
    with c.session_transaction() as s:
        assert s["user_id"] == LIHUA

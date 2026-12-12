"""Forgotten password: one-time token by e-mail (demo mode shows the e-mail on the page)."""
import datetime
import re

import pytest

from marhaba import services as svc
from conftest import LIHUA, login


def email_of(db, uid):
    return db.scalar("SELECT email FROM users WHERE id = ?", (uid,))


class TestService:
    def test_token_created_and_only_hash_stored(self, db):
        user, token = svc.request_password_reset(db, email_of(db, LIHUA).upper())   # e-mail is case-insensitive
        assert user["id"] == LIHUA and len(token) > 30
        row = db.query("SELECT token_hash FROM password_resets WHERE user_id = ?", (LIHUA,), one=True)
        assert row["token_hash"] != token and len(row["token_hash"]) == 64

    def test_unknown_email_gives_nothing(self, db):
        assert svc.request_password_reset(db, "nobody@nowhere.ma") == (None, None)

    def test_bad_email_format(self, db):
        with pytest.raises(svc.ServiceError) as e:
            svc.request_password_reset(db, "not-an-email")
        assert e.value.key == "err_email_format"

    def test_reset_changes_password_once(self, db):
        _, token = svc.request_password_reset(db, email_of(db, LIHUA))
        svc.reset_password(db, token, "NewPass99", "NewPass99")
        assert svc.authenticate(db, "lihua", "NewPass99")["id"] == LIHUA
        with pytest.raises(svc.ServiceError) as e:              # the link works only once
            svc.reset_password(db, token, "Other123", "Other123")
        assert e.value.key == "err_reset_invalid"

    def test_expired_token(self, db):
        _, token = svc.request_password_reset(db, email_of(db, LIHUA))
        later = datetime.datetime.now() + datetime.timedelta(minutes=svc.RESET_MINUTES + 1)
        assert svc.user_for_reset_token(db, token, now=later) is None

    def test_new_request_cancels_old_link(self, db):
        _, old = svc.request_password_reset(db, email_of(db, LIHUA))
        _, new = svc.request_password_reset(db, email_of(db, LIHUA))
        assert svc.user_for_reset_token(db, old) is None and svc.user_for_reset_token(db, new)

    def test_weak_or_mismatched_password(self, db):
        _, token = svc.request_password_reset(db, email_of(db, LIHUA))
        with pytest.raises(svc.ServiceError):
            svc.reset_password(db, token, "abc", "abc")
        with pytest.raises(svc.ServiceError):
            svc.reset_password(db, token, "NewPass99", "NewPass98")
        assert svc.user_for_reset_token(db, token)               # still usable after a mistake

    def test_rate_limit(self, db):
        for _ in range(svc.RESET_MAX_PER_HOUR):
            svc.request_password_reset(db, email_of(db, LIHUA))
        with pytest.raises(svc.ServiceError) as e:
            svc.request_password_reset(db, email_of(db, LIHUA))
        assert e.value.key == "err_reset_too_many"

    def test_disabled_account(self, db):
        db.execute("UPDATE users SET is_active = 0 WHERE id = ?", (LIHUA,))
        db.commit()
        assert svc.request_password_reset(db, email_of(db, LIHUA)) == (None, None)


class TestPages:
    def test_full_flow_in_demo_mode(self, client, db):
        assert b"/auth/forgot" in client.get("/auth/login").data          # link on the login page
        html = client.post("/auth/forgot", data={"email": email_of(db, LIHUA)}).get_data(as_text=True)
        link = re.search(r'href="(http://localhost/auth/reset/[^"]+)"', html).group(1)
        path = link.replace("http://localhost", "")
        assert client.get(path).status_code == 200
        r = client.post(path, data={"new_password": "Fresh123", "confirm_password": "Fresh123"})
        assert r.status_code == 302 and "/auth/login" in r.location
        login(client, "lihua", "Fresh123")
        assert client.get("/bookings").status_code == 200

    def test_same_answer_for_unknown_email(self, client):
        html = client.post("/auth/forgot", data={"email": "ghost@nowhere.ma"}).get_data(as_text=True)
        assert "ghost@nowhere.ma" in html and "/auth/reset/" not in html

    def test_invalid_token_redirects(self, client):
        r = client.get("/auth/reset/not-a-real-token")
        assert r.status_code == 302 and "/auth/forgot" in r.location

    def test_no_demo_accounts_on_login_page(self, client):
        html = client.get("/auth/login").get_data(as_text=True)
        assert "Tourist123" not in html and "Admin123" not in html

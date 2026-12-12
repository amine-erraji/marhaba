"""Marhaba — Riad & Local Guide Booking Platform (Flask application factory)."""
import os
import secrets

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

from . import db as database
from .config import Config
from .i18n import LANG_INDEX, RTL_LANGS, get_lang, translate


def create_app(config_object=Config, **overrides):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_object)
    app.config.update(overrides)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    database.init_app(app)

    from .admin import bp as admin_bp
    from .art import bp as art_bp
    from .auth import bp as auth_bp
    from .guide import bp as guide_bp
    from .main import bp as main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(art_bp)
    app.register_blueprint(guide_bp)

    @app.before_request
    def load_user_and_language():
        lang = request.args.get("lang")
        if lang in LANG_INDEX:
            session["lang"] = lang
        g.user = None
        uid = session.get("user_id")
        if uid:
            user = database.get_db().query("SELECT * FROM users WHERE id = ?", (uid,), one=True)
            if user and user["is_active"]:
                g.user = user
            else:
                session.pop("user_id", None)

    @app.before_request
    def csrf_protect():
        if not app.config.get("CSRF_ENABLED") or request.method != "POST":
            return
        token = session.get("csrf_token")
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not token or not sent or not secrets.compare_digest(token, sent):
            flash(translate("err_csrf"), "error")
            return redirect(request.referrer or url_for("main.index"))

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(16)
        return session["csrf_token"]

    def money(value):
        try:
            return f"{float(value):,.0f}"
        except (TypeError, ValueError):
            return "0"

    def cny(value):
        try:
            return f"{float(value) * app.config['RATE_MAD_TO_CNY']:,.0f}"
        except (TypeError, ValueError):
            return "0"

    def city_label(row):
        lang = get_lang()
        return (row.get(f"name_{lang}") or row.get(f"city_{lang}")
                or row.get("name_en") or row.get("city_en") or "")

    def riad_cover(row):
        from .media import riad_photos
        return riad_photos(row)[0]

    def city_cover(city_id):
        from .media import riad_photo_rows
        from flask import url_for
        rows = database.get_db().query("SELECT id FROM riads WHERE city_id = ? AND is_active = 1 ORDER BY id", (city_id,))
        for r in rows:
            photos = riad_photo_rows(r["id"])
            if photos:
                return url_for("static", filename=photos[0]["path"])
        return url_for("art.city_art", city_id=city_id)

    def mad(value, per=""):
        """Price in MAD that the currency switcher can convert (MAD / CNY / EUR / USD)."""
        from markupsafe import Markup
        try:
            v = float(value)
        except (TypeError, ValueError):
            v = 0.0
        return Markup(f'<span class="money" data-mad="{v:.2f}">{v:,.0f} MAD</span>{per}')

    def unread_messages():
        from .services import unread_count
        return unread_count(database.get_db(), g.get("user"))

    @app.context_processor
    def inject_globals():
        lang = get_lang()
        return {
            "t": lambda key, **kw: translate(key, lang, **kw),
            "lang": lang,
            "rtl": lang in RTL_LANGS,
            "languages": app.config["LANGUAGES"],
            "current_user": g.get("user"),
            "csrf_token": csrf_token,
            "money": money,
            "cny": cny,
            "city_label": city_label,
            "riad_cover": riad_cover,
            "city_cover": city_cover,
            "mad": mad,
            "currencies": app.config["CURRENCIES"],
            "unread": unread_messages,
        }

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", code=403, message_key="forbidden"), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, message_key="not_found"), 404

    @app.route("/lang/<code>")
    def set_language(code):
        if code not in LANG_INDEX:
            abort(404)
        session["lang"] = code
        return redirect(request.referrer or url_for("main.index"))

    return app

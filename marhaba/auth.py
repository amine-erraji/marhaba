"""Module 1 — unified identity authentication (register, login, logout, profile, forgotten password)."""
import functools

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for

from .db import get_db
from .i18n import translate
from .mailer import mail_enabled, send_mail
from .services import (ServiceError, authenticate, change_password, register_user, request_password_reset,
                       reset_password, update_profile, user_for_reset_token, RESET_MINUTES)

bp = Blueprint("auth", __name__, url_prefix="/auth")


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if g.get("user") is None:
            flash(translate("login_required"), "info")
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @functools.wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def error_message(err):
    return translate(err.key, **err.params)


def safe_next(url):
    return url if url and url.startswith("/") and not url.startswith("//") else None


@bp.route("/register", methods=["GET", "POST"])
def register():
    form = {}
    if request.method == "POST":
        form = request.form
        if form.get("password") != form.get("confirm_password"):
            flash(translate("err_password_mismatch"), "error")
        else:
            try:
                register_user(get_db(), form.get("username"), form.get("email"), form.get("password"),
                              form.get("full_name"), form.get("phone"), form.get("nationality"))
                flash(translate("registered_ok"), "success")
                return redirect(url_for("auth.login"))
            except ServiceError as e:
                flash(error_message(e), "error")
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            user = authenticate(get_db(), request.form.get("login"), request.form.get("password"))
            lang = session.get("lang")
            session.clear()
            if lang:
                session["lang"] = lang
            session["user_id"] = user["id"]
            flash(translate("welcome_user", name=user["full_name"]), "success")
            nxt = safe_next(request.args.get("next"))
            if user["role"] == "admin" and not nxt:
                return redirect(url_for("admin.dashboard"))
            if user["role"] == "guide" and not nxt:
                return redirect(url_for("guide.dashboard"))
            return redirect(nxt or url_for("main.index"))
        except ServiceError as e:
            flash(error_message(e), "error")
    return render_template("auth/login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    lang = session.get("lang")
    session.clear()
    if lang:
        session["lang"] = lang
    flash(translate("logged_out"), "info")
    return redirect(url_for("main.index"))


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    db = get_db()
    if request.method == "POST":
        try:
            if request.form.get("action") == "password":
                if request.form.get("new_password") != request.form.get("confirm_password"):
                    raise ServiceError("err_password_mismatch")
                change_password(db, g.user["id"], request.form.get("old_password"), request.form.get("new_password"))
                flash(translate("password_changed"), "success")
            else:
                update_profile(db, g.user["id"], request.form.get("full_name"),
                               request.form.get("phone"), request.form.get("nationality"))
                flash(translate("profile_saved"), "success")
            return redirect(url_for("auth.profile"))
        except ServiceError as e:
            flash(error_message(e), "error")
    return render_template("auth/profile.html")


# ------------------------------------------------------------ forgotten password
@bp.route("/forgot", methods=["GET", "POST"])
def forgot():
    email, sent, demo = "", False, None
    if request.method == "POST":
        email = (request.form.get("email") or "").strip()
        try:
            user, token = request_password_reset(get_db(), email)
            if user:
                link = url_for("auth.reset", token=token, _external=True)
                body = translate("mail_reset_body", name=user["full_name"], link=link, minutes=RESET_MINUTES)
                if mail_enabled(current_app.config):
                    send_mail(current_app.config, user["email"], translate("mail_reset_subject"), body)
                else:   # demo mode: show the e-mail that would have been sent
                    demo = {"to": user["email"], "subject": translate("mail_reset_subject"), "body": body, "link": link}
            sent = True   # same message whether the e-mail exists or not
        except ServiceError as e:
            flash(error_message(e), "error")
        except OSError:
            current_app.logger.exception("reset e-mail could not be sent")
            flash(translate("err_mail_failed"), "error")
    return render_template("auth/forgot.html", email=email, sent=sent, demo=demo, minutes=RESET_MINUTES)


@bp.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    db = get_db()
    user = user_for_reset_token(db, token)
    if not user:
        flash(translate("err_reset_invalid"), "error")
        return redirect(url_for("auth.forgot"))
    if request.method == "POST":
        try:
            reset_password(db, token, request.form.get("new_password"), request.form.get("confirm_password"))
            flash(translate("reset_done"), "success")
            return redirect(url_for("auth.login"))
        except ServiceError as e:
            flash(error_message(e), "error")
    return render_template("auth/reset.html", user=user)

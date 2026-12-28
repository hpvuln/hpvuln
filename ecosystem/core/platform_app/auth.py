import hashlib
import re
import time
from collections import defaultdict, deque

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .config import ROLE_LABELS, utc_now
from .db import (
    EMAIL_RE,
    PHONE_RE,
    USERNAME_RE,
    audit,
    create_user_session,
    current_user,
    get_db,
    login_required,
    new_uid,
    notify,
    require_csrf,
    safe_next_url,
    save_validated_upload,
    validate_password_policy,
)
from .otp import create_otp_challenge, generate_totp_secret, totp_uri, verify_otp_challenge, verify_totp

bp = Blueprint("auth", __name__)

_LOGIN_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_LOGIN_LIMIT = 10
_LOGIN_WINDOW_SEC = 60.0


def _login_rate_ok(key: str) -> bool:
    now = time.monotonic()
    q = _LOGIN_BUCKETS[key]
    while q and (now - q[0]) > _LOGIN_WINDOW_SEC:
        q.popleft()
    if len(q) >= _LOGIN_LIMIT:
        return False
    q.append(now)
    return True


def _render_auth(template: str, **ctx):
    return render_template(template, **ctx)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("business.dashboard"))
    if request.method == "POST":
        require_csrf()
        full_name = (request.form.get("full_name") or "").strip()
        username = (request.form.get("username") or "").strip().lower()
        email = (request.form.get("email") or "").strip().lower()
        phone = (request.form.get("phone") or "").strip()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        if not full_name or len(full_name) < 2 or len(full_name) > 80:
            flash("Please enter your full name (2–80 characters).", "error")
            return _render_auth("auth/register.html")
        if not USERNAME_RE.match(username):
            flash("Username must be 3–32 characters (letters, numbers, dot, underscore, hyphen).", "error")
            return _render_auth("auth/register.html")
        if not EMAIL_RE.match(email):
            flash("Please enter a valid email address.", "error")
            return _render_auth("auth/register.html")
        if phone and not PHONE_RE.match(phone):
            flash("Please enter a valid mobile number.", "error")
            return _render_auth("auth/register.html")
        pw_err = validate_password_policy(password)
        if pw_err:
            flash(pw_err, "error")
            return _render_auth("auth/register.html")
        if password != confirm:
            flash("Passwords do not match.", "error")
            return _render_auth("auth/register.html")

        db = get_db()
        if db.execute("SELECT 1 FROM users WHERE email = ? OR username = ?", (email, username)).fetchone():
            flash("An account with that email or username already exists.", "error")
            return _render_auth("auth/register.html")

        org = db.execute("SELECT id FROM organizations ORDER BY id ASC LIMIT 1").fetchone()
        uid = new_uid("usr")
        cur = db.execute(
            """
            INSERT INTO users (
                user_uid, username, email, phone, full_name, password_hash, role, org_id,
                wallet_cents, loyalty_points, is_active, is_suspended, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'customer', ?, 0, 100, 1, 0, ?)
            """,
            (uid, username, email, phone or None, full_name, generate_password_hash(password), org["id"] if org else None, utc_now()),
        )
        new_id = cur.lastrowid
        db.execute("INSERT OR IGNORE INTO notification_prefs (user_id) VALUES (?)", (new_id,))
        notify(db, new_id, "account", "Welcome to HP-Enterprise", "Your account is active with 100 welcome loyalty points. Complete verification and profile setup to unlock all workflows.", "/account")
        audit(db, new_id, "user_registered", "auth", f"Registered {uid}")
        user_row = db.execute("SELECT * FROM users WHERE id = ?", (new_id,)).fetchone()
        create_user_session(db, user_row)
        ch_uid, _, mode = create_otp_challenge(db, new_id, "email", "email_verify", email)
        db.commit()
        if ch_uid:
            session["pending_email_otp"] = ch_uid
            flash(f"Account created! Verify your email to complete onboarding (delivery: {mode}).", "success")
            return redirect(url_for("auth.verify_email"))
        flash("Account created successfully.", "success")
        return redirect(url_for("business.dashboard"))

    return _render_auth("auth/register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("business.dashboard"))
    next_url = safe_next_url(request.values.get("next"), "/dashboard")
    if request.method == "POST":
        require_csrf()
        rate_key = (request.remote_addr or "local").strip()
        if not _login_rate_ok(rate_key):
            flash("Too many sign-in attempts. Please wait a minute and try again.", "error")
            return _render_auth("auth/login.html", next_url=next_url), 429

        identifier = (request.form.get("identifier") or "").strip().lower()
        password = request.form.get("password") or ""
        if not identifier or not password:
            flash("Enter your email or username and password.", "error")
            return _render_auth("auth/login.html", next_url=next_url)

        db = get_db()
        row = db.execute(
            "SELECT * FROM users WHERE email = ? OR username = ?",
            (identifier, identifier),
        ).fetchone()
        if not row or not check_password_hash(row["password_hash"], password):
            audit(db, row["id"] if row else None, "login_failed", "auth", f"Failed sign-in attempt for {identifier[:64]}")
            db.commit()
            flash("Invalid credentials. Please check your details and try again.", "error")
            return _render_auth("auth/login.html", next_url=next_url)

        if not row["is_active"] or row["is_suspended"]:
            flash("This account is currently suspended or inactive. Contact Support for recovery.", "error")
            return _render_auth("auth/login.html", next_url=next_url)

        if row["mfa_enabled"] and row["mfa_secret"]:
            session.clear()
            session["mfa_pending_user_id"] = row["id"]
            session["mfa_next_url"] = next_url
            return redirect(url_for("auth.mfa_verify"))

        create_user_session(db, row)
        audit(db, row["id"], "login_success", "auth", f"Signed in as {row['user_uid']}")
        db.commit()
        flash(f"Welcome back, {row['full_name']}.", "success")
        return redirect(next_url)

    return _render_auth("auth/login.html", next_url=next_url)


@bp.route("/mfa", methods=["GET", "POST"])
def mfa_verify():
    pending_uid = session.get("mfa_pending_user_id")
    if not pending_uid:
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        require_csrf()
        code = (request.form.get("code") or "").strip()
        db = get_db()
        row = db.execute("SELECT * FROM users WHERE id = ?", (pending_uid,)).fetchone()
        if not row or not verify_totp(row["mfa_secret"], code):
            flash("Invalid authenticator code. Please try again.", "error")
            return _render_auth("auth/mfa.html")
        dest = safe_next_url(session.pop("mfa_next_url", "/dashboard"))
        create_user_session(db, row)
        audit(db, row["id"], "mfa_verified", "auth", f"MFA sign-in for {row['user_uid']}")
        db.commit()
        flash(f"Signed in with authenticator verification, {row['full_name']}.", "success")
        return redirect(dest)
    return _render_auth("auth/mfa.html")


@bp.route("/logout", methods=["POST"])
def logout():
    require_csrf()
    sess_token = session.get("session_token")
    uid = session.get("user_id")
    if sess_token and uid:
        db = get_db()
        s_hash = hashlib.sha256(sess_token.encode("utf-8")).hexdigest()
        db.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ? AND token_hash = ?", (uid, s_hash))
        audit(db, uid, "logout", "auth", "User signed out")
        db.commit()
    session.clear()
    flash("You have been signed out.", "info")
    return redirect("/")


@bp.route("/verify-email", methods=["GET", "POST"])
@login_required
def verify_email():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "verify"
        if action == "send":
            ch_uid, err, mode = create_otp_challenge(db, user["id"], "email", "email_verify", user["email"])
            db.commit()
            if err:
                flash(err, "error")
            else:
                session["pending_email_otp"] = ch_uid
                flash(f"Email verification code issued ({mode} mode).", "success")
            return redirect(url_for("auth.verify_email"))

        code = (request.form.get("code") or "").strip()
        ch_uid = session.get("pending_email_otp") or (request.form.get("challenge_uid") or "").strip()
        ok, err, _ = verify_otp_challenge(db, ch_uid, code, "email_verify", user_id=user["id"])
        if not ok:
            db.commit()
            flash(err, "error")
            return redirect(url_for("auth.verify_email"))
        db.execute("UPDATE users SET email_verified = 1 WHERE id = ?", (user["id"],))
        session.pop("pending_email_otp", None)
        notify(db, user["id"], "account", "Email Verified", "Your email address has been verified.", "/account")
        db.commit()
        flash("Email address verified successfully.", "success")
        return redirect(url_for("auth.account"))

    return _render_auth(
        "auth/verify.html",
        kind="email",
        destination=user["email"],
        verified=bool(user["email_verified"]),
        challenge_uid=session.get("pending_email_otp", ""),
    )


@bp.route("/verify-mobile", methods=["GET", "POST"])
@login_required
def verify_mobile():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "verify"
        if action == "send":
            if not user["phone"]:
                flash("Add a mobile number in your Account settings first.", "error")
                return redirect(url_for("auth.account"))
            ch_uid, err, mode = create_otp_challenge(db, user["id"], "sms", "phone_verify", user["phone"])
            db.commit()
            if err:
                flash(err, "error")
            else:
                session["pending_sms_otp"] = ch_uid
                flash(f"Mobile verification code issued ({mode} mode).", "success")
            return redirect(url_for("auth.verify_mobile"))

        code = (request.form.get("code") or "").strip()
        ch_uid = session.get("pending_sms_otp") or (request.form.get("challenge_uid") or "").strip()
        ok, err, _ = verify_otp_challenge(db, ch_uid, code, "phone_verify", user_id=user["id"])
        if not ok:
            db.commit()
            flash(err, "error")
            return redirect(url_for("auth.verify_mobile"))
        db.execute("UPDATE users SET phone_verified = 1 WHERE id = ?", (user["id"],))
        session.pop("pending_sms_otp", None)
        notify(db, user["id"], "account", "Mobile Verified", "Your mobile number has been verified.", "/account")
        db.commit()
        flash("Mobile number verified successfully.", "success")
        return redirect(url_for("auth.account"))

    return _render_auth(
        "auth/verify.html",
        kind="mobile",
        destination=user["phone"] or "Not set",
        verified=bool(user["phone_verified"]),
        challenge_uid=session.get("pending_sms_otp", ""),
    )


@bp.route("/otp-login", methods=["GET", "POST"])
def otp_login():
    if current_user():
        return redirect(url_for("business.dashboard"))
    if request.method == "POST":
        require_csrf()
        db = get_db()
        action = request.form.get("action") or "send"
        if action == "send":
            email = (request.form.get("email") or "").strip().lower()
            user_row = db.execute("SELECT id, email, is_active, is_suspended FROM users WHERE email = ?", (email,)).fetchone()
            if user_row and user_row["is_active"] and not user_row["is_suspended"]:
                ch_uid, err, _ = create_otp_challenge(db, user_row["id"], "email", "otp_login", email)
                db.commit()
                if not err and ch_uid:
                    session["pending_login_otp"] = ch_uid
            # Uniform message prevents account enumeration
            flash("If an active account matches that email, a one-time sign-in code has been issued.", "info")
            return redirect(url_for("auth.otp_login"))

        code = (request.form.get("code") or "").strip()
        ch_uid = session.get("pending_login_otp") or ""
        ok, err, uid = verify_otp_challenge(db, ch_uid, code, "otp_login")
        if not ok or not uid:
            db.commit()
            flash(err or "Invalid or expired verification code.", "error")
            return redirect(url_for("auth.otp_login"))
        user_row = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        if not user_row or not user_row["is_active"] or user_row["is_suspended"]:
            flash("Account is unavailable.", "error")
            return redirect(url_for("auth.login"))
        session.pop("pending_login_otp", None)
        create_user_session(db, user_row)
        audit(db, uid, "otp_login_success", "auth", f"Signed in via OTP for {user_row['user_uid']}")
        db.commit()
        flash(f"Signed in as {user_row['full_name']}.", "success")
        return redirect(url_for("business.dashboard"))

    return _render_auth("auth/otp_login.html", challenge_active=bool(session.get("pending_login_otp")))


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        require_csrf()
        email = (request.form.get("email") or "").strip().lower()
        db = get_db()
        row = db.execute("SELECT id, email FROM users WHERE email = ? AND is_active = 1", (email,)).fetchone()
        if row:
            ch_uid, err, _ = create_otp_challenge(db, row["id"], "email", "password_reset", email)
            db.commit()
            if not err and ch_uid:
                session["pending_reset_otp"] = ch_uid
        flash("If that email belongs to an active account, a password reset code has been dispatched.", "info")
        return redirect(url_for("auth.reset_password"))
    return _render_auth("auth/forgot_password.html")


@bp.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "POST":
        require_csrf()
        code = (request.form.get("code") or "").strip()
        new_pw = request.form.get("new_password") or ""
        confirm = request.form.get("confirm_password") or ""
        pw_err = validate_password_policy(new_pw)
        if pw_err:
            flash(pw_err, "error")
            return _render_auth("auth/reset_password.html")
        if new_pw != confirm:
            flash("Passwords do not match.", "error")
            return _render_auth("auth/reset_password.html")

        db = get_db()
        ch_uid = session.get("pending_reset_otp") or ""
        ok, err, uid = verify_otp_challenge(db, ch_uid, code, "password_reset")
        if not ok or not uid:
            db.commit()
            flash(err or "Invalid or expired reset session.", "error")
            return _render_auth("auth/reset_password.html")
        db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (generate_password_hash(new_pw), uid))
        db.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (uid,))
        session.pop("pending_reset_otp", None)
        audit(db, uid, "password_reset", "auth", "Password reset and sessions revoked")
        db.commit()
        flash("Password updated. Please sign in with your new password.", "success")
        return redirect(url_for("auth.login"))
    return _render_auth("auth/reset_password.html")


@bp.route("/account", methods=["GET", "POST"])
@login_required
def account():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        full_name = (request.form.get("full_name") or "").strip()
        if not full_name or len(full_name) < 2 or len(full_name) > 80:
            flash("Full name must be between 2 and 80 characters.", "error")
            return redirect(url_for("auth.account"))
        db.execute("UPDATE users SET full_name = ? WHERE id = ?", (full_name, user["id"]))
        audit(db, user["id"], "profile_updated", "account", "Updated display name")
        db.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("auth.account"))

    addresses = db.execute("SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, id DESC", (user["id"],)).fetchall()
    sessions = db.execute(
        "SELECT session_uid, user_agent, ip_address, created_at, last_seen FROM user_sessions WHERE user_id = ? AND revoked = 0 ORDER BY last_seen DESC",
        (user["id"],),
    ).fetchall()
    org = db.execute("SELECT name, industry, plan_code FROM organizations WHERE id = ?", (user["org_id"],)).fetchone() if user["org_id"] else None
    pending_mfa = session.get("pending_mfa_secret")
    mfa_link = totp_uri(pending_mfa, user["email"]) if pending_mfa else ""
    cur_hash = hashlib.sha256((session.get("session_token") or "").encode("utf-8")).hexdigest()
    cur_row = db.execute("SELECT session_uid FROM user_sessions WHERE token_hash = ?", (cur_hash,)).fetchone()
    return _render_auth(
        "auth/account.html",
        addresses=addresses,
        sessions=sessions,
        current_session_uid=cur_row["session_uid"] if cur_row else "",
        org=org,
        role_label=ROLE_LABELS.get(user["role"], user["role"]),
        pending_mfa=pending_mfa or "",
        mfa_link=mfa_link,
    )


@bp.route("/account/avatar", methods=["POST"])
@login_required
def upload_avatar():
    require_csrf()
    user = current_user()
    doc_uid, err = save_validated_upload(request.files.get("avatar"), user["id"], "avatar")
    if err:
        flash(err, "error")
        return redirect(url_for("auth.account"))
    db = get_db()
    db.execute("UPDATE users SET avatar_upload_uid = ? WHERE id = ?", (doc_uid, user["id"]))
    db.commit()
    flash("Profile picture updated.", "success")
    return redirect(url_for("auth.account"))


@bp.route("/account/email", methods=["POST"])
@login_required
def change_email():
    require_csrf()
    user = current_user()
    new_email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("current_password") or ""
    if not EMAIL_RE.match(new_email):
        flash("Please enter a valid email address.", "error")
        return redirect(url_for("auth.account"))
    db = get_db()
    row = db.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
    if not check_password_hash(row["password_hash"], password):
        flash("Current password is incorrect.", "error")
        return redirect(url_for("auth.account"))
    if db.execute("SELECT 1 FROM users WHERE email = ? AND id != ?", (new_email, user["id"])).fetchone():
        flash("That email address is already registered to another account.", "error")
        return redirect(url_for("auth.account"))
    db.execute("UPDATE users SET email = ?, email_verified = 0 WHERE id = ?", (new_email, user["id"]))
    audit(db, user["id"], "email_changed", "account", "Changed primary email address")
    db.commit()
    flash("Email updated. Please verify your new email address.", "success")
    return redirect(url_for("auth.verify_email"))


@bp.route("/account/phone", methods=["POST"])
@login_required
def change_phone():
    require_csrf()
    user = current_user()
    new_phone = (request.form.get("phone") or "").strip()
    if not PHONE_RE.match(new_phone):
        flash("Please enter a valid mobile number.", "error")
        return redirect(url_for("auth.account"))
    db = get_db()
    db.execute("UPDATE users SET phone = ?, phone_verified = 0 WHERE id = ?", (new_phone, user["id"]))
    audit(db, user["id"], "phone_changed", "account", "Updated mobile number")
    db.commit()
    flash("Mobile number updated. Verify it via SMS OTP anytime.", "success")
    return redirect(url_for("auth.account"))


@bp.route("/account/password", methods=["GET", "POST"])
@login_required
def change_password():
    user = current_user()
    if request.method == "POST":
        require_csrf()
        current_pw = request.form.get("current_password") or ""
        new_pw = request.form.get("new_password") or ""
        confirm_pw = request.form.get("confirm_password") or ""
        db = get_db()
        row = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
        if not check_password_hash(row["password_hash"], current_pw):
            flash("Current password is incorrect.", "error")
            return _render_auth("auth/change_password.html")
        pw_err = validate_password_policy(new_pw)
        if pw_err:
            flash(pw_err, "error")
            return _render_auth("auth/change_password.html")
        if new_pw != confirm_pw:
            flash("New passwords do not match.", "error")
            return _render_auth("auth/change_password.html")
        if new_pw == current_pw:
            flash("New password must differ from your current password.", "error")
            return _render_auth("auth/change_password.html")
        db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (generate_password_hash(new_pw), user["id"]))
        db.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (user["id"],))
        create_user_session(db, row)
        notify(db, user["id"], "account", "Password Changed", "Your password was updated and all prior sessions were revoked.", "/account")
        audit(db, user["id"], "password_changed", "account", "Changed password and rotated session")
        db.commit()
        flash("Password changed successfully. Active sessions have been refreshed.", "success")
        return redirect(url_for("auth.account"))
    return _render_auth("auth/change_password.html")


@bp.route("/account/addresses", methods=["POST"])
@login_required
def manage_address():
    require_csrf()
    user = current_user()
    db = get_db()
    action = request.form.get("action") or "add"
    if action == "delete":
        addr_uid = (request.form.get("addr_uid") or "").strip()
        db.execute("DELETE FROM addresses WHERE addr_uid = ? AND user_id = ?", (addr_uid, user["id"]))
        db.commit()
        flash("Address removed.", "info")
        return redirect(url_for("auth.account"))

    label = (request.form.get("label") or "Home").strip()[:30]
    recipient = (request.form.get("recipient") or user["full_name"]).strip()[:80]
    street = (request.form.get("street") or "").strip()[:160]
    city = (request.form.get("city") or "").strip()[:64]
    postal = (request.form.get("postal") or "").strip()[:20]
    country = (request.form.get("country") or "India").strip()[:48]
    if not street or not city or not postal:
        flash("Street, city, and postal code are required.", "error")
        return redirect(url_for("auth.account"))
    is_def = 1 if request.form.get("is_default") == "1" else 0
    if is_def:
        db.execute("UPDATE addresses SET is_default = 0 WHERE user_id = ?", (user["id"],))
    db.execute(
        """
        INSERT INTO addresses (addr_uid, user_id, label, recipient, street, city, postal, country, is_default, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (new_uid("adr"), user["id"], label, recipient, street, city, postal, country, is_def, utc_now()),
    )
    db.commit()
    flash("Shipping address saved.", "success")
    return redirect(url_for("auth.account"))


@bp.route("/account/sessions/<session_uid>/revoke", methods=["POST"])
@login_required
def revoke_session(session_uid: str):
    require_csrf()
    user = current_user()
    db = get_db()
    db.execute("UPDATE user_sessions SET revoked = 1 WHERE session_uid = ? AND user_id = ?", (session_uid, user["id"]))
    audit(db, user["id"], "session_revoked", "account", f"Revoked session {session_uid}")
    db.commit()
    flash("Session revoked.", "info")
    return redirect(url_for("auth.account"))


@bp.route("/account/mfa", methods=["POST"])
@login_required
def manage_mfa():
    require_csrf()
    user = current_user()
    db = get_db()
    action = request.form.get("action") or "start"
    if action == "start":
        session["pending_mfa_secret"] = generate_totp_secret()
        flash("Scan or enter the authenticator key below, then submit a 6-digit code to activate MFA.", "info")
    elif action == "confirm":
        pending = session.get("pending_mfa_secret")
        code = (request.form.get("code") or "").strip()
        if not pending or not verify_totp(pending, code):
            flash("Invalid 6-digit authenticator code. MFA was not enabled.", "error")
        else:
            db.execute("UPDATE users SET mfa_enabled = 1, mfa_secret = ? WHERE id = ?", (pending, user["id"]))
            session.pop("pending_mfa_secret", None)
            audit(db, user["id"], "mfa_enabled", "account", "Activated TOTP MFA")
            db.commit()
            flash("Two-factor authentication is now enabled.", "success")
    elif action == "disable":
        pw = request.form.get("current_password") or ""
        row = db.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
        if not check_password_hash(row["password_hash"], pw):
            flash("Current password required to disable MFA.", "error")
        else:
            db.execute("UPDATE users SET mfa_enabled = 0, mfa_secret = NULL WHERE id = ?", (user["id"],))
            audit(db, user["id"], "mfa_disabled", "account", "Disabled TOTP MFA")
            db.commit()
            flash("Two-factor authentication disabled.", "info")
    return redirect(url_for("auth.account"))


@bp.route("/account/deactivate", methods=["POST"])
@login_required
def deactivate_account():
    require_csrf()
    user = current_user()
    pw = request.form.get("current_password") or ""
    mode = request.form.get("mode") or "suspend"
    db = get_db()
    row = db.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
    if not check_password_hash(row["password_hash"], pw):
        flash("Current password is required to confirm this action.", "error")
        return redirect(url_for("auth.account"))
    if mode == "delete":
        db.execute("UPDATE users SET is_active = 0, is_suspended = 1 WHERE id = ?", (user["id"],))
        audit(db, user["id"], "account_deleted", "account", "User deactivated account")
    else:
        db.execute("UPDATE users SET is_suspended = 1 WHERE id = ?", (user["id"],))
        audit(db, user["id"], "account_suspended", "account", "User paused account")
    db.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (user["id"],))
    db.commit()
    session.clear()
    flash("Your account has been deactivated. Contact Support to recover it anytime.", "info")
    return redirect("/")

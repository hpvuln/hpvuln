import os
from datetime import timedelta

from flask import Flask, jsonify, render_template, request

from .admin import bp as admin_bp
from .api import bp as api_bp
from .auth import bp as auth_bp
from .business import bp as business_bp
from .config import (
    ALLOWED_ORIGINS,
    ASSET_VERSION,
    CANONICAL_ORIGIN,
    MAX_UPLOAD_BYTES,
    ROLE_LABELS,
    SUBSCRIPTION_PLANS,
    format_money,
    has_permission,
    load_secret_key,
)
from .db import close_db, csrf_token, current_user, get_db, init_db
from .finance import bp as finance_bp
from .marketplace import bp as market_bp
from .operations import bp as ops_bp


def register_platform(app: Flask) -> None:
    app.secret_key = load_secret_key()
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + 256 * 1024
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "").strip() == "1"
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)

    app.teardown_appcontext(close_db)
    app.jinja_env.filters["money"] = format_money

    # Initialize normalized database & seed data idempotently
    init_db()

    @app.after_request
    def _security_headers(response):
        # Note: Do NOT overwrite Server or X-HP-Server-Stamp set by _hp_rotating_stamp.
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data:; "
            "connect-src 'self'; "
            "object-src 'none'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "frame-ancestors 'none'",
        )
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        if request.is_secure or request.headers.get("X-Forwarded-Proto") == "https":
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

        # Strict explicit CORS allowlist only
        origin = (request.headers.get("Origin") or "").rstrip("/")
        if origin and origin in ALLOWED_ORIGINS:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-CSRF-Token"
        return response

    @app.context_processor
    def _inject_globals():
        user = current_user()
        cart_count = 0
        wish_count = 0
        unread_notifs = 0
        if user:
            db = get_db()
            cart_count = db.execute("SELECT COALESCE(SUM(qty), 0) FROM carts WHERE user_id = ?", (user["id"],)).fetchone()[0]
            wish_count = db.execute("SELECT COUNT(*) FROM wishlists WHERE user_id = ?", (user["id"],)).fetchone()[0]
            unread_notifs = db.execute("SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0", (user["id"],)).fetchone()[0]
        canonical_url = f"{CANONICAL_ORIGIN}{request.path}"
        return {
            "asset_v": ASSET_VERSION,
            "canonical_url": canonical_url,
            "og_image_url": f"{CANONICAL_ORIGIN}/og-image.png",
            "csrf_token": csrf_token(),
            "current_user": user,
            "can": lambda perm: has_permission(user["role"] if user else "guest", perm),
            "role_labels": ROLE_LABELS,
            "cart_count": cart_count,
            "wish_count": wish_count,
            "unread_notifs": unread_notifs,
            "sub_plans": SUBSCRIPTION_PLANS,
        }

    # Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(market_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(business_bp)
    app.register_blueprint(ops_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)

    def _err_response(code: int, title: str, message: str):
        if request.path.startswith("/api/"):
            return jsonify({"error": title, "detail": message}), code
        return render_template("error.html", code=code, title=title, message=message), code

    @app.errorhandler(400)
    def _bad_req(e):
        return _err_response(400, "Bad Request", getattr(e, "description", "The request could not be processed."))

    @app.errorhandler(403)
    def _forbidden(e):
        return _err_response(403, "Access Denied", getattr(e, "description", "You do not have permission to view this page."))

    @app.errorhandler(404)
    def _not_found(_e):
        return _err_response(404, "Page Not Found", "The requested page or resource could not be found.")

    @app.errorhandler(413)
    def _too_large(_e):
        return _err_response(413, "File Too Large", "Uploaded files must be 5 MB or smaller.")

    @app.errorhandler(429)
    def _too_many(_e):
        return _err_response(429, "Too Many Requests", "Please slow down and try again shortly.")

    @app.errorhandler(500)
    def _server_err(_e):
        return _err_response(500, "Internal Server Error", "An unexpected error occurred while processing your request.")

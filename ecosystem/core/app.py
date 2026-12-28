from flask import Flask, render_template, request, send_from_directory
import hashlib
import hashlib as _hp_hashlib
import hmac as _hp_hmac
import json
import os
import os as _hp_os
import secrets as _hp_secrets
import time as _hp_time

from platform_app import register_platform
from platform_app.config import CANONICAL_ORIGIN, STATIC_DIR
from platform_app.db import get_db

app = Flask(__name__, template_folder="templates", static_folder="static")


@app.after_request
def _hp_rotating_stamp(response):
    _secret = _hp_os.environ.get("HPVULN_PROOF_SECRET", "").strip()
    if not _secret:
        return response
    from flask import request as _hp_request, session as _hp_session
    _tag = (_hp_os.environ.get("HP_SERVER_BANNER") or "nginx/1.2").strip() or "nginx/1.2"
    try:
        _sess_uid = _hp_session.get("user_id") or _hp_session.get("userId") or ""
    except Exception:
        _sess_uid = ""
    _uid = "anonymous"
    for _cand in (
        _hp_request.headers.get("X-HP-User-Id"),
        _hp_request.cookies.get("hp_user_id"),
        _sess_uid,
        _hp_request.args.get("hunter"),
    ):
        _s = str(_cand if _cand is not None else "").strip()
        if _s:
            _uid = _s
            break
    _raw_path = (_hp_request.path or "/").strip().split("?")[0].split("#")[0].rstrip("/")
    _path = (_raw_path if _raw_path.startswith("/") else "/" + _raw_path).lower() or "/"
    _nonce = _hp_secrets.token_hex(3).upper()
    _ts_hex = f"{int(_hp_time.time()):08X}"
    _canon = f"{_uid}|{_hp_request.method.strip().upper()}|{_path}|{response.status_code}|{_tag.lower()}|{_nonce}|{_ts_hex}"
    _sig = _hp_hmac.new(_secret.encode("utf-8"), _canon.encode("utf-8"), _hp_hashlib.sha256).hexdigest()[:12].upper()
    _token = f"HP-{_nonce}-{_ts_hex}-{_sig}"
    response.headers["Server"] = f"{_tag} ({_token})" if _tag else _token
    response.headers["X-HP-Server-Stamp"] = _token
    _expose = [p.strip() for p in response.headers.get("Access-Control-Expose-Headers", "").split(",") if p.strip()]
    _expose_low = {p.lower() for p in _expose}
    if "x-hp-server-stamp" not in _expose_low:
        _expose.append("X-HP-Server-Stamp")
    if "server" not in _expose_low:
        _expose.append("Server")
    response.headers["Access-Control-Expose-Headers"] = ", ".join(_expose)
    return response


# Register unified enterprise platform (security headers run before _hp_rotating_stamp)
register_platform(app)


def build_json_ld():
    graph = [
        {
            "@type": "Organization",
            "@id": f"{CANONICAL_ORIGIN}/#organization",
            "name": "HPVuln Technologies",
            "url": f"{CANONICAL_ORIGIN}/",
            "email": "support@hpvuln.in",
        },
        {
            "@type": "WebSite",
            "@id": f"{CANONICAL_ORIGIN}/#website",
            "url": f"{CANONICAL_ORIGIN}/",
            "name": "HPVuln",
            "description": "Unified enterprise platform combining marketplace commerce, digital wallet, subscriptions, CRM, ERP, documents, support, AI assistant, and REST/GraphQL APIs.",
            "publisher": {"@id": f"{CANONICAL_ORIGIN}/#organization"},
            "inLanguage": "en-IN",
        },
    ]
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, separators=(",", ":"))


# ── Static Root SEO & Icon Endpoints ─────────────────────────────────────────
@app.route("/robots.txt")
def robots_txt():
    return send_from_directory(STATIC_DIR, "robots.txt", mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap_xml():
    return send_from_directory(STATIC_DIR, "sitemap.xml", mimetype="application/xml")


@app.route("/manifest.webmanifest")
def manifest_webmanifest():
    return send_from_directory(STATIC_DIR, "manifest.webmanifest", mimetype="application/manifest+json")


@app.route("/favicon.ico")
def favicon_ico():
    return send_from_directory(STATIC_DIR, "favicon.ico", mimetype="image/x-icon")


@app.route("/apple-touch-icon.png")
def apple_touch_icon():
    return send_from_directory(STATIC_DIR, "apple-touch-icon.png", mimetype="image/png")


@app.route("/icon-192.png")
def icon_192():
    return send_from_directory(STATIC_DIR, "icon-192.png", mimetype="image/png")


@app.route("/icon-512.png")
def icon_512():
    return send_from_directory(STATIC_DIR, "icon-512.png", mimetype="image/png")


@app.route("/og-image.png")
def og_image():
    return send_from_directory(STATIC_DIR, "og-image.png", mimetype="image/png")


@app.before_request
def handle_subdomains():
    if request.path in (
        "/health", "/robots.txt", "/sitemap.xml", "/manifest.webmanifest",
        "/favicon.ico", "/apple-touch-icon.png", "/icon-192.png", "/icon-512.png", "/og-image.png",
    ) or request.path.startswith("/static/"):
        return

    host = request.headers.get("Host", "")
    host_only = host.split(":")[0].strip().lower()

    if (
        not host_only
        or host_only.startswith("localhost")
        or host_only.startswith("127.0.0.1")
        or host_only.startswith("core")
        or host_only.count(".") == 0
        or host_only[0].isdigit()
        or host_only.endswith(".onrender.com")
        or host_only in ("hpvuln.in", "www.hpvuln.in")
    ):
        return

    parts = host_only.split(".")
    if len(parts) > 1:
        subdomain = parts[0].lower()
        if subdomain == "www":
            return

        h = int(hashlib.md5(subdomain.encode()).hexdigest(), 16)
        categories = ["vpn", "dev", "staging", "admin", "git", "metrics", "mail", "sso", "docs", "legacy"]
        cat = categories[h % len(categories)]
        if subdomain == "vpn":
            cat = "vpn"
        elif subdomain == "dev":
            cat = "dev"
        elif subdomain == "admin":
            cat = "admin"
        elif subdomain in ("grafana", "metrics"):
            cat = "metrics"

        if cat == "vpn":
            return (
                """<html><head><title>Secure Global Protect</title>
                <style>body{font-family:-apple-system,sans-serif;background:#000;color:#fff;display:flex;justify-content:center;align-items:center;height:100vh;margin:0}.card{background:#111;padding:3rem;border-radius:8px;border-top:4px solid #3b82f6;width:350px;text-align:center;}</style></head>
                <body><div class="card"><img src="/static/images/logo.png?v=3" style="height:40px;margin-bottom:1rem;"><h3>VPN Gateway</h3><p style="color:#9ca3af;">Sign in via central portal.</p></div></body></html>""",
                401,
            )
        if cat in ("admin", "legacy"):
            return (
                "<html><head><title>Admin Console</title><style>body{font-family:monospace;background:#0a0a0a;color:#0f0;padding:2rem;}</style></head><body><h1>SYSTEM MANAGEMENT INTERFACE</h1><p>SSO token required.</p></body></html>",
                403,
            )
        if cat == "metrics":
            return (
                "<html><head><title>Observability</title></head><body style='font-family:sans-serif;background:#181b1f;color:#c8c9ca;padding:2rem;'><h2>Access Denied</h2></body></html>",
                403,
            )
        if cat in ("dev", "staging"):
            return (
                "<html><head><title>Maintenance</title></head><body style='font-family:system-ui;padding:3rem;text-align:center;'><h1>Environment Paused</h1></body></html>",
                503,
            )
        return (
            "<html><head><title>Not Found</title></head><body style='font-family:sans-serif;padding:50px;'><h2>404 - Not Found</h2></body></html>",
            404,
        )


@app.route("/")
def home():
    db = get_db()
    featured_products = db.execute(
        "SELECT slug, name, category, price_cents, image, badge, description FROM products WHERE approval_status = 'approved' ORDER BY (CASE WHEN badge IS NOT NULL THEN 0 ELSE 1 END), id ASC LIMIT 6"
    ).fetchall()
    product_count = db.execute("SELECT COUNT(*) FROM products WHERE approval_status = 'approved'").fetchone()[0]
    return render_template(
        "home.html",
        featured_products=featured_products,
        product_count=product_count,
        json_ld=build_json_ld(),
    )


@app.route("/health")
def health():
    return "OK", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "80")))

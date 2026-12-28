import hashlib as _hp_hashlib
import hmac
import hmac as _hp_hmac
import json
import mimetypes
import os
import os as _hp_os
import re
import secrets
import secrets as _hp_secrets
import sqlite3
import threading
import time
import time as _hp_time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

# ── Paths & App Configuration ────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("SHOP_DATA_DIR", "/data")
if not os.path.isdir(DATA_DIR) or not os.access(DATA_DIR, os.W_OK):
    DATA_DIR = os.path.join(BASE_DIR, "_local_data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(DATA_DIR, "shop.db"))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join(DATA_DIR, "shop_uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_ORIGINS = frozenset(
    o.strip().rstrip("/")
    for o in os.environ.get("ALLOWED_ORIGINS", "").split(",")
    if o.strip()
)
ASSET_VERSION = "20261228b"
PORTAL_URL = os.environ.get("PORTAL_URL", "https://hpvuln-core.onrender.com").strip().rstrip("/")
TAX_RATE = 0.18
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

IMAGE_EXTS = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
RECEIPT_EXTS = {**IMAGE_EXTS, ".pdf": "application/pdf"}

SUBSCRIPTION_PLANS = {
    "basic": {
        "code": "basic",
        "name": "Basic Guard",
        "monthly_cents": 1900,
        "annual_cents": 18240,  # 20% discount
        "tagline": "Extended hardware warranty & firmware updates for individual owners.",
        "features": [
            "2-year extended hardware warranty",
            "Priority security firmware notifications",
            "Standard 48-hour email support",
            "Member-only accessory bundles",
        ],
    },
    "pro": {
        "code": "pro",
        "name": "Pro Defender",
        "monthly_cents": 4900,
        "annual_cents": 47040,
        "tagline": "Built for engineers, studios, and growing technical teams.",
        "features": [
            "3-year hardware replacement guarantee",
            "Free express insured shipping worldwide",
            "Dedicated 12-hour engineering support",
            "10% recurring store discount on gear",
            "Annual calibration voucher",
        ],
        "recommended": True,
    },
    "team": {
        "code": "team",
        "name": "Team Shield",
        "monthly_cents": 14900,
        "annual_cents": 143040,
        "tagline": "Fleet management, consolidated invoicing & volume procurement.",
        "features": [
            "Coverage for up to 15 team seats",
            "Consolidated corporate GST/VAT invoicing",
            "Dedicated account & RMA coordinator",
            "15% volume pricing across all hardware",
            "Quarterly hardware lifecycle review",
        ],
    },
}

VALID_ORDER_STATUSES = ("paid", "processing", "shipped", "delivered", "refunded")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9._-]{3,32}$")
UPI_RE = re.compile(r"^[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9.-]{2,32}$")


def _load_secret_key() -> str:
    env_key = os.environ.get("SHOP_SECRET_KEY", "").strip()
    if len(env_key) >= 32:
        return env_key
    key_file = os.path.join(DATA_DIR, ".shop_secret_key")
    if os.path.exists(key_file):
        with open(key_file, "r", encoding="utf-8") as fh:
            k = fh.read().strip()
            if len(k) >= 32:
                return k
    fresh = secrets.token_hex(32)
    fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(fresh)
    return fresh


app = Flask(__name__)
app.config.update(
    SECRET_KEY=_load_secret_key(),
    MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
    SESSION_COOKIE_NAME="hp_shop_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0").strip() == "1",
    PERMANENT_SESSION_LIFETIME=60 * 60 * 8,
)

# ── Rotating Anti-Cheat Stamp (preserved byte-for-byte with hpTokenEngine.ts) ─
@app.after_request
def _hp_rotating_stamp(response):
    _secret = _hp_os.environ.get("HPVULN_PROOF_SECRET", "").strip()
    if not _secret:
        return response
    from flask import request as _hp_request, session as _hp_session
    _tag = (_hp_os.environ.get("HP_SERVER_BANNER") or "nginx/1.2").strip() or "nginx/1.2"
    try:
        _sess_uid = _hp_session.get("user_uid") or _hp_session.get("user_id") or ""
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


# ── Strict Security Headers & Explicit CORS Allowlist ────────────────────────
@app.after_request
def _apply_security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self' https://fonts.googleapis.com; "
        "font-src 'self' https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"

    origin = (request.headers.get("Origin") or "").rstrip("/")
    if origin and origin in ALLOWED_ORIGINS:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Credentials"] = "true"
        response.headers["Vary"] = "Origin"
    return response


# ── Login Rate Limiter (sliding window, thread-safe) ─────────────────────────
_rate_lock = threading.Lock()
_login_attempts: dict[str, deque[float]] = defaultdict(deque)
RATE_WINDOW_SEC = 300
RATE_MAX_FAILS = 8


def _rate_key(identifier: str) -> str:
    ip = (request.remote_addr or "local").strip()
    return f"{ip}:{identifier.strip().lower()}"


def _is_rate_limited(identifier: str) -> bool:
    key = _rate_key(identifier)
    now = time.time()
    with _rate_lock:
        dq = _login_attempts[key]
        while dq and now - dq[0] > RATE_WINDOW_SEC:
            dq.popleft()
        return len(dq) >= RATE_MAX_FAILS


def _record_login_fail(identifier: str) -> None:
    key = _rate_key(identifier)
    with _rate_lock:
        _login_attempts[key].append(time.time())


def _clear_login_fails(identifier: str) -> None:
    key = _rate_key(identifier)
    with _rate_lock:
        _login_attempts.pop(key, None)


# ── Database Helpers ─────────────────────────────────────────────────────────
def get_db() -> sqlite3.Connection:
    db = getattr(g, "_shop_db", None)
    if db is None:
        db = g._shop_db = sqlite3.connect(DATABASE_PATH, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA journal_mode = WAL")
    return db


@app.teardown_appcontext
def close_db(exception):
    db = getattr(g, "_shop_db", None)
    if db is not None:
        db.close()


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _new_uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4()}"


def _audit(db: sqlite3.Connection, actor_id: int | None, event_type: str, detail: str) -> None:
    db.execute(
        "INSERT INTO audit_logs (actor_user_id, event_type, detail, created_at) VALUES (?, ?, ?, ?)",
        (actor_id, event_type[:64], detail[:400], _utc_now()),
    )


def init_db() -> None:
    db = sqlite3.connect(DATABASE_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")

    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_uid TEXT NOT NULL UNIQUE,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user', 'admin')),
            avatar_upload_uid TEXT,
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL UNIQUE,
            sku TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price_cents INTEGER NOT NULL CHECK(price_cents >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            image TEXT NOT NULL,
            badge TEXT,
            description TEXT NOT NULL,
            specs_json TEXT NOT NULL DEFAULT '{}'
        );

        CREATE TABLE IF NOT EXISTS carts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            qty INTEGER NOT NULL CHECK(qty > 0),
            UNIQUE(user_id, product_id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            subtotal_cents INTEGER NOT NULL,
            tax_cents INTEGER NOT NULL,
            total_cents INTEGER NOT NULL,
            currency TEXT NOT NULL DEFAULT 'USD',
            payment_method TEXT NOT NULL,
            payment_last4 TEXT,
            payment_ref TEXT NOT NULL,
            payment_status TEXT NOT NULL DEFAULT 'paid',
            status TEXT NOT NULL DEFAULT 'paid',
            shipping_name TEXT NOT NULL,
            shipping_address TEXT NOT NULL,
            shipping_city TEXT NOT NULL,
            shipping_postal TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
            product_name TEXT NOT NULL,
            unit_price_cents INTEGER NOT NULL,
            qty INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sub_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            plan_code TEXT NOT NULL,
            plan_name TEXT NOT NULL,
            billing_cycle TEXT NOT NULL CHECK(billing_cycle IN ('monthly', 'annual')),
            price_cents INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('active', 'cancelled')),
            payment_ref TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS uploads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            upload_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
            stored_name TEXT NOT NULL UNIQUE,
            original_name TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            purpose TEXT NOT NULL CHECK(purpose IN ('avatar', 'receipt')),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            event_type TEXT NOT NULL,
            detail TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )

    product_count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if product_count == 0:
        seed_products = [
            (
                "encrypted-nvme-vault",
                "HP-SSD-4TB",
                "Encrypted NVMe Vault 4TB",
                "Storage",
                34900,
                24,
                "products/ssd.svg",
                "Flagship",
                "Hardware-encrypted portable NVMe SSD with aluminum heatsink chassis and USB4 transfer speeds.",
                {"Capacity": "4 TB", "Interface": "USB4 / NVMe", "Encryption": "AES-256-XTS", "Chassis": "Anodized Alloy"},
            ),
            (
                "zero-trust-mesh-router",
                "HP-RTR-AX9",
                "Sentinel Wi-Fi 6E Router",
                "Networking",
                27900,
                16,
                "products/router.svg",
                "Popular",
                "Tri-band office router with hardware VLAN isolation, WireGuard tunnel support, and signed firmware updates.",
                {"Bands": "2.4 / 5 / 6 GHz", "Ports": "2.5GbE WAN + 4x LAN", "VPN": "WireGuard Native", "VLAN": "IEEE 802.1Q"},
            ),
            (
                "network-cable-verifier",
                "HP-TST-PRO",
                "Field Link Verifier Pro",
                "Diagnostics",
                18900,
                19,
                "products/tester.svg",
                "New",
                "Compact Ethernet & PoE diagnostic unit for rack audits, patch tracing, and link integrity checks.",
                {"Tests": "Cat6A / PoE++ / TDR", "Display": "High-contrast OLED", "Battery": "14 Hours", "Weight": "240 g"},
            ),
            (
                "edge-lab-rack-server",
                "HP-SRV-1U",
                "Edge 1U Compute Node",
                "Infrastructure",
                129900,
                6,
                "products/server.svg",
                "Enterprise",
                "Quiet short-depth 1U compute server engineered for virtualization clusters, analytics workloads, and CI pipelines.",
                {"CPU": "16-Core Xeon-Class", "Memory": "64 GB ECC DDR5", "Storage": "Dual NVMe RAID-1", "NIC": "Dual 10GbE SFP+"},
            ),
            (
                "reference-4k-monitor",
                "HP-MON-32",
                "Clarity 32\" 4K Studio Display",
                "Workstation",
                79900,
                11,
                "products/monitor.svg",
                None,
                "Color-calibrated 32-inch IPS monitor with USB-C 96W power delivery and integrated hardware KVM switching.",
                {"Resolution": "3840 × 2160", "Panel": "IPS 10-bit", "KVM": "Dual-Host USB-C", "Refresh": "120 Hz"},
            ),
            (
                "tactile-mech-keyboard",
                "HP-KBD-75",
                "Pulse 75% Mechanical Keyboard",
                "Peripherals",
                16900,
                32,
                "products/keyboard.svg",
                None,
                "CNC-machined aluminum wireless keyboard with hot-swap switches, PBT keycaps, and multi-device pairing.",
                {"Layout": "75% ANSI", "Switch": "Hot-Swap Tactile", "Connection": "USB-C / BT 5.3", "Body": "CNC Aluminum"},
            ),
            (
                "precision-wireless-mouse",
                "HP-MOU-X1",
                "Vector Precision Mouse",
                "Peripherals",
                9900,
                40,
                "products/mouse.svg",
                None,
                "Ergonomic dual-mode mouse featuring 26K optical tracking, low-latency USB receiver, and silent clicks.",
                {"Sensor": "26,000 DPI", "Battery": "90 Hours", "Weight": "62 g", "Polling": "1000 Hz"},
            ),
            (
                "anc-studio-headphones",
                "HP-AUD-ANC",
                "Aegis ANC Headphones",
                "Audio",
                24900,
                22,
                "products/headphones.svg",
                "Popular",
                "Hybrid active noise-canceling headset tuned for focused engineering calls and extended studio sessions.",
                {"ANC": "Hybrid -42 dB", "Battery": "45 Hours", "Mic": "Dual Beamforming", "Driver": "40 mm Dynamic"},
            ),
            (
                "4k-privacy-webcam",
                "HP-CAM-4K",
                "Optic 4K Privacy Webcam",
                "Peripherals",
                13900,
                27,
                "products/webcam.svg",
                None,
                "Ultra-HD conferencing camera with physical sliding privacy shutter and dual noise-reduced microphones.",
                {"Video": "4K 30fps HDR", "Shutter": "Physical Slide", "Mount": "Magnetic Clip", "Audio": "Stereo Array"},
            ),
            (
                "thunderbolt-dock-hub",
                "HP-HUB-TB4",
                "Matrix Thunderbolt 4 Dock",
                "Accessories",
                21900,
                18,
                "products/hub.svg",
                None,
                "Single-cable 12-port workstation dock with dual 4K display output, 2.5GbE Ethernet, and 98W charging.",
                {"Host": "Thunderbolt 4", "Charging": "98W PD", "Ethernet": "2.5GbE", "Ports": "12 Total"},
            ),
            (
                "rf-shielded-laptop-sleeve",
                "HP-SLV-16",
                "Vault RF-Shielded Sleeve 16\"",
                "Accessories",
                7900,
                45,
                "products/sleeve.svg",
                "New",
                "Weather-resistant padded laptop sleeve lined with dual-layer RF attenuation fabric for secure travel.",
                {"Fit": "Up to 16\" Laptops", "Exterior": "Ballistic Nylon", "Lining": "Dual RF Mesh", "Closure": "Magnetic Flap"},
            ),
            (
                "tactical-field-watch",
                "HP-WTC-S2",
                "Chronos Telemetry Watch",
                "Accessories",
                29900,
                14,
                "products/watch.svg",
                None,
                "Sapphire-glass titanium smartwatch supporting offline MFA prompts, NFC access badges, and 10-day battery.",
                {"Case": "Grade-5 Titanium", "Lens": "Sapphire Crystal", "Battery": "10 Days", "Water": "10 ATM"},
            ),
        ]
        db.executemany(
            """
            INSERT INTO products (slug, sku, name, category, price_cents, stock, image, badge, description, specs_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [(s, sku, n, c, p, st, img, b, d, json.dumps(sp)) for (s, sku, n, c, p, st, img, b, d, sp) in seed_products],
        )

    # Seed admin & demo customer only if not already present (always hashed with scrypt/pbkdf2)
    admin_email = os.environ.get("SHOP_ADMIN_EMAIL", "admin@hpvuln.local").strip().lower()
    if not db.execute("SELECT 1 FROM users WHERE email = ?", (admin_email,)).fetchone():
        admin_pw = os.environ.get("SHOP_ADMIN_PASSWORD", "").strip()
        generated = False
        if not admin_pw:
            admin_pw = secrets.token_urlsafe(12)
            generated = True
        db.execute(
            """
            INSERT INTO users (user_uid, username, email, full_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 'admin', 1, ?)
            """,
            (_new_uid("usr"), "admin", admin_email, "Store Administrator", generate_password_hash(admin_pw), _utc_now()),
        )
        _audit(db, None, "system_seed", f"Seeded admin account ({admin_email})")
        if generated:
            print(f"[HPStore] Initialized admin account: {admin_email} | password={admin_pw}", flush=True)

    user_email = os.environ.get("SHOP_USER_EMAIL", "alex@hpvuln.local").strip().lower()
    if not db.execute("SELECT 1 FROM users WHERE email = ?", (user_email,)).fetchone():
        user_pw = os.environ.get("SHOP_USER_PASSWORD", "").strip()
        generated_u = False
        if not user_pw:
            user_pw = secrets.token_urlsafe(12)
            generated_u = True
        db.execute(
            """
            INSERT INTO users (user_uid, username, email, full_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 'user', 1, ?)
            """,
            (_new_uid("usr"), "alex", user_email, "Alex Rivera", generate_password_hash(user_pw), _utc_now()),
        )
        _audit(db, None, "system_seed", f"Seeded customer account ({user_email})")
        if generated_u:
            print(f"[HPStore] Initialized demo customer: {user_email} | password={user_pw}", flush=True)

    db.commit()
    db.close()


# ── Auth, CSRF, Validation & Upload Helpers ──────────────────────────────────
def _csrf_token() -> str:
    tok = session.get("csrf_token")
    if not tok:
        tok = secrets.token_urlsafe(32)
        session["csrf_token"] = tok
    return tok


def _verify_csrf() -> bool:
    expected = session.get("csrf_token") or ""
    provided = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
    return bool(expected and provided and hmac.compare_digest(expected, provided))


def _require_csrf() -> None:
    if not _verify_csrf():
        abort(400, description="Invalid or missing CSRF token.")


def _current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    db = get_db()
    row = db.execute(
        "SELECT id, user_uid, username, email, full_name, role, avatar_upload_uid, is_active, created_at FROM users WHERE id = ?",
        (uid,),
    ).fetchone()
    if not row or not row["is_active"]:
        session.clear()
        return None
    return row


def _safe_next_url(target: str | None) -> str:
    if not target:
        return url_for("index")
    cleaned = target.strip()
    if not cleaned.startswith("/") or cleaned.startswith("//") or "\\" in cleaned:
        return url_for("index")
    parsed = urlparse(cleaned)
    if parsed.scheme or parsed.netloc:
        return url_for("index")
    return cleaned


def _validate_password_policy(pw: str) -> str | None:
    if len(pw) < 8:
        return "Password must be at least 8 characters long."
    if len(pw) > 128:
        return "Password must be 128 characters or fewer."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "Password must include at least one letter and one number."
    return None


def _luhn_check(digits: str) -> bool:
    if not digits.isdigit() or not (13 <= len(digits) <= 19):
        return False
    total = 0
    for idx, ch in enumerate(reversed(digits)):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _detect_magic_mime(head: bytes) -> str | None:
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    return None


def _save_validated_upload(file_storage, user_id: int, purpose: str, order_id: int | None = None):
    if not file_storage or not file_storage.filename:
        return None, "Please select a file to upload."
    orig = os.path.basename(file_storage.filename.replace("\\", "/")).strip()
    _, ext = os.path.splitext(orig)
    ext = ext.lower()
    allowed = IMAGE_EXTS if purpose == "avatar" else RECEIPT_EXTS
    if ext not in allowed:
        labels = ", ".join(sorted(allowed.keys()))
        return None, f"Unsupported file type. Allowed extensions: {labels}."

    raw = file_storage.read(MAX_UPLOAD_BYTES + 1)
    if not raw:
        return None, "Uploaded file is empty."
    if len(raw) > MAX_UPLOAD_BYTES:
        return None, "File exceeds the 5 MB maximum upload size."

    magic_mime = _detect_magic_mime(raw[:16])
    expected_mime = allowed[ext]
    if magic_mime != expected_mime:
        return None, "File contents do not match the declared file type."

    upload_uid = _new_uid("upl")
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(UPLOAD_DIR, stored_name)
    real_dest = os.path.realpath(dest)
    if not real_dest.startswith(os.path.realpath(UPLOAD_DIR) + os.sep):
        return None, "Invalid upload destination."

    with open(real_dest, "wb") as fh:
        fh.write(raw)

    db = get_db()
    safe_orig = re.sub(r"[^A-Za-z0-9._ -]", "_", orig)[:120] or f"upload{ext}"
    db.execute(
        """
        INSERT INTO uploads (upload_uid, user_id, order_id, stored_name, original_name, mime_type, size_bytes, purpose, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (upload_uid, user_id, order_id, stored_name, safe_orig, expected_mime, len(raw), purpose, _utc_now()),
    )
    _audit(db, user_id, "file_upload", f"Uploaded {purpose} {upload_uid} ({expected_mime}, {len(raw)} bytes)")
    return upload_uid, None


def _cart_summary(db: sqlite3.Connection, user_id: int):
    rows = db.execute(
        """
        SELECT c.product_id, c.qty, p.name, p.slug, p.sku, p.category, p.price_cents, p.stock, p.image
        FROM carts c
        JOIN products p ON p.id = c.product_id
        WHERE c.user_id = ?
        ORDER BY c.id ASC
        """,
        (user_id,),
    ).fetchall()
    items = []
    subtotal = 0
    for r in rows:
        line_total = r["price_cents"] * r["qty"]
        subtotal += line_total
        items.append({**dict(r), "line_total_cents": line_total})
    tax = round(subtotal * TAX_RATE)
    total = subtotal + tax
    return items, subtotal, tax, total


def _format_money(cents: int) -> str:
    return f"${cents / 100:,.2f}"


app.jinja_env.filters["money"] = _format_money


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not _current_user():
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = _current_user()
        if not user:
            return redirect(url_for("login", next=request.path))
        if user["role"] != "admin":
            abort(403, description="Administrator access required.")
        return fn(*args, **kwargs)
    return wrapper


@app.context_processor
def inject_globals():
    user = _current_user()
    cart_count = 0
    active_sub = None
    if user:
        db = get_db()
        cart_count = db.execute("SELECT COALESCE(SUM(qty), 0) FROM carts WHERE user_id = ?", (user["id"],)).fetchone()[0]
        active_sub = db.execute(
            "SELECT * FROM subscriptions WHERE user_id = ? AND status = 'active' ORDER BY id DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
    return {
        "current_user": user,
        "csrf_token": _csrf_token,
        "cart_count": cart_count,
        "active_sub": active_sub,
        "asset_v": ASSET_VERSION,
        "portal_url": PORTAL_URL,
        "plans": SUBSCRIPTION_PLANS,
        "year": datetime.now(timezone.utc).year,
    }


# ── Storefront Routes ────────────────────────────────────────────────────────
@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "hpvuln-shop"}), 200


@app.route("/")
def index():
    db = get_db()
    category = (request.args.get("category") or "").strip()
    query = (request.args.get("q") or "").strip()
    cats = [r["category"] for r in db.execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall()]

    sql = "SELECT * FROM products WHERE 1=1"
    params: list = []
    if category and category in cats:
        sql += " AND category = ?"
        params.append(category)
    if query:
        sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ? OR sku LIKE ?)"
        like = f"%{query[:64]}%"
        params.extend([like, like, like, like])
    sql += " ORDER BY CASE WHEN badge IS NOT NULL THEN 0 ELSE 1 END, id ASC"
    products = db.execute(sql, params).fetchall()
    return render_template("index.html", products=products, categories=cats, active_category=category, search_q=query)


@app.route("/product/<slug>")
def product_detail(slug):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE slug = ?", (slug,)).fetchone()
    if not product:
        abort(404)
    specs = json.loads(product["specs_json"] or "{}")
    related = db.execute(
        "SELECT * FROM products WHERE category = ? AND id != ? LIMIT 3",
        (product["category"], product["id"]),
    ).fetchall()
    return render_template("product.html", product=product, specs=specs, related=related)


# ── Authentication & Registration ────────────────────────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    next_url = _safe_next_url(request.args.get("next") or request.form.get("next"))
    if _current_user() and request.method == "GET":
        return redirect(next_url)

    if request.method == "POST":
        _require_csrf()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if _is_rate_limited(email):
            return render_template("login.html", next_url=next_url, error="Too many failed attempts. Please wait a few minutes."), 429

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user or not user["is_active"] or not check_password_hash(user["password_hash"], password):
            _record_login_fail(email)
            return render_template("login.html", next_url=next_url, error="Invalid email or password."), 401

        _clear_login_fails(email)
        session.clear()
        session.permanent = True
        session["user_id"] = user["id"]
        session["user_uid"] = user["user_uid"]
        session["csrf_token"] = secrets.token_urlsafe(32)
        _audit(db, user["id"], "login_success", f"Signed in ({user['user_uid']})")
        db.commit()
        flash(f"Welcome back, {user['full_name']}.", "success")
        return redirect(next_url)

    return render_template("login.html", next_url=next_url, error=None)


@app.route("/register", methods=["GET", "POST"])
def register():
    if _current_user() and request.method == "GET":
        return redirect(url_for("profile"))

    if request.method == "POST":
        _require_csrf()
        full_name = (request.form.get("full_name") or "").strip()
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm = request.form.get("confirm_password") or ""

        if len(full_name) < 2 or len(full_name) > 80:
            return render_template("register.html", error="Full name must be between 2 and 80 characters."), 400
        if not USERNAME_RE.match(username):
            return render_template("register.html", error="Username must be 3-32 characters (letters, numbers, ., _, -)."), 400
        if not EMAIL_RE.match(email):
            return render_template("register.html", error="Please enter a valid email address."), 400
        pw_err = _validate_password_policy(password)
        if pw_err:
            return render_template("register.html", error=pw_err), 400
        if password != confirm:
            return render_template("register.html", error="Passwords do not match."), 400

        db = get_db()
        exists = db.execute("SELECT 1 FROM users WHERE email = ? OR username = ?", (email, username)).fetchone()
        if exists:
            return render_template("register.html", error="Unable to create account with those details. Try a different email or username."), 409

        user_uid = _new_uid("usr")
        cur = db.execute(
            """
            INSERT INTO users (user_uid, username, email, full_name, password_hash, role, is_active, created_at)
            VALUES (?, ?, ?, ?, ?, 'user', 1, ?)
            """,
            (user_uid, username, email, full_name, generate_password_hash(password), _utc_now()),
        )
        new_id = cur.lastrowid
        _audit(db, new_id, "user_register", f"Created account {user_uid}")
        db.commit()

        session.clear()
        session.permanent = True
        session["user_id"] = new_id
        session["user_uid"] = user_uid
        session["csrf_token"] = secrets.token_urlsafe(32)
        flash(f"Account created. Your unique User ID is {user_uid}.", "success")
        return redirect(url_for("profile"))

    return render_template("register.html", error=None)


@app.route("/logout", methods=["POST"])
def logout():
    _require_csrf()
    user = _current_user()
    if user:
        db = get_db()
        _audit(db, user["id"], "logout", f"Signed out ({user['user_uid']})")
        db.commit()
    session.clear()
    flash("You have been signed out securely.", "info")
    return redirect(url_for("index"))


# ── Cart & Checkout (with Simulated Payment Gateway + Subscription Step) ─────
@app.route("/cart")
@login_required
def cart():
    user = _current_user()
    db = get_db()
    items, subtotal, tax, total = _cart_summary(db, user["id"])
    return render_template("cart.html", items=items, subtotal=subtotal, tax=tax, total=total)


@app.route("/cart/add", methods=["POST"])
@login_required
def cart_add():
    _require_csrf()
    user = _current_user()
    try:
        product_id = int(request.form.get("product_id") or 0)
        qty = int(request.form.get("qty") or 1)
    except ValueError:
        abort(400)
    if qty < 1 or qty > 20:
        flash("Quantity must be between 1 and 20.", "error")
        return redirect(url_for("index"))

    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not product:
        abort(404)
    existing = db.execute(
        "SELECT qty FROM carts WHERE user_id = ? AND product_id = ?",
        (user["id"], product_id),
    ).fetchone()
    new_qty = (existing["qty"] if existing else 0) + qty
    if new_qty > product["stock"]:
        flash(f"Only {product['stock']} unit(s) of {product['name']} available in stock.", "error")
        return redirect(url_for("product_detail", slug=product["slug"]))

    if existing:
        db.execute("UPDATE carts SET qty = ? WHERE user_id = ? AND product_id = ?", (new_qty, user["id"], product_id))
    else:
        db.execute("INSERT INTO carts (user_id, product_id, qty) VALUES (?, ?, ?)", (user["id"], product_id, qty))
    db.commit()
    flash(f"Added {qty} × {product['name']} to your cart.", "success")
    return redirect(url_for("cart"))


@app.route("/cart/update", methods=["POST"])
@login_required
def cart_update():
    _require_csrf()
    user = _current_user()
    try:
        product_id = int(request.form.get("product_id") or 0)
        qty = int(request.form.get("qty") or 0)
    except ValueError:
        abort(400)

    db = get_db()
    if qty <= 0:
        db.execute("DELETE FROM carts WHERE user_id = ? AND product_id = ?", (user["id"], product_id))
        db.commit()
        flash("Item removed from cart.", "info")
        return redirect(url_for("cart"))

    product = db.execute("SELECT stock, name FROM products WHERE id = ?", (product_id,)).fetchone()
    if not product:
        abort(404)
    if qty > min(product["stock"], 20):
        flash(f"Maximum available quantity for {product['name']} is {min(product['stock'], 20)}.", "error")
        return redirect(url_for("cart"))
    db.execute("UPDATE carts SET qty = ? WHERE user_id = ? AND product_id = ?", (qty, user["id"], product_id))
    db.commit()
    flash("Cart updated.", "success")
    return redirect(url_for("cart"))


@app.route("/cart/clear", methods=["POST"])
@login_required
def cart_clear():
    _require_csrf()
    user = _current_user()
    db = get_db()
    db.execute("DELETE FROM carts WHERE user_id = ?", (user["id"],))
    db.commit()
    flash("Cart cleared.", "info")
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    user = _current_user()
    db = get_db()
    items, subtotal, tax, total = _cart_summary(db, user["id"])
    if not items:
        flash("Your cart is empty. Add hardware before checking out.", "info")
        return redirect(url_for("index"))

    if request.method == "POST":
        _require_csrf()
        shipping_name = (request.form.get("shipping_name") or "").strip()
        shipping_address = (request.form.get("shipping_address") or "").strip()
        shipping_city = (request.form.get("shipping_city") or "").strip()
        shipping_postal = (request.form.get("shipping_postal") or "").strip()
        payment_method = (request.form.get("payment_method") or "card").strip().lower()
        sub_plan_code = (request.form.get("subscription_plan") or "none").strip().lower()
        sub_cycle = (request.form.get("billing_cycle") or "monthly").strip().lower()

        if len(shipping_name) < 2 or len(shipping_address) < 5 or len(shipping_city) < 2 or len(shipping_postal) < 3:
            return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error="Please complete all shipping address fields."), 400

        payment_last4 = None
        if payment_method == "card":
            raw_card = re.sub(r"[\s-]", "", request.form.get("card_number") or "")
            exp = (request.form.get("card_expiry") or "").strip()
            cvv = (request.form.get("card_cvv") or "").strip()
            if not _luhn_check(raw_card):
                return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error="Please enter a valid payment card number."), 400
            if not re.match(r"^(0[1-9]|1[0-2])/\d{2}$", exp):
                return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error="Expiry must follow MM/YY format."), 400
            if not re.match(r"^\d{3,4}$", cvv):
                return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error="Security code must be 3 or 4 digits."), 400
            payment_last4 = raw_card[-4:]
        elif payment_method == "upi":
            upi_id = (request.form.get("upi_id") or "").strip()
            if not UPI_RE.match(upi_id):
                return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error="Enter a valid UPI handle (e.g., name@bank)."), 400
            payment_last4 = "UPI"
        elif payment_method == "bank":
            bank_ref = (request.form.get("bank_account_tail") or "").strip()
            if not re.match(r"^\d{4}$", bank_ref):
                return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error="Enter the last 4 digits of the corporate settlement account."), 400
            payment_last4 = bank_ref
        else:
            return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error="Unsupported payment method."), 400

        # Server-side subscription calculation (optional add-on step)
        sub_cents = 0
        sub_plan = None
        if sub_plan_code != "none":
            sub_plan = SUBSCRIPTION_PLANS.get(sub_plan_code)
            if not sub_plan:
                abort(400)
            if sub_cycle not in ("monthly", "annual"):
                sub_cycle = "monthly"
            sub_cents = sub_plan["annual_cents"] if sub_cycle == "annual" else sub_plan["monthly_cents"]

        # Re-verify stock atomically before order creation
        for it in items:
            cur_stock = db.execute("SELECT stock FROM products WHERE id = ?", (it["product_id"],)).fetchone()
            if not cur_stock or cur_stock["stock"] < it["qty"]:
                return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error=f"Insufficient stock for {it['name']}."), 409

        order_subtotal = subtotal + sub_cents
        order_tax = round(order_subtotal * TAX_RATE)
        order_total = order_subtotal + order_tax
        order_uid = _new_uid("ord")
        payment_ref = f"PAY-{secrets.token_hex(6).upper()}"
        now = _utc_now()

        cur = db.execute(
            """
            INSERT INTO orders (
                order_uid, user_id, subtotal_cents, tax_cents, total_cents, currency,
                payment_method, payment_last4, payment_ref, payment_status, status,
                shipping_name, shipping_address, shipping_city, shipping_postal, created_at
            ) VALUES (?, ?, ?, ?, ?, 'USD', ?, ?, ?, 'paid', 'paid', ?, ?, ?, ?, ?)
            """,
            (
                order_uid, user["id"], order_subtotal, order_tax, order_total,
                payment_method, payment_last4, payment_ref,
                shipping_name, shipping_address, shipping_city, shipping_postal, now,
            ),
        )
        order_id = cur.lastrowid

        for it in items:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, product_name, unit_price_cents, qty) VALUES (?, ?, ?, ?, ?)",
                (order_id, it["product_id"], it["name"], it["price_cents"], it["qty"]),
            )
            db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (it["qty"], it["product_id"]))

        if sub_plan:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, product_name, unit_price_cents, qty) VALUES (?, NULL, ?, ?, 1)",
                (order_id, f"{sub_plan['name']} Membership ({sub_cycle.title()})", sub_cents),
            )
            db.execute("UPDATE subscriptions SET status = 'cancelled', updated_at = ? WHERE user_id = ? AND status = 'active'", (now, user["id"]))
            sub_uid = _new_uid("sub")
            db.execute(
                """
                INSERT INTO subscriptions (sub_uid, user_id, plan_code, plan_name, billing_cycle, price_cents, status, payment_ref, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
                """,
                (sub_uid, user["id"], sub_plan["code"], sub_plan["name"], sub_cycle, sub_cents, payment_ref, now, now),
            )
            _audit(db, user["id"], "subscription_activated", f"Activated {sub_plan['code']} ({sub_cycle}) via checkout")

        db.execute("DELETE FROM carts WHERE user_id = ?", (user["id"],))
        _audit(db, user["id"], "order_created", f"Order {order_uid} total={_format_money(order_total)} method={payment_method}")
        db.commit()

        flash(f"Payment approved ({payment_ref}). Order {order_uid} confirmed.", "success")
        return redirect(url_for("order_detail", order_uid=order_uid))

    return render_template("checkout.html", items=items, subtotal=subtotal, tax=tax, total=total, error=None)


# ── Subscriptions ────────────────────────────────────────────────────────────
@app.route("/subscriptions")
def subscriptions():
    return render_template("subscriptions.html")


@app.route("/subscriptions/activate", methods=["POST"])
@login_required
def subscription_activate():
    _require_csrf()
    user = _current_user()
    plan_code = (request.form.get("plan_code") or "").strip().lower()
    cycle = (request.form.get("billing_cycle") or "monthly").strip().lower()
    plan = SUBSCRIPTION_PLANS.get(plan_code)
    if not plan:
        abort(400)
    if cycle not in ("monthly", "annual"):
        cycle = "monthly"
    price_cents = plan["annual_cents"] if cycle == "annual" else plan["monthly_cents"]
    now = _utc_now()
    db = get_db()
    db.execute("UPDATE subscriptions SET status = 'cancelled', updated_at = ? WHERE user_id = ? AND status = 'active'", (now, user["id"]))
    sub_uid = _new_uid("sub")
    pay_ref = f"SUB-{secrets.token_hex(5).upper()}"
    db.execute(
        """
        INSERT INTO subscriptions (sub_uid, user_id, plan_code, plan_name, billing_cycle, price_cents, status, payment_ref, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
        """,
        (sub_uid, user["id"], plan["code"], plan["name"], cycle, price_cents, pay_ref, now, now),
    )
    _audit(db, user["id"], "subscription_activated", f"Switched to {plan['code']} ({cycle}) ref={pay_ref}")
    db.commit()
    flash(f"{plan['name']} ({cycle.title()}) membership activated ({pay_ref}).", "success")
    return redirect(url_for("profile"))


@app.route("/subscriptions/cancel", methods=["POST"])
@login_required
def subscription_cancel():
    _require_csrf()
    user = _current_user()
    db = get_db()
    db.execute("UPDATE subscriptions SET status = 'cancelled', updated_at = ? WHERE user_id = ? AND status = 'active'", (_utc_now(), user["id"]))
    _audit(db, user["id"], "subscription_cancelled", f"Cancelled active subscription ({user['user_uid']})")
    db.commit()
    flash("Your active subscription has been cancelled.", "info")
    return redirect(url_for("profile"))


# ── User Panel (Unique UID, Profile, Change Password, Orders, Uploads) ───────
@app.route("/profile")
@login_required
def profile():
    user = _current_user()
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 20",
        (user["id"],),
    ).fetchall()
    uploads = db.execute(
        "SELECT * FROM uploads WHERE user_id = ? ORDER BY id DESC LIMIT 20",
        (user["id"],),
    ).fetchall()
    sub_history = db.execute(
        "SELECT * FROM subscriptions WHERE user_id = ? ORDER BY id DESC LIMIT 10",
        (user["id"],),
    ).fetchall()
    return render_template("profile.html", orders=orders, uploads=uploads, sub_history=sub_history)


@app.route("/profile/update", methods=["POST"])
@login_required
def profile_update():
    _require_csrf()
    user = _current_user()
    full_name = (request.form.get("full_name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    if len(full_name) < 2 or len(full_name) > 80:
        flash("Full name must be between 2 and 80 characters.", "error")
        return redirect(url_for("profile"))
    if not EMAIL_RE.match(email):
        flash("Please provide a valid email address.", "error")
        return redirect(url_for("profile"))

    db = get_db()
    conflict = db.execute("SELECT 1 FROM users WHERE email = ? AND id != ?", (email, user["id"])).fetchone()
    if conflict:
        flash("That email address is already in use.", "error")
        return redirect(url_for("profile"))

    db.execute("UPDATE users SET full_name = ?, email = ? WHERE id = ?", (full_name, email, user["id"]))
    _audit(db, user["id"], "profile_update", f"Updated profile ({user['user_uid']})")
    db.commit()
    flash("Profile updated.", "success")
    return redirect(url_for("profile"))


@app.route("/profile/password", methods=["POST"])
@login_required
def profile_password():
    _require_csrf()
    user = _current_user()
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm_pw = request.form.get("confirm_password") or ""

    db = get_db()
    row = db.execute("SELECT password_hash FROM users WHERE id = ?", (user["id"],)).fetchone()
    if not row or not check_password_hash(row["password_hash"], current_pw):
        _audit(db, user["id"], "password_change_failed", f"Incorrect current password ({user['user_uid']})")
        db.commit()
        flash("Current password is incorrect.", "error")
        return redirect(url_for("profile") + "#security")

    pw_err = _validate_password_policy(new_pw)
    if pw_err:
        flash(pw_err, "error")
        return redirect(url_for("profile") + "#security")
    if new_pw != confirm_pw:
        flash("New password and confirmation do not match.", "error")
        return redirect(url_for("profile") + "#security")
    if check_password_hash(row["password_hash"], new_pw):
        flash("New password must be different from your current password.", "error")
        return redirect(url_for("profile") + "#security")

    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (generate_password_hash(new_pw), user["id"]))
    _audit(db, user["id"], "password_changed", f"Password rotated ({user['user_uid']})")
    db.commit()

    # Rotate session after credential change
    uid_int = user["id"]
    uid_str = user["user_uid"]
    session.clear()
    session.permanent = True
    session["user_id"] = uid_int
    session["user_uid"] = uid_str
    session["csrf_token"] = secrets.token_urlsafe(32)
    flash("Password updated successfully and your session has been rotated.", "success")
    return redirect(url_for("profile") + "#security")


@app.route("/profile/upload", methods=["POST"])
@login_required
def profile_upload():
    _require_csrf()
    user = _current_user()
    purpose = (request.form.get("purpose") or "avatar").strip().lower()
    if purpose not in ("avatar", "receipt"):
        purpose = "receipt"
    upload_uid, err = _save_validated_upload(request.files.get("file"), user["id"], purpose)
    if err:
        flash(err, "error")
        return redirect(url_for("profile") + "#uploads")
    db = get_db()
    if purpose == "avatar":
        db.execute("UPDATE users SET avatar_upload_uid = ? WHERE id = ?", (upload_uid, user["id"]))
    db.commit()
    flash("File uploaded and verified safely.", "success")
    return redirect(url_for("profile") + "#uploads")


@app.route("/orders")
@login_required
def orders():
    user = _current_user()
    db = get_db()
    rows = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    return render_template("orders.html", orders=rows)


@app.route("/orders/<order_uid>")
@login_required
def order_detail(order_uid):
    user = _current_user()
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE order_uid = ?", (order_uid,)).fetchone()
    if not order:
        abort(404)
    if order["user_id"] != user["id"] and user["role"] != "admin":
        abort(403)
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()
    uploads = db.execute("SELECT * FROM uploads WHERE order_id = ? ORDER BY id DESC", (order["id"],)).fetchall()
    owner = db.execute("SELECT user_uid, full_name, email FROM users WHERE id = ?", (order["user_id"],)).fetchone()
    return render_template("order_detail.html", order=order, items=items, uploads=uploads, owner=owner)


@app.route("/orders/<order_uid>/upload", methods=["POST"])
@login_required
def order_upload(order_uid):
    _require_csrf()
    user = _current_user()
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE order_uid = ?", (order_uid,)).fetchone()
    if not order:
        abort(404)
    if order["user_id"] != user["id"] and user["role"] != "admin":
        abort(403)
    _, err = _save_validated_upload(request.files.get("file"), user["id"], "receipt", order_id=order["id"])
    if err:
        flash(err, "error")
    else:
        db.commit()
        flash("Order document uploaded and verified.", "success")
    return redirect(url_for("order_detail", order_uid=order_uid))


@app.route("/uploads/<upload_uid>")
@login_required
def serve_upload(upload_uid):
    user = _current_user()
    db = get_db()
    rec = db.execute("SELECT * FROM uploads WHERE upload_uid = ?", (upload_uid,)).fetchone()
    if not rec:
        abort(404)
    if rec["user_id"] != user["id"] and user["role"] != "admin":
        abort(403)
    path = os.path.realpath(os.path.join(UPLOAD_DIR, rec["stored_name"]))
    if not path.startswith(os.path.realpath(UPLOAD_DIR) + os.sep) or not os.path.isfile(path):
        abort(404)
    as_attach = rec["mime_type"] == "application/pdf"
    resp = send_file(path, mimetype=rec["mime_type"], as_attachment=as_attach, download_name=rec["original_name"])
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


# ── Admin Panel (strict RBAC) ────────────────────────────────────────────────
@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    kpis = {
        "revenue_cents": db.execute("SELECT COALESCE(SUM(total_cents), 0) FROM orders WHERE payment_status = 'paid'").fetchone()[0],
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "orders": db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        "active_subs": db.execute("SELECT COUNT(*) FROM subscriptions WHERE status = 'active'").fetchone()[0],
    }
    users = db.execute(
        """
        SELECT u.id, u.user_uid, u.username, u.email, u.full_name, u.role, u.is_active, u.created_at,
               (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.id) AS order_count,
               (SELECT plan_name FROM subscriptions s WHERE s.user_id = u.id AND s.status = 'active' ORDER BY s.id DESC LIMIT 1) AS active_plan
        FROM users u ORDER BY u.id ASC
        """
    ).fetchall()
    orders = db.execute(
        """
        SELECT o.*, u.user_uid, u.email
        FROM orders o JOIN users u ON u.id = o.user_id
        ORDER BY o.id DESC LIMIT 30
        """
    ).fetchall()
    products = db.execute("SELECT * FROM products ORDER BY id ASC").fetchall()
    uploads = db.execute(
        """
        SELECT up.*, u.user_uid, u.email
        FROM uploads up JOIN users u ON u.id = up.user_id
        ORDER BY up.id DESC LIMIT 20
        """
    ).fetchall()
    logs = db.execute(
        """
        SELECT l.*, u.user_uid
        FROM audit_logs l LEFT JOIN users u ON u.id = l.actor_user_id
        ORDER BY l.id DESC LIMIT 25
        """
    ).fetchall()
    return render_template(
        "admin.html",
        kpis=kpis,
        users=users,
        orders=orders,
        products=products,
        uploads=uploads,
        logs=logs,
        order_statuses=VALID_ORDER_STATUSES,
    )


@app.route("/admin/users/<user_uid>/update", methods=["POST"])
@admin_required
def admin_update_user(user_uid):
    _require_csrf()
    actor = _current_user()
    db = get_db()
    target = db.execute("SELECT * FROM users WHERE user_uid = ?", (user_uid,)).fetchone()
    if not target:
        abort(404)
    if target["id"] == actor["id"]:
        flash("You cannot change your own role or deactivate your own admin account.", "error")
        return redirect(url_for("admin") + "#users")
    role = (request.form.get("role") or "user").strip().lower()
    if role not in ("user", "admin"):
        abort(400)
    is_active = 1 if request.form.get("is_active") == "1" else 0
    db.execute("UPDATE users SET role = ?, is_active = ? WHERE id = ?", (role, is_active, target["id"]))
    _audit(db, actor["id"], "admin_user_update", f"Updated {user_uid} role={role} active={is_active}")
    db.commit()
    flash(f"Updated {target['email']} ({role}, {'active' if is_active else 'disabled'}).", "success")
    return redirect(url_for("admin") + "#users")


@app.route("/admin/orders/<order_uid>/status", methods=["POST"])
@admin_required
def admin_order_status(order_uid):
    _require_csrf()
    actor = _current_user()
    status = (request.form.get("status") or "").strip().lower()
    if status not in VALID_ORDER_STATUSES:
        abort(400)
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE order_uid = ?", (order_uid,)).fetchone()
    if not order:
        abort(404)
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order["id"]))
    _audit(db, actor["id"], "admin_order_status", f"Set {order_uid} -> {status}")
    db.commit()
    flash(f"Order {order_uid} marked {status}.", "success")
    return redirect(url_for("admin") + "#orders")


@app.route("/admin/products/<int:product_id>/update", methods=["POST"])
@admin_required
def admin_update_product(product_id):
    _require_csrf()
    actor = _current_user()
    try:
        price_dollars = float(request.form.get("price") or 0)
        stock = int(request.form.get("stock") or 0)
    except ValueError:
        abort(400)
    if price_dollars < 0 or stock < 0 or price_dollars > 100000 or stock > 100000:
        flash("Invalid price or stock value.", "error")
        return redirect(url_for("admin") + "#inventory")
    db = get_db()
    prod = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if not prod:
        abort(404)
    price_cents = int(round(price_dollars * 100))
    db.execute("UPDATE products SET price_cents = ?, stock = ? WHERE id = ?", (price_cents, stock, product_id))
    _audit(db, actor["id"], "admin_product_update", f"Updated {prod['sku']} price={price_cents} stock={stock}")
    db.commit()
    flash(f"Updated {prod['name']} inventory.", "success")
    return redirect(url_for("admin") + "#inventory")


# ── Error Handlers ───────────────────────────────────────────────────────────
@app.errorhandler(400)
def err_400(e):
    return render_template("error.html", code=400, title="Bad Request", message=getattr(e, "description", "The request could not be processed.")), 400


@app.errorhandler(403)
def err_403(e):
    return render_template("error.html", code=403, title="Access Denied", message=getattr(e, "description", "You do not have permission to view this page.")), 403


@app.errorhandler(404)
def err_404(e):
    return render_template("error.html", code=404, title="Page Not Found", message="The requested store resource could not be found."), 404


@app.errorhandler(413)
def err_413(e):
    return render_template("error.html", code=413, title="File Too Large", message="Uploaded files must be 5 MB or smaller."), 413


@app.errorhandler(500)
def err_500(e):
    return render_template("error.html", code=500, title="Server Error", message="An unexpected error occurred. Please try again."), 500


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=False)

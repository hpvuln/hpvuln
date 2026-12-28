import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import uuid
from functools import wraps
from urllib.parse import urlparse

from flask import abort, flash, g, redirect, request, session, url_for
from werkzeug.security import generate_password_hash

from .config import (
    DATABASE_PATH,
    DEFAULT_COMMISSION_RATE,
    DOC_EXTS,
    IMAGE_EXTS,
    MAX_UPLOAD_BYTES,
    UPLOAD_DIR,
    has_permission,
    utc_now,
)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_RE = re.compile(r"^[a-zA-Z0-9._-]{3,32}$")
PHONE_RE = re.compile(r"^\+?[0-9][0-9\s-]{6,18}$")
UPI_RE = re.compile(r"^[a-zA-Z0-9._-]{2,64}@[a-zA-Z0-9.-]{2,32}$")


def new_uid(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4()}"


def get_db() -> sqlite3.Connection:
    db = getattr(g, "_platform_db", None)
    if db is None:
        db = g._platform_db = sqlite3.connect(DATABASE_PATH, timeout=20)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA journal_mode = WAL")
    return db


def close_db(_exc=None):
    db = getattr(g, "_platform_db", None)
    if db is not None:
        db.close()


def audit(db: sqlite3.Connection, actor_id: int | None, event_type: str, module: str, detail: str) -> None:
    db.execute(
        """
        INSERT INTO audit_logs (actor_user_id, event_type, module, detail, ip_address, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (actor_id, event_type[:64], module[:48], detail[:400], (request.remote_addr if request else "system")[:64], utc_now()),
    )


def notify(db: sqlite3.Connection, user_id: int, category: str, title: str, message: str, link_url: str = "") -> None:
    prefs = db.execute("SELECT * FROM notification_prefs WHERE user_id = ?", (user_id,)).fetchone()
    if prefs and category == "promo" and not prefs["marketing_enabled"]:
        return
    db.execute(
        """
        INSERT INTO notifications (notif_uid, user_id, category, title, message, link_url, is_read, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 0, ?)
        """,
        (new_uid("ntf"), user_id, category[:32], title[:120], message[:400], link_url[:200], utc_now()),
    )


def csrf_token() -> str:
    tok = session.get("csrf_token")
    if not tok:
        tok = secrets.token_urlsafe(32)
        session["csrf_token"] = tok
    return tok


def verify_csrf() -> bool:
    expected = session.get("csrf_token") or ""
    provided = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
    return bool(expected and provided and hmac.compare_digest(expected, provided))


def require_csrf() -> None:
    if not verify_csrf():
        abort(400, description="Invalid or missing CSRF verification token.")


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    db = get_db()
    row = db.execute(
        """
        SELECT id, user_uid, username, email, phone, full_name, role, org_id,
               avatar_upload_uid, email_verified, phone_verified, mfa_enabled,
               loyalty_points, wallet_cents, is_active, is_suspended, created_at
        FROM users WHERE id = ?
        """,
        (uid,),
    ).fetchone()
    if not row or not row["is_active"] or row["is_suspended"]:
        session.clear()
        return None
    sess_token = session.get("session_token")
    if sess_token:
        s_hash = hashlib.sha256(sess_token.encode("utf-8")).hexdigest()
        active_s = db.execute(
            "SELECT id FROM user_sessions WHERE user_id = ? AND token_hash = ? AND revoked = 0",
            (row["id"], s_hash),
        ).fetchone()
        if not active_s:
            session.clear()
            return None
        db.execute("UPDATE user_sessions SET last_seen = ? WHERE id = ?", (utc_now(), active_s["id"]))
        db.commit()
    return row


def safe_next_url(target: str | None, fallback: str = "/dashboard") -> str:
    if not target:
        return fallback
    cleaned = target.strip()
    if not cleaned.startswith("/") or cleaned.startswith("//") or "\\" in cleaned:
        return fallback
    parsed = urlparse(cleaned)
    if parsed.scheme or parsed.netloc:
        return fallback
    return cleaned


def validate_password_policy(pw: str) -> str | None:
    if len(pw) < 8:
        return "Password must be at least 8 characters long."
    if len(pw) > 128:
        return "Password must be 128 characters or fewer."
    if not re.search(r"[A-Za-z]", pw) or not re.search(r"\d", pw):
        return "Password must include at least one letter and one number."
    return None


def luhn_check(digits: str) -> bool:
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


def detect_magic_mime(head: bytes, ext: str) -> str | None:
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if ext in (".csv", ".json", ".txt"):
        # Reject binary NUL bytes in text formats
        if b"\x00" in head:
            return None
        return DOC_EXTS[ext]
    return None


def save_validated_upload(file_storage, user_id: int, purpose: str, order_id: int | None = None, ticket_id: int | None = None, visibility: str = "private"):
    if not file_storage or not file_storage.filename:
        return None, "Please select a file to upload."
    orig = os.path.basename(file_storage.filename.replace("\\", "/")).strip()
    _, ext = os.path.splitext(orig)
    ext = ext.lower()
    allowed = IMAGE_EXTS if purpose == "avatar" else DOC_EXTS
    if ext not in allowed:
        return None, f"Unsupported file type. Allowed: {', '.join(sorted(allowed.keys()))}."

    raw = file_storage.read(MAX_UPLOAD_BYTES + 1)
    if not raw:
        return None, "Uploaded file is empty."
    if len(raw) > MAX_UPLOAD_BYTES:
        return None, "File exceeds the 5 MB maximum upload size."

    magic_mime = detect_magic_mime(raw[:64], ext)
    expected_mime = allowed[ext]
    if magic_mime != expected_mime:
        return None, "File content does not match the declared file extension."

    if ext == ".json":
        try:
            json.loads(raw.decode("utf-8"))
        except Exception:
            return None, "Invalid JSON document."

    upload_uid = new_uid("doc")
    stored_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.realpath(os.path.join(UPLOAD_DIR, stored_name))
    if not dest.startswith(os.path.realpath(UPLOAD_DIR) + os.sep):
        return None, "Invalid upload path."
    with open(dest, "wb") as fh:
        fh.write(raw)

    safe_orig = re.sub(r"[^A-Za-z0-9._ -]", "_", orig)[:120] or f"file{ext}"
    vis = visibility if visibility in ("private", "organization", "shared") else "private"
    db = get_db()
    user_row = db.execute("SELECT org_id FROM users WHERE id = ?", (user_id,)).fetchone()
    share_token = secrets.token_urlsafe(16) if vis == "shared" else None
    db.execute(
        """
        INSERT INTO documents (
            doc_uid, user_id, org_id, order_id, ticket_id, stored_name, original_name,
            mime_type, size_bytes, purpose, visibility, share_token, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            upload_uid, user_id, user_row["org_id"] if user_row else None, order_id, ticket_id,
            stored_name, safe_orig, expected_mime, len(raw), purpose, vis, share_token, utc_now(),
        ),
    )
    audit(db, user_id, "document_uploaded", "documents", f"Uploaded {purpose} {upload_uid} ({expected_mime}, {len(raw)}B)")
    return upload_uid, None


def create_user_session(db: sqlite3.Connection, user_row) -> None:
    raw_token = secrets.token_urlsafe(32)
    t_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    ua = (request.headers.get("User-Agent") or "Browser")[:160]
    ip = (request.remote_addr or "local")[:64]
    now = utc_now()
    db.execute(
        """
        INSERT INTO user_sessions (session_uid, user_id, token_hash, user_agent, ip_address, revoked, created_at, last_seen)
        VALUES (?, ?, ?, ?, ?, 0, ?, ?)
        """,
        (new_uid("ses"), user_row["id"], t_hash, ua, ip, now, now),
    )
    session.clear()
    session.permanent = True
    session["user_id"] = user_row["id"]
    session["user_uid"] = user_row["user_uid"]
    session["session_token"] = raw_token
    session["csrf_token"] = secrets.token_urlsafe(32)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please sign in to continue.", "info")
            return redirect(url_for("auth.login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def perm_required(perm: str):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return redirect(url_for("auth.login", next=request.path))
            if not has_permission(user["role"], perm):
                abort(403, description="You do not have permission to access this area.")
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def init_db() -> None:
    db = sqlite3.connect(DATABASE_PATH, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA journal_mode = WAL")

    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS organizations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            org_uid TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            industry TEXT NOT NULL,
            domain TEXT,
            plan_code TEXT NOT NULL DEFAULT 'pro',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_uid TEXT NOT NULL UNIQUE,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            phone TEXT,
            full_name TEXT NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer',
            org_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
            avatar_upload_uid TEXT,
            email_verified INTEGER NOT NULL DEFAULT 0,
            phone_verified INTEGER NOT NULL DEFAULT 0,
            mfa_enabled INTEGER NOT NULL DEFAULT 0,
            mfa_secret TEXT,
            wallet_cents INTEGER NOT NULL DEFAULT 0 CHECK(wallet_cents >= 0),
            loyalty_points INTEGER NOT NULL DEFAULT 0 CHECK(loyalty_points >= 0),
            is_active INTEGER NOT NULL DEFAULT 1,
            is_suspended INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL UNIQUE,
            user_agent TEXT,
            ip_address TEXT,
            revoked INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL,
            last_seen TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS otp_challenges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            challenge_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
            channel TEXT NOT NULL CHECK(channel IN ('email', 'sms')),
            purpose TEXT NOT NULL,
            destination TEXT NOT NULL,
            code_hash TEXT NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            used INTEGER NOT NULL DEFAULT 0,
            expires_at REAL NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS addresses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            addr_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            label TEXT NOT NULL,
            recipient TEXT NOT NULL,
            street TEXT NOT NULL,
            city TEXT NOT NULL,
            postal TEXT NOT NULL,
            country TEXT NOT NULL DEFAULT 'India',
            is_default INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS org_invitations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invite_uid TEXT NOT NULL UNIQUE,
            org_id INTEGER NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
            email TEXT NOT NULL,
            assigned_role TEXT NOT NULL DEFAULT 'customer',
            invited_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS sellers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
            store_name TEXT NOT NULL,
            business_email TEXT NOT NULL,
            commission_rate REAL NOT NULL DEFAULT 0.10,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
            balance_cents INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_uid TEXT NOT NULL UNIQUE,
            seller_id INTEGER REFERENCES sellers(id) ON DELETE SET NULL,
            slug TEXT NOT NULL UNIQUE,
            sku TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price_cents INTEGER NOT NULL CHECK(price_cents >= 0),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock >= 0),
            image TEXT NOT NULL,
            badge TEXT,
            description TEXT NOT NULL,
            variants_json TEXT NOT NULL DEFAULT '["Standard"]',
            specs_json TEXT NOT NULL DEFAULT '{}',
            approval_status TEXT NOT NULL DEFAULT 'approved' CHECK(approval_status IN ('pending', 'approved', 'rejected')),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
            comment TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'visible' CHECK(status IN ('visible', 'hidden')),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS wishlists (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            UNIQUE(user_id, product_id)
        );

        CREATE TABLE IF NOT EXISTS carts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
            variant TEXT NOT NULL DEFAULT 'Standard',
            qty INTEGER NOT NULL CHECK(qty > 0),
            UNIQUE(user_id, product_id, variant)
        );

        CREATE TABLE IF NOT EXISTS coupons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL UNIQUE,
            discount_pct INTEGER NOT NULL CHECK(discount_pct BETWEEN 1 AND 50),
            min_subtotal_cents INTEGER NOT NULL DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1,
            expires_at TEXT
        );

        CREATE TABLE IF NOT EXISTS gift_cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL UNIQUE,
            value_cents INTEGER NOT NULL CHECK(value_cents > 0),
            redeemed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
            redeemed_at TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS wallet_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            txn_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            txn_type TEXT NOT NULL CHECK(txn_type IN ('topup', 'purchase', 'refund', 'gift_card', 'loyalty', 'promo', 'payout')),
            amount_cents INTEGER NOT NULL,
            balance_after_cents INTEGER NOT NULL,
            reference TEXT NOT NULL,
            note TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            subtotal_cents INTEGER NOT NULL,
            discount_cents INTEGER NOT NULL DEFAULT 0,
            shipping_cents INTEGER NOT NULL DEFAULT 0,
            tax_cents INTEGER NOT NULL,
            total_cents INTEGER NOT NULL,
            coupon_code TEXT,
            payment_method TEXT NOT NULL,
            payment_last4 TEXT,
            payment_ref TEXT NOT NULL,
            payment_status TEXT NOT NULL DEFAULT 'paid',
            status TEXT NOT NULL DEFAULT 'paid',
            carrier_code TEXT NOT NULL DEFAULT 'apex_express',
            tracking_no TEXT NOT NULL,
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
            seller_id INTEGER REFERENCES sellers(id) ON DELETE SET NULL,
            product_name TEXT NOT NULL,
            variant TEXT NOT NULL DEFAULT 'Standard',
            unit_price_cents INTEGER NOT NULL,
            qty INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS refunds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            refund_uid TEXT NOT NULL UNIQUE,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            amount_cents INTEGER NOT NULL CHECK(amount_cents > 0),
            reason TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'refund' CHECK(kind IN ('refund', 'return', 'replacement')),
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
            reviewed_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS shipments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tracking_no TEXT NOT NULL,
            order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
            carrier_name TEXT NOT NULL,
            milestone TEXT NOT NULL,
            location TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sub_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            plan_code TEXT NOT NULL,
            plan_name TEXT NOT NULL,
            billing_cycle TEXT NOT NULL CHECK(billing_cycle IN ('monthly', 'annual')),
            price_cents INTEGER NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('trialing', 'active', 'cancelled')),
            auto_renew INTEGER NOT NULL DEFAULT 1,
            payment_ref TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS seller_payouts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            payout_uid TEXT NOT NULL UNIQUE,
            seller_id INTEGER NOT NULL REFERENCES sellers(id) ON DELETE CASCADE,
            amount_cents INTEGER NOT NULL,
            commission_cents INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'completed',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS crm_leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_uid TEXT NOT NULL UNIQUE,
            org_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
            owner_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            company TEXT NOT NULL,
            contact_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            value_cents INTEGER NOT NULL DEFAULT 0,
            stage TEXT NOT NULL DEFAULT 'new',
            notes TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS erp_vendors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vendor_uid TEXT NOT NULL UNIQUE,
            org_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            contact_email TEXT NOT NULL,
            lead_time_days INTEGER NOT NULL DEFAULT 7,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS erp_purchase_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            po_uid TEXT NOT NULL UNIQUE,
            org_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
            vendor_id INTEGER NOT NULL REFERENCES erp_vendors(id) ON DELETE CASCADE,
            product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
            created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
            qty INTEGER NOT NULL CHECK(qty > 0),
            unit_cost_cents INTEGER NOT NULL CHECK(unit_cost_cents >= 0),
            total_cents INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending_approval',
            approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            org_id INTEGER REFERENCES organizations(id) ON DELETE SET NULL,
            order_id INTEGER REFERENCES orders(id) ON DELETE SET NULL,
            ticket_id INTEGER,
            stored_name TEXT NOT NULL UNIQUE,
            original_name TEXT NOT NULL,
            mime_type TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            purpose TEXT NOT NULL,
            visibility TEXT NOT NULL DEFAULT 'private',
            share_token TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS support_tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            assigned_to INTEGER REFERENCES users(id) ON DELETE SET NULL,
            subject TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'normal',
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open', 'in_progress', 'escalated', 'resolved', 'closed')),
            rating INTEGER,
            feedback TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS ticket_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL REFERENCES support_tickets(id) ON DELETE CASCADE,
            author_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            body TEXT NOT NULL,
            is_internal INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notif_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            link_url TEXT,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS notification_prefs (
            user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            email_enabled INTEGER NOT NULL DEFAULT 1,
            sms_enabled INTEGER NOT NULL DEFAULT 0,
            push_enabled INTEGER NOT NULL DEFAULT 1,
            order_alerts INTEGER NOT NULL DEFAULT 1,
            payment_alerts INTEGER NOT NULL DEFAULT 1,
            marketing_enabled INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS assistant_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
            content TEXT NOT NULL,
            sources_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS system_config (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS control_registry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            control_id TEXT NOT NULL UNIQUE,
            feature TEXT NOT NULL,
            requirement TEXT NOT NULL,
            control TEXT NOT NULL,
            cwe TEXT NOT NULL,
            owasp TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'enforced',
            verification TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            actor_user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
            event_type TEXT NOT NULL,
            module TEXT NOT NULL,
            detail TEXT NOT NULL,
            ip_address TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS api_keys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            key_uid TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            label TEXT NOT NULL,
            prefix TEXT NOT NULL,
            key_hash TEXT NOT NULL UNIQUE,
            active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        """
    )

    now = utc_now()

    # Organizations
    if db.execute("SELECT COUNT(*) FROM organizations").fetchone()[0] == 0:
        db.execute(
            "INSERT INTO organizations (org_uid, name, industry, domain, plan_code, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (new_uid("org"), "Northstar Systems Pvt. Ltd.", "Cloud Infrastructure", "northstar.example", "enterprise", now),
        )
        db.execute(
            "INSERT INTO organizations (org_uid, name, industry, domain, plan_code, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (new_uid("org"), "Meridian Commerce Group", "Retail Technology", "meridian.example", "pro", now),
        )

    org_id = db.execute("SELECT id FROM organizations ORDER BY id ASC LIMIT 1").fetchone()[0]

    # Seed role accounts cleanly (strong random password unless env-provided)
    seed_accounts = [
        ("superadmin", os.environ.get("PLATFORM_SUPERADMIN_EMAIL", "superadmin@hpvuln.in"), "Super Administrator", "super_administrator", os.environ.get("PLATFORM_SUPERADMIN_PASSWORD", "")),
        ("admin", os.environ.get("PLATFORM_ADMIN_EMAIL", "admin@hpvuln.in"), "Operations Admin", "administrator", os.environ.get("PLATFORM_ADMIN_PASSWORD", "")),
        ("orgmgr", "manager@hpvuln.in", "Priya Nair", "org_manager", ""),
        ("finance", "finance@hpvuln.in", "Rohan Kulkarni", "finance_manager", ""),
        ("support", "support@hpvuln.in", "Meera Patel", "support_agent", ""),
        ("seller", "seller@hpvuln.in", "Vertex Hardware", "seller", ""),
        ("customer", os.environ.get("PLATFORM_DEMO_EMAIL", "alex@hpvuln.in"), "Alex Rivera", "premium_customer", os.environ.get("PLATFORM_DEMO_PASSWORD", "")),
    ]
    for uname, email, fname, role, env_pw in seed_accounts:
        email_l = email.strip().lower()
        if not db.execute("SELECT 1 FROM users WHERE email = ?", (email_l,)).fetchone():
            pw = env_pw.strip() or secrets.token_urlsafe(12)
            cur = db.execute(
                """
                INSERT INTO users (
                    user_uid, username, email, phone, full_name, password_hash, role, org_id,
                    email_verified, phone_verified, wallet_cents, loyalty_points, is_active, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 1, ?, ?, 1, ?)
                """,
                (
                    new_uid("usr"), uname, email_l, "+919000000001", fname,
                    generate_password_hash(pw), role, None if role in ("customer", "premium_customer") else org_id,
                    50000 if role == "premium_customer" else 0,
                    1200 if role == "premium_customer" else 0,
                    now,
                ),
            )
            uid = cur.lastrowid
            db.execute("INSERT OR IGNORE INTO notification_prefs (user_id) VALUES (?)", (uid,))
            if role in ("super_administrator", "administrator", "premium_customer") and not env_pw.strip():
                print(f"[HP-Enterprise] Initialized {role}: {email_l} | password={pw}", flush=True)

    seller_user = db.execute("SELECT id FROM users WHERE role = 'seller' LIMIT 1").fetchone()
    seller_id = None
    if seller_user:
        srow = db.execute("SELECT id FROM sellers WHERE user_id = ?", (seller_user["id"],)).fetchone()
        if not srow:
            cur = db.execute(
                """
                INSERT INTO sellers (seller_uid, user_id, store_name, business_email, commission_rate, status, balance_cents, created_at)
                VALUES (?, ?, ?, ?, ?, 'approved', 184000, ?)
                """,
                (new_uid("sel"), seller_user["id"], "Vertex Hardware Official", "seller@hpvuln.in", DEFAULT_COMMISSION_RATE, now),
            )
            seller_id = cur.lastrowid
        else:
            seller_id = srow["id"]

    # Seed 12 realistic hardware products + variants
    if db.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
        seed_products = [
            ("encrypted-nvme-vault", "HP-SSD-4TB", "Encrypted NVMe Vault 4TB", "Storage", 34900, 24, "products/ssd.svg", "Flagship",
             "High-speed portable NVMe SSD with machined aluminum heatsink and USB4 throughput.",
             ["2 TB", "4 TB", "8 TB"], {"Capacity": "4 TB", "Interface": "USB4 / NVMe", "Chassis": "Anodized Alloy", "Warranty": "3 Years"}),
            ("sentinel-mesh-router", "HP-RTR-AX9", "Sentinel Wi-Fi 6E Router", "Networking", 27900, 16, "products/router.svg", "Popular",
             "Tri-band business router with VLAN segmentation, WireGuard support, and 2.5GbE uplinks.",
             ["Single Unit", "2-Pack Mesh"], {"Bands": "2.4 / 5 / 6 GHz", "Ports": "2.5GbE WAN + 4x LAN", "VLAN": "IEEE 802.1Q"}),
            ("field-link-verifier", "HP-TST-PRO", "Field Link Verifier Pro", "Diagnostics", 18900, 19, "products/tester.svg", "New",
             "Portable Ethernet and PoE diagnostic unit for rack audits, patch tracing, and cable certification.",
             ["Standard", "With Hard Case"], {"Tests": "Cat6A / PoE++ / TDR", "Display": "OLED", "Battery": "14 Hours"}),
            ("edge-1u-compute", "HP-SRV-1U", "Edge 1U Compute Node", "Infrastructure", 129900, 6, "products/server.svg", "Enterprise",
             "Quiet short-depth 1U compute node engineered for virtualization clusters, analytics, and CI pipelines.",
             ["64 GB ECC", "128 GB ECC"], {"CPU": "16-Core Server", "Memory": "64 GB DDR5 ECC", "NIC": "Dual 10GbE SFP+"}),
            ("clarity-4k-display", "HP-MON-32", "Clarity 32\" 4K Display", "Workstation", 79900, 11, "products/monitor.svg", None,
             "Color-calibrated 32-inch IPS studio monitor with USB-C 96W power delivery and built-in KVM.",
             ["Matte Black", "Silver Stand"], {"Resolution": "3840 × 2160", "Panel": "IPS 10-bit", "Refresh": "120 Hz"}),
            ("pulse-mech-keyboard", "HP-KBD-75", "Pulse 75% Keyboard", "Peripherals", 16900, 32, "products/keyboard.svg", None,
             "CNC-machined wireless mechanical keyboard with hot-swap switches and PBT keycaps.",
             ["Tactile", "Linear Silent"], {"Layout": "75% ANSI", "Connection": "USB-C / BT 5.3", "Body": "CNC Aluminum"}),
            ("vector-wireless-mouse", "HP-MOU-X1", "Vector Precision Mouse", "Peripherals", 9900, 40, "products/mouse.svg", None,
             "Lightweight dual-mode mouse featuring 26K optical tracking and silent clicks.",
             ["Obsidian", "Graphite"], {"Sensor": "26,000 DPI", "Weight": "62 g", "Battery": "90 Hours"}),
            ("aegis-anc-headphones", "HP-AUD-ANC", "Aegis ANC Headphones", "Audio", 24900, 22, "products/headphones.svg", "Popular",
             "Hybrid active noise-canceling headset tuned for focused engineering calls and long sessions.",
             ["Midnight", "Slate"], {"ANC": "Hybrid -42 dB", "Battery": "45 Hours", "Driver": "40 mm"}),
            ("optic-4k-webcam", "HP-CAM-4K", "Optic 4K Privacy Webcam", "Peripherals", 13900, 27, "products/webcam.svg", None,
             "Ultra-HD conferencing camera with physical sliding shutter and dual beamforming mics.",
             ["Standard", "With Tripod"], {"Video": "4K 30fps HDR", "Shutter": "Physical Slide", "Audio": "Stereo"}),
            ("matrix-tb4-dock", "HP-HUB-TB4", "Matrix Thunderbolt 4 Dock", "Accessories", 21900, 18, "products/hub.svg", None,
             "Single-cable 12-port dock supporting dual 4K displays, 2.5GbE Ethernet, and 98W charging.",
             ["98W PD", "130W Studio"], {"Host": "Thunderbolt 4", "Ethernet": "2.5GbE", "Ports": "12 Total"}),
            ("vault-laptop-sleeve", "HP-SLV-16", "Vault Laptop Sleeve 16\"", "Accessories", 7900, 45, "products/sleeve.svg", "New",
             "Weather-resistant padded sleeve crafted from ballistic nylon with magnetic closure.",
             ["14-inch", "16-inch"], {"Exterior": "Ballistic Nylon", "Lining": "Microfiber", "Closure": "Magnetic"}),
            ("chronos-watch", "HP-WTC-S2", "Chronos Titanium Watch", "Accessories", 29900, 14, "products/watch.svg", None,
             "Sapphire-glass titanium smartwatch with NFC badge support and 10-day battery life.",
             ["42 mm", "46 mm"], {"Case": "Grade-5 Titanium", "Lens": "Sapphire", "Battery": "10 Days"}),
        ]
        for slug, sku, name, cat, price, stock, img, badge, desc, variants, specs in seed_products:
            db.execute(
                """
                INSERT INTO products (
                    product_uid, seller_id, slug, sku, name, category, price_cents, stock,
                    image, badge, description, variants_json, specs_json, approval_status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', ?)
                """,
                (new_uid("prd"), seller_id, slug, sku, name, cat, price, stock, img, badge, desc, json.dumps(variants), json.dumps(specs), now),
            )

    # Coupons & gift cards
    if db.execute("SELECT COUNT(*) FROM coupons").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO coupons (code, discount_pct, min_subtotal_cents, active, expires_at) VALUES (?, ?, ?, 1, ?)",
            [("WELCOME10", 10, 5000, "2027-12-31"), ("CLOUD20", 20, 25000, "2027-12-31"), ("BUNDLE15", 15, 15000, "2027-12-31")],
        )
    if db.execute("SELECT COUNT(*) FROM gift_cards").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO gift_cards (code, value_cents, created_at) VALUES (?, ?, ?)",
            [("HPV-GIFT-5000", 5000, now), ("HPV-GIFT-10000", 10000, now)],
        )

    # CRM Leads & ERP Vendors / POs
    if db.execute("SELECT COUNT(*) FROM crm_leads").fetchone()[0] == 0:
        owner = db.execute("SELECT id FROM users WHERE role = 'org_manager' LIMIT 1").fetchone()
        oid = owner["id"] if owner else None
        leads = [
            ("Helios Logistics", "Ananya Rao", "ananya@helios.example", "+919848011223", 480000, "proposal", "Fleet hardware + Cloud Pro rollout"),
            ("Deccan FinTech", "Karthik Menon", "karthik@deccan.example", "+919848044556", 920000, "qualified", "Enterprise Suite evaluation"),
            ("Solstice Media", "Neha Verma", "neha@solstice.example", "+919848077889", 180000, "contacted", "Studio displays & TB4 docks"),
        ]
        for co, cn, em, ph, val, stg, nt in leads:
            db.execute(
                "INSERT INTO crm_leads (lead_uid, org_id, owner_id, company, contact_name, email, phone, value_cents, stage, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (new_uid("led"), org_id, oid, co, cn, em, ph, val, stg, nt, now),
            )

    if db.execute("SELECT COUNT(*) FROM erp_vendors").fetchone()[0] == 0:
        cur = db.execute(
            "INSERT INTO erp_vendors (vendor_uid, org_id, name, category, contact_email, lead_time_days, created_at) VALUES (?, ?, ?, ?, ?, 5, ?)",
            (new_uid("vnd"), org_id, "SiliconWorks Supply", "Compute & Storage", "orders@siliconworks.example", now),
        )
        v1 = cur.lastrowid
        db.execute(
            "INSERT INTO erp_vendors (vendor_uid, org_id, name, category, contact_email, lead_time_days, created_at) VALUES (?, ?, ?, ?, ?, 8, ?)",
            (new_uid("vnd"), org_id, "Kinetix Peripherals", "Workstation Gear", "supply@kinetix.example", now),
        )
        p1 = db.execute("SELECT id, price_cents FROM products LIMIT 1").fetchone()
        if p1:
            unit_cost = int(p1["price_cents"] * 0.6)
            db.execute(
                "INSERT INTO erp_purchase_orders (po_uid, org_id, vendor_id, product_id, qty, unit_cost_cents, total_cents, status, created_at) VALUES (?, ?, ?, ?, 15, ?, ?, 'pending_approval', ?)",
                (new_uid("po"), org_id, v1, p1["id"], unit_cost, unit_cost * 15, now),
            )

    # Sample product reviews
    if db.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 0:
        cust = db.execute("SELECT id FROM users WHERE role = 'premium_customer' LIMIT 1").fetchone()
        first_prods = db.execute("SELECT id FROM products ORDER BY id ASC LIMIT 4").fetchall()
        if cust:
            sample_reviews = [
                (5, "Rock-solid build quality and whisper-quiet thermals under heavy transfers."),
                (5, "Clean VLAN setup and zero dropped packets across the entire floor."),
                (4, "Accurate PoE++ readouts. Saved hours tracing our patch panel."),
                (5, "Compact 1U chassis fits our branch rack effortlessly."),
            ]
            for pr, (rating, comment) in zip(first_prods, sample_reviews):
                db.execute(
                    "INSERT INTO reviews (product_id, user_id, rating, comment, status, created_at) VALUES (?, ?, ?, ?, 'visible', ?)",
                    (pr["id"], cust["id"], rating, comment, now),
                )

    # System configuration
    if db.execute("SELECT COUNT(*) FROM system_config").fetchone()[0] == 0:
        cfg = [
            ("otp_provider_mode", os.environ.get("OTP_PROVIDER_MODE", "sandbox")),
            ("free_shipping_threshold_cents", "15000"),
            ("tax_rate_pct", "18"),
            ("seller_commission_pct", "10"),
            ("maintenance_banner", "off"),
        ]
        db.executemany("INSERT INTO system_config (key, value, updated_at) VALUES (?, ?, ?)", [(k, v, now) for k, v in cfg])

    # Internal Control Registry (maintainer-only, never surfaced in public UI)
    if db.execute("SELECT COUNT(*) FROM control_registry").fetchone()[0] == 0:
        controls = [
            ("CTL-001", "Authentication & Passwords", "Salted adaptive password hashing & policy enforcement", "Werkzeug scrypt hashing, min 8 chars with letter+number, session rotation on password change", "CWE-916", "A07:2021", "enforced", "Unit & integration checks"),
            ("CTL-002", "SQL Data Access", "Prevent untrusted input from altering SQL structure", "Parameterized sqlite3 placeholders across all queries", "CWE-89", "A03:2021", "enforced", "Static scan & API test"),
            ("CTL-003", "Object Ownership", "Enforce user/org scoping on orders, documents, tickets, addresses", "Server-side user_id/role verification on every route and download", "CWE-639", "A01:2021", "enforced", "Negative authorization test"),
            ("CTL-004", "Role-Based Access Control", "Enforce 10-role permissions server-side", "perm_required decorator reading live DB role & active state", "CWE-269", "A01:2021", "enforced", "RBAC matrix test"),
            ("CTL-005", "State-Changing Requests", "Protect all POST forms against cross-site forgery", "Per-session CSPRNG CSRF token verified with hmac.compare_digest", "CWE-352", "A01:2021", "enforced", "Missing-token 400 test"),
            ("CTL-006", "Output Encoding & CSP", "Prevent script injection in rendered views", "Jinja2 autoescaping + strict CSP without unsafe-inline scripts", "CWE-79", "A03:2021", "enforced", "Header & template audit"),
            ("CTL-007", "File Uploads", "Restrict upload types, sizes, storage location, and access", "Allowlist extensions, magic-byte check, 5 MB cap, UUID filenames outside static/, auth download", "CWE-434", "A04:2021", "enforced", "Magic-byte rejection test"),
            ("CTL-008", "Payment & Cart Integrity", "Never trust client-supplied prices or totals", "Server-side price lookup, atomic stock decrement, Luhn check (no PAN storage)", "CWE-602", "A04:2021", "enforced", "Checkout total recalculation"),
            ("CTL-009", "OTP & MFA Lifecycle", "Protect one-time codes from reuse, leakage, or brute force", "SHA-256 hashed OTPs, 5-min expiry, attempt cap, allowlisted delivery, RFC 6238 TOTP", "CWE-307", "A07:2021", "enforced", "OTP expiry & lockout test"),
            ("CTL-010", "Browser & Transport Hardening", "Protect framing, MIME handling, cookies, and CORS", "DENY framing, nosniff, Referrer-Policy, HSTS, HttpOnly/SameSite/Secure cookies, explicit CORS allowlist", "CWE-693", "A05:2021", "enforced", "Live curl header audit"),
        ]
        db.executemany(
            "INSERT INTO control_registry (control_id, feature, requirement, control, cwe, owasp, status, verification) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            controls,
        )

    # Detach self-registered customer/premium_customer accounts from the seeded demo org
    default_org = db.execute("SELECT id FROM organizations WHERE name = 'Northstar Systems Pvt. Ltd.' LIMIT 1").fetchone()
    if default_org:
        db.execute(
            "UPDATE users SET org_id = NULL WHERE org_id = ? AND role IN ('customer', 'premium_customer')",
            (default_org["id"],),
        )

    db.commit()
    db.close()

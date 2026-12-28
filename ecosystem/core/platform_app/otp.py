import base64
import hashlib
import hmac
import os
import secrets
import smtplib
import struct
import time
from email.message import EmailMessage
from urllib.parse import quote

from .config import utc_now
from .db import audit, new_uid, notify

OTP_TTL_SECONDS = 300
OTP_MAX_ATTEMPTS = 5
OTP_RESEND_COOLDOWN = 30


def _hash_otp(code: str, challenge_uid: str) -> str:
    salt = os.environ.get("OTP_HASH_SALT", "hpvuln-otp-salt-v1").encode("utf-8")
    msg = f"{challenge_uid}:{code.strip()}".encode("utf-8")
    return hmac.new(salt, msg, hashlib.sha256).hexdigest()


def _is_allowlisted(destination: str) -> bool:
    raw = os.environ.get("OTP_RECIPIENT_ALLOWLIST", "").strip()
    if not raw:
        return False
    allowed = {item.strip().lower() for item in raw.split(",") if item.strip()}
    return destination.strip().lower() in allowed


def _send_smtp(destination: str, subject: str, body: str) -> bool:
    host = os.environ.get("SMTP_HOST", "").strip()
    if not host or not _is_allowlisted(destination):
        return False
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("SMTP_FROM", "no-reply@hp-enterprise.in").strip()

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = destination
    msg.set_content(body)
    try:
        with smtplib.SMTP(host, port, timeout=8) as smtp:
            smtp.starttls()
            if user and password:
                smtp.login(user, password)
            smtp.send_message(msg)
        return True
    except Exception:
        return False


def create_otp_challenge(db, user_id: int | None, channel: str, purpose: str, destination: str) -> tuple[str | None, str | None, str]:
    """
    Create a single-use, expiring, SHA-256 HMAC-hashed OTP challenge.
    Never returns the plaintext OTP value to HTTP callers or production logs.
    Returns (challenge_uid, error_message, delivery_mode).
    """
    dest = (destination or "").strip()
    if not dest:
        return None, "Destination address is required.", "none"

    now_ts = time.time()
    recent = db.execute(
        """
        SELECT created_at, expires_at FROM otp_challenges
        WHERE destination = ? AND purpose = ? AND channel = ?
        ORDER BY id DESC LIMIT 1
        """,
        (dest.lower(), purpose, channel),
    ).fetchone()
    if recent and (recent["expires_at"] - OTP_TTL_SECONDS + OTP_RESEND_COOLDOWN) > now_ts:
        return None, "Please wait 30 seconds before requesting another verification code.", "cooldown"

    code = f"{secrets.randbelow(900000) + 100000}"
    challenge_uid = new_uid("otp")
    code_hash = _hash_otp(code, challenge_uid)

    # Invalidate any older active challenges for the same destination & purpose
    db.execute(
        "UPDATE otp_challenges SET used = 1 WHERE destination = ? AND purpose = ? AND channel = ? AND used = 0",
        (dest.lower(), purpose, channel),
    )
    db.execute(
        """
        INSERT INTO otp_challenges (
            challenge_uid, user_id, channel, purpose, destination, code_hash,
            attempts, used, expires_at, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, 0, 0, ?, ?)
        """,
        (challenge_uid, user_id, channel, purpose, dest.lower(), code_hash, now_ts + OTP_TTL_SECONDS, utc_now()),
    )

    mode_cfg = db.execute("SELECT value FROM system_config WHERE key = 'otp_provider_mode'").fetchone()
    provider_mode = (mode_cfg["value"] if mode_cfg else os.environ.get("OTP_PROVIDER_MODE", "sandbox")).strip().lower()

    delivery_mode = "sandbox"
    if provider_mode == "live" and channel == "email":
        sent = _send_smtp(
            dest,
            "HP-Enterprise Verification Code",
            f"Your HP-Enterprise verification code is valid for 5 minutes.\nPurpose: {purpose}\nReference: {challenge_uid}",
        )
        delivery_mode = "smtp" if sent else "sandbox"
    elif provider_mode == "live" and channel == "sms":
        # Live SMS gateway integration is gated behind allowlist + external webhook configuration.
        delivery_mode = "gateway_pending" if _is_allowlisted(dest) else "sandbox"

    if user_id and delivery_mode == "sandbox":
        notify(
            db,
            user_id,
            "account",
            f"Verification Requested ({channel.upper()})",
            f"A {purpose.replace('_', ' ')} challenge ({challenge_uid[:12]}) was created in {delivery_mode} mode and expires in 5 minutes.",
            "/notifications",
        )

    audit(db, user_id, "otp_issued", "auth", f"Issued {channel}/{purpose} challenge {challenge_uid} via {delivery_mode}")
    return challenge_uid, None, delivery_mode


def verify_otp_challenge(db, challenge_uid: str, code: str, expected_purpose: str, user_id: int | None = None) -> tuple[bool, str | None, int | None]:
    """Verify an OTP challenge with attempt cap, expiration, session binding, and replay protection."""
    row = db.execute(
        "SELECT * FROM otp_challenges WHERE challenge_uid = ? AND purpose = ?",
        ((challenge_uid or "").strip(), expected_purpose),
    ).fetchone()
    if not row:
        return False, "Verification session not found or expired.", None
    if user_id is not None and row["user_id"] is not None and row["user_id"] != user_id:
        return False, "Verification code does not match the active account.", None
    if row["used"]:
        return False, "This verification code has already been used.", None
    if time.time() > float(row["expires_at"]):
        db.execute("UPDATE otp_challenges SET used = 1 WHERE id = ?", (row["id"],))
        return False, "This verification code has expired. Please request a new one.", None
    if row["attempts"] >= OTP_MAX_ATTEMPTS:
        db.execute("UPDATE otp_challenges SET used = 1 WHERE id = ?", (row["id"],))
        return False, "Too many invalid attempts. Please request a new code.", None

    candidate_hash = _hash_otp((code or "").strip(), row["challenge_uid"])
    if not hmac.compare_digest(row["code_hash"], candidate_hash):
        db.execute("UPDATE otp_challenges SET attempts = attempts + 1 WHERE id = ?", (row["id"],))
        remaining = max(0, OTP_MAX_ATTEMPTS - (row["attempts"] + 1))
        audit(db, row["user_id"], "otp_failed", "auth", f"Invalid OTP attempt on {row['challenge_uid']}")
        return False, f"Invalid verification code. {remaining} attempts remaining.", None

    db.execute("UPDATE otp_challenges SET used = 1 WHERE id = ?", (row["id"],))
    audit(db, row["user_id"], "otp_verified", "auth", f"Verified {row['channel']}/{expected_purpose} {row['challenge_uid']}")
    return True, None, row["user_id"]


# ── Pure-Python RFC 6238 TOTP (Authenticator Apps) ───────────────────────────
def generate_totp_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _totp_code(secret_b32: str, counter: int, digits: int = 6) -> str:
    padded = secret_b32.strip().upper()
    padded += "=" * ((8 - len(padded) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset:offset + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return f"{code_int:0{digits}d}"


def verify_totp(secret_b32: str | None, token: str, window: int = 1) -> bool:
    clean = (token or "").strip().replace(" ", "")
    if not secret_b32 or not clean.isdigit() or len(clean) != 6:
        return False
    counter = int(time.time()) // 30
    for delta in range(-window, window + 1):
        if hmac.compare_digest(_totp_code(secret_b32, counter + delta), clean):
            return True
    return False


def totp_uri(secret_b32: str, email: str, issuer: str = "HP-Enterprise") -> str:
    label = quote(f"{issuer}:{email}")
    return f"otpauth://totp/{label}?secret={secret_b32}&issuer={quote(issuer)}&digits=6&period=30"

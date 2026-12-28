import os
import secrets
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

DATA_DIR = os.environ.get("PLATFORM_DATA_DIR", "/data")
if not os.path.isdir(DATA_DIR) or not os.access(DATA_DIR, os.W_OK):
    DATA_DIR = os.path.join(BASE_DIR, "_local_data")
os.makedirs(DATA_DIR, exist_ok=True)

DATABASE_PATH = os.environ.get("DATABASE_PATH", os.path.join(DATA_DIR, "hpvuln_platform.db"))
UPLOAD_DIR = os.environ.get("UPLOAD_DIR", os.path.join(DATA_DIR, "platform_uploads"))
os.makedirs(UPLOAD_DIR, exist_ok=True)

ASSET_VERSION = "20261228d"
CANONICAL_ORIGIN = os.environ.get("CANONICAL_ORIGIN", "https://hpvuln.in").rstrip("/")
TAX_RATE = 0.18
DEFAULT_COMMISSION_RATE = 0.10
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_ORIGINS = frozenset(
    o.strip().rstrip("/")
    for o in os.environ.get("ALLOWED_ORIGINS", "").split(",")
    if o.strip()
)

IMAGE_EXTS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}
DOC_EXTS = {
    **IMAGE_EXTS,
    ".pdf": "application/pdf",
    ".csv": "text/csv",
    ".json": "application/json",
    ".txt": "text/plain",
}

# ── 10 Enterprise Roles & Permission Matrix ──────────────────────────────────
ROLE_HIERARCHY = [
    "guest",
    "customer",
    "premium_customer",
    "seller",
    "support_agent",
    "finance_manager",
    "moderator",
    "org_manager",
    "administrator",
    "super_administrator",
]

ROLE_LABELS = {
    "guest": "Guest",
    "customer": "Customer",
    "premium_customer": "Premium Customer",
    "seller": "Seller",
    "support_agent": "Support Agent",
    "finance_manager": "Finance Manager",
    "moderator": "Moderator",
    "org_manager": "Organization Manager",
    "administrator": "Administrator",
    "super_administrator": "Super Administrator",
}

ROLE_PERMISSIONS = {
    "guest": frozenset(["catalog.read"]),
    "customer": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own",
    ]),
    "premium_customer": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own", "premium.features",
    ]),
    "seller": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own", "seller.manage",
    ]),
    "support_agent": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own", "support.agent", "users.read",
    ]),
    "finance_manager": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own", "finance.manage", "orders.read_all", "reports.read",
    ]),
    "moderator": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own", "catalog.moderate", "reviews.moderate",
    ]),
    "org_manager": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own", "org.manage", "crm.manage", "erp.manage", "reports.read",
    ]),
    "administrator": frozenset([
        "catalog.read", "cart.use", "orders.own", "wallet.own", "support.own",
        "docs.own", "assistant.use", "notifications.own", "premium.features",
        "seller.manage", "support.agent", "finance.manage", "orders.read_all",
        "catalog.moderate", "reviews.moderate", "org.manage", "crm.manage",
        "erp.manage", "reports.read", "users.read", "users.manage", "admin.access",
        "audit.read",
    ]),
    "super_administrator": frozenset(["*"]),
}

SUBSCRIPTION_PLANS = {
    "free": {
        "code": "free",
        "name": "Free Starter",
        "monthly_cents": 0,
        "annual_cents": 0,
        "trial_days": 0,
        "tagline": "Essential marketplace access, order tracking, and standard support.",
        "features": [
            "Full marketplace & wishlist access",
            "Standard wallet & order history",
            "5 document uploads (up to 5 MB each)",
            "Community & email support",
        ],
    },
    "basic": {
        "code": "basic",
        "name": "Cloud Basic",
        "monthly_cents": 2900,
        "annual_cents": 27840,
        "trial_days": 14,
        "tagline": "Ideal for independent professionals and growing teams.",
        "features": [
            "14-day free trial included",
            "2-year extended hardware warranty",
            "5% recurring store discount",
            "Up to 100 document files & CSV exports",
            "Priority email support",
        ],
    },
    "pro": {
        "code": "pro",
        "name": "Cloud Pro",
        "monthly_cents": 7900,
        "annual_cents": 75840,
        "trial_days": 14,
        "tagline": "Full business dashboard, CRM/ERP tools, and express shipping.",
        "features": [
            "14-day free trial included",
            "10% recurring store discount & free express shipping",
            "Full CRM, ERP & AI Business Assistant access",
            "REST & GraphQL developer API quotas",
            "3-year hardware replacement guarantee",
        ],
        "recommended": True,
    },
    "enterprise": {
        "code": "enterprise",
        "name": "Enterprise Suite",
        "monthly_cents": 19900,
        "annual_cents": 191040,
        "trial_days": 30,
        "tagline": "Multi-team governance, consolidated invoicing, and dedicated support.",
        "features": [
            "30-day pilot evaluation period",
            "Unlimited organization members & roles",
            "15% volume procurement pricing",
            "Custom ERP approvals & reporting",
            "Dedicated account manager",
        ],
    },
}

VALID_ORDER_STATUSES = (
    "pending", "paid", "processing", "packed", "shipped",
    "in_transit", "delivered", "cancelled", "return_requested", "returned", "refunded",
)

CARRIERS = [
    ("apex_express", "Apex Express Air", 0, "2-3 business days"),
    ("metro_freight", "Metro Freight Ground", 900, "4-6 business days"),
    ("priority_nextday", "Priority Next-Day", 2400, "Next business day"),
]

TICKET_PRIORITIES = ("low", "normal", "high", "urgent")
TICKET_CATEGORIES = ("orders", "billing", "account", "technical", "seller", "logistics")
LEAD_STAGES = ("new", "contacted", "qualified", "proposal", "won", "lost")
PO_STATUSES = ("draft", "pending_approval", "approved", "ordered", "received", "rejected")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def load_secret_key() -> str:
    env_key = os.environ.get("PLATFORM_SECRET_KEY", "").strip() or os.environ.get("SHOP_SECRET_KEY", "").strip()
    if len(env_key) >= 32:
        return env_key
    key_file = os.path.join(DATA_DIR, ".platform_secret_key")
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


def has_permission(role: str | None, perm: str) -> bool:
    if not role:
        return perm in ROLE_PERMISSIONS["guest"]
    perms = ROLE_PERMISSIONS.get(role, frozenset())
    return "*" in perms or perm in perms


def format_money(cents: int | None) -> str:
    val = int(cents or 0)
    return f"${val / 100:,.2f}"

import hashlib
import re
import secrets

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from .config import CANONICAL_ORIGIN, SUBSCRIPTION_PLANS, has_permission, utc_now
from .db import audit, current_user, get_db, login_required, new_uid, require_csrf

bp = Blueprint("api", __name__)


def _api_user():
    """Authenticate via active session cookie OR Bearer API key (SHA-256 matched)."""
    user = current_user()
    if user:
        return user
    auth_hdr = request.headers.get("Authorization") or ""
    if auth_hdr.startswith("Bearer "):
        token = auth_hdr[7:].strip()
        if token.startswith("hpv_live_") and len(token) >= 24:
            k_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
            db = get_db()
            row = db.execute(
                """
                SELECT u.id, u.user_uid, u.username, u.email, u.full_name, u.role, u.org_id,
                       u.wallet_cents, u.loyalty_points, u.email_verified, u.phone_verified, u.mfa_enabled
                FROM api_keys k JOIN users u ON u.id = k.user_id
                WHERE k.key_hash = ? AND k.active = 1 AND u.is_active = 1 AND u.is_suspended = 0
                """,
                (k_hash,),
            ).fetchone()
            return row
    return None


@bp.route("/developers", methods=["GET", "POST"])
@bp.route("/developer", methods=["GET", "POST"])
def developers():
    user = current_user()
    db = get_db()
    new_key = None
    if request.method == "POST":
        require_csrf()
        if not user:
            return redirect(url_for("auth.login", next="/developers"))
        action = request.form.get("action") or "create"
        if action == "create":
            label = (request.form.get("label") or "Workspace Key").strip()[:50]
            raw_key = f"hpv_live_{secrets.token_urlsafe(24)}"
            k_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
            prefix = raw_key[:16]
            db.execute(
                "INSERT INTO api_keys (key_uid, user_id, label, prefix, key_hash, active, created_at) VALUES (?, ?, ?, ?, ?, 1, ?)",
                (new_uid("key"), user["id"], label, prefix, k_hash, utc_now()),
            )
            audit(db, user["id"], "api_key_created", "api", f"Created key {label} ({prefix}...)")
            db.commit()
            new_key = raw_key
            flash("API key generated. Copy it now — it will not be shown again.", "success")
        elif action == "revoke":
            key_uid = (request.form.get("key_uid") or "").strip()
            db.execute("UPDATE api_keys SET active = 0 WHERE key_uid = ? AND user_id = ?", (key_uid, user["id"]))
            db.commit()
            flash("API key revoked.", "info")

    keys = db.execute("SELECT key_uid, label, prefix, active, created_at FROM api_keys WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall() if user else []
    return render_template("api/developers.html", keys=keys, new_key=new_key)


@bp.route("/api/v1/health")
def api_health():
    return jsonify({"status": "ok", "version": "1.0.0", "service": "hp-enterprise-core"})


@bp.route("/api/v1/products")
def api_products():
    db = get_db()
    cat = (request.args.get("category") or "").strip()
    q = (request.args.get("q") or "").strip()
    sql = "SELECT product_uid, slug, sku, name, category, price_cents, stock, badge, description FROM products WHERE approval_status = 'approved'"
    params = []
    if cat:
        sql += " AND LOWER(category) = LOWER(?)"
        params.append(cat)
    if q:
        like = f"%{q}%"
        sql += " AND (name LIKE ? OR description LIKE ? OR sku LIKE ?)"
        params.extend([like, like, like])
    sql += " ORDER BY id ASC LIMIT 100"
    rows = [dict(r) for r in db.execute(sql, params).fetchall()]
    return jsonify({"count": len(rows), "items": rows})


@bp.route("/api/v1/products/<slug>")
def api_product_detail(slug: str):
    db = get_db()
    row = db.execute("SELECT product_uid, slug, sku, name, category, price_cents, stock, badge, description FROM products WHERE slug = ? AND approval_status = 'approved'", (slug,)).fetchone()
    if not row:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(dict(row))


@bp.route("/api/v1/plans")
def api_plans():
    return jsonify({"plans": list(SUBSCRIPTION_PLANS.values())})


@bp.route("/api/v1/me")
def api_me():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    return jsonify({
        "user_uid": user["user_uid"],
        "username": user["username"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
        "wallet_cents": user["wallet_cents"],
        "loyalty_points": user["loyalty_points"],
    })


@bp.route("/api/v1/orders")
def api_orders():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    db = get_db()
    rows = [
        dict(r) for r in db.execute(
            "SELECT order_uid, subtotal_cents, discount_cents, shipping_cents, tax_cents, total_cents, status, payment_status, tracking_no, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 50",
            (user["id"],),
        ).fetchall()
    ]
    return jsonify({"count": len(rows), "items": rows})


@bp.route("/api/v1/wallet")
def api_wallet():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    db = get_db()
    txns = [dict(r) for r in db.execute("SELECT txn_uid, txn_type, amount_cents, balance_after_cents, reference, note, created_at FROM wallet_transactions WHERE user_id = ? ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()]
    return jsonify({"wallet_cents": user["wallet_cents"], "loyalty_points": user["loyalty_points"], "transactions": txns})


@bp.route("/api/v1/subscriptions")
def api_subscriptions():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    db = get_db()
    subs = [dict(r) for r in db.execute("SELECT sub_uid, plan_code, plan_name, billing_cycle, price_cents, status, auto_renew, created_at FROM subscriptions WHERE user_id = ? ORDER BY id DESC LIMIT 10", (user["id"],)).fetchall()]
    return jsonify({"items": subs})


@bp.route("/api/v1/tickets")
def api_tickets():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT ticket_uid, subject, category, priority, status, created_at, updated_at FROM support_tickets WHERE user_id = ? ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()]
    return jsonify({"count": len(rows), "items": rows})


@bp.route("/api/v1/notifications")
def api_notifications():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT notif_uid, category, title, message, link_url, is_read, created_at FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()]
    return jsonify({"count": len(rows), "items": rows})


@bp.route("/api/v1/crm/leads")
def api_crm_leads():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    if not has_permission(user["role"], "crm.manage"):
        return jsonify({"error": "Forbidden"}), 403
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT lead_uid, company, contact_name, email, value_cents, stage, created_at FROM crm_leads WHERE org_id = ? ORDER BY id DESC", (user["org_id"],)).fetchall()]
    return jsonify({"count": len(rows), "items": rows})


@bp.route("/api/v1/erp/orders")
def api_erp_orders():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    if not has_permission(user["role"], "erp.manage"):
        return jsonify({"error": "Forbidden"}), 403
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT po_uid, qty, unit_cost_cents, total_cents, status, created_at FROM erp_purchase_orders WHERE org_id = ? ORDER BY id DESC", (user["org_id"],)).fetchall()]
    return jsonify({"count": len(rows), "items": rows})


@bp.route("/api/v1/admin/summary")
def api_admin_summary():
    user = _api_user()
    if not user:
        return jsonify({"error": "Authentication required"}), 401
    if not has_permission(user["role"], "admin.access"):
        return jsonify({"error": "Forbidden"}), 403
    db = get_db()
    return jsonify({
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "products": db.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        "orders": db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        "tickets_open": db.execute("SELECT COUNT(*) FROM support_tickets WHERE status NOT IN ('resolved','closed')").fetchone()[0],
    })


@bp.route("/api/v1/openapi.json")
def openapi_spec():
    spec = {
        "openapi": "3.1.0",
        "info": {
            "title": "HP-Enterprise Unified API",
            "version": "1.0.0",
            "description": "REST API for HP-Enterprise marketplace, orders, wallet, subscriptions, CRM, ERP, support, and account operations.",
        },
        "servers": [{"url": CANONICAL_ORIGIN}],
        "components": {
            "securitySchemes": {
                "BearerKey": {"type": "http", "scheme": "bearer"},
                "SessionCookie": {"type": "apiKey", "in": "cookie", "name": "session"},
            }
        },
        "paths": {
            "/api/v1/health": {"get": {"summary": "Service health check", "responses": {"200": {"description": "OK"}}}},
            "/api/v1/products": {"get": {"summary": "List approved marketplace products", "parameters": [{"name": "category", "in": "query"}, {"name": "q", "in": "query"}], "responses": {"200": {"description": "Product catalog"}}}},
            "/api/v1/products/{slug}": {"get": {"summary": "Get product by slug", "responses": {"200": {"description": "Product"}, "404": {"description": "Not found"}}}},
            "/api/v1/plans": {"get": {"summary": "List subscription plans", "responses": {"200": {"description": "Plans"}}}},
            "/api/v1/me": {"get": {"summary": "Current authenticated user profile", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Profile"}, "401": {"description": "Unauthorized"}}}},
            "/api/v1/orders": {"get": {"summary": "List current user orders", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Orders"}}}},
            "/api/v1/wallet": {"get": {"summary": "Wallet balance and recent transactions", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Wallet"}}}},
            "/api/v1/subscriptions": {"get": {"summary": "User subscriptions", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Subscriptions"}}}},
            "/api/v1/tickets": {"get": {"summary": "User support tickets", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Tickets"}}}},
            "/api/v1/notifications": {"get": {"summary": "User notifications", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Notifications"}}}},
            "/api/v1/crm/leads": {"get": {"summary": "Organization CRM leads (Org Manager+)", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Leads"}, "403": {"description": "Forbidden"}}}},
            "/api/v1/erp/orders": {"get": {"summary": "Organization ERP purchase orders (Org Manager+)", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Purchase orders"}, "403": {"description": "Forbidden"}}}},
            "/api/v1/admin/summary": {"get": {"summary": "Administrative summary KPIs (Admin+)", "security": [{"BearerKey": []}, {"SessionCookie": []}], "responses": {"200": {"description": "Summary"}, "403": {"description": "Forbidden"}}}},
            "/api/graphql": {"post": {"summary": "Unified GraphQL read endpoint", "responses": {"200": {"description": "GraphQL JSON response"}}}},
        },
    }
    return jsonify(spec)


@bp.route("/api/graphql", methods=["POST"])
def graphql_endpoint():
    """Safe parameterized GraphQL executor supporting catalog, plans, and scoped user queries."""
    payload = request.get_json(silent=True) or {}
    query = str(payload.get("query") or "")
    if not query.strip() or len(query) > 2000:
        return jsonify({"errors": [{"message": "Provide a valid GraphQL query string."}]}), 400

    db = get_db()
    user = _api_user()
    data = {}
    errors = []

    if re.search(r"\bproducts\b", query):
        rows = db.execute("SELECT product_uid, slug, name, category, price_cents, stock FROM products WHERE approval_status = 'approved' ORDER BY id ASC LIMIT 24").fetchall()
        data["products"] = [dict(r) for r in rows]

    if re.search(r"\bplans\b", query):
        data["plans"] = [{"code": p["code"], "name": p["name"], "monthly_cents": p["monthly_cents"], "annual_cents": p["annual_cents"]} for p in SUBSCRIPTION_PLANS.values()]

    if re.search(r"\bviewer\b|\bme\b", query):
        if not user:
            errors.append({"message": "Authentication required for viewer query."})
        else:
            data["viewer"] = {
                "user_uid": user["user_uid"],
                "full_name": user["full_name"],
                "role": user["role"],
                "wallet_cents": user["wallet_cents"],
                "loyalty_points": user["loyalty_points"],
            }

    if re.search(r"\borders\b", query):
        if not user:
            errors.append({"message": "Authentication required for orders query."})
        else:
            rows = db.execute("SELECT order_uid, status, total_cents, tracking_no, created_at FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 20", (user["id"],)).fetchall()
            data["orders"] = [dict(r) for r in rows]

    if re.search(r"\b__schema\b", query):
        data["__schema"] = {
            "queryType": {
                "fields": [
                    {"name": "products", "type": "[Product]"},
                    {"name": "plans", "type": "[Plan]"},
                    {"name": "viewer", "type": "User (authenticated)"},
                    {"name": "orders", "type": "[Order] (authenticated)"},
                ]
            }
        }

    if not data and not errors:
        errors.append({"message": "No supported root field matched. Available fields: products, plans, viewer, orders, __schema."})

    resp = {"data": data}
    if errors:
        resp["errors"] = errors
    return jsonify(resp)

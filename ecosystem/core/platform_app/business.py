import csv
import io
import json
import re
import secrets

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for

from .config import DEFAULT_COMMISSION_RATE, LEAD_STAGES, ROLE_LABELS, has_permission, utc_now
from .db import EMAIL_RE, audit, current_user, get_db, login_required, new_uid, notify, require_csrf

bp = Blueprint("business", __name__)


def _slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s[:48] or f"item-{secrets.token_hex(3)}"


@bp.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    db = get_db()
    order_cnt = db.execute("SELECT COUNT(*) FROM orders WHERE user_id = ?", (user["id"],)).fetchone()[0]
    wish_cnt = db.execute("SELECT COUNT(*) FROM wishlists WHERE user_id = ?", (user["id"],)).fetchone()[0]
    doc_cnt = db.execute("SELECT COUNT(*) FROM documents WHERE user_id = ?", (user["id"],)).fetchone()[0]
    tkt_cnt = db.execute("SELECT COUNT(*) FROM support_tickets WHERE user_id = ? AND status NOT IN ('resolved','closed')", (user["id"],)).fetchone()[0]
    active_sub = db.execute("SELECT plan_name, status, billing_cycle FROM subscriptions WHERE user_id = ? AND status IN ('active','trialing') ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
    recent_orders = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 5", (user["id"],)).fetchall()
    recent_notifs = db.execute("SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 5", (user["id"],)).fetchall()
    seller_row = db.execute("SELECT * FROM sellers WHERE user_id = ?", (user["id"],)).fetchone()
    addr_cnt = db.execute("SELECT COUNT(*) FROM addresses WHERE user_id = ?", (user["id"],)).fetchone()[0]

    # Interactive onboarding & workflow discovery tracker
    workflows = [
        {
            "title": "Identity & Account Protection",
            "done": bool(user["email_verified"] and addr_cnt > 0 and user["mfa_enabled"]),
            "steps": f"Email {'✓' if user['email_verified'] else '○'} → Address {'✓' if addr_cnt else '○'} → MFA {'✓' if user['mfa_enabled'] else '○'}",
            "href": "/account",
            "cta": "Manage Account",
        },
        {
            "title": "Marketplace → Checkout → Invoice",
            "done": order_cnt > 0,
            "steps": f"Catalog → Wishlist ({wish_cnt}) → Cart → Checkout → Orders ({order_cnt})",
            "href": "/marketplace",
            "cta": "Browse Store",
        },
        {
            "title": "Subscription & Wallet Lifecycle",
            "done": active_sub is not None,
            "steps": f"Plan: {active_sub['plan_name'] if active_sub else 'Free Starter'} → Wallet → Loyalty ({user['loyalty_points']} pts)",
            "href": "/subscriptions",
            "cta": "Manage Plan",
        },
        {
            "title": "Seller Studio & Payouts",
            "done": bool(seller_row and seller_row["status"] == "approved"),
            "steps": f"Store status: {seller_row['status'].title() if seller_row else 'Not started'}",
            "href": "/seller",
            "cta": "Open Seller Hub",
        },
        {
            "title": "Documents, Support & Assistant",
            "done": doc_cnt > 0 or tkt_cnt > 0,
            "steps": f"Documents ({doc_cnt}) · Active Tickets ({tkt_cnt}) · AI Assistant",
            "href": "/assistant",
            "cta": "Launch Assistant",
        },
        {
            "title": "Developer REST & GraphQL API",
            "done": bool(db.execute("SELECT 1 FROM api_keys WHERE user_id = ? AND active = 1", (user["id"],)).fetchone()),
            "steps": "API Keys → OpenAPI 3.1 → GraphQL Workspace",
            "href": "/developers",
            "cta": "Open Dev Hub",
        },
    ]
    return render_template(
        "business/dashboard.html",
        role_label=ROLE_LABELS.get(user["role"], user["role"]),
        order_cnt=order_cnt,
        wish_cnt=wish_cnt,
        doc_cnt=doc_cnt,
        tkt_cnt=tkt_cnt,
        active_sub=active_sub,
        recent_orders=recent_orders,
        recent_notifs=recent_notifs,
        workflows=workflows,
    )


@bp.route("/seller", methods=["GET", "POST"])
@login_required
def seller():
    user = current_user()
    db = get_db()
    seller_row = db.execute("SELECT * FROM sellers WHERE user_id = ?", (user["id"],)).fetchone()

    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "apply"
        if action == "apply":
            if seller_row:
                flash("Your seller application is already registered.", "info")
                return redirect(url_for("business.seller"))
            store_name = (request.form.get("store_name") or "").strip()[:80]
            biz_email = (request.form.get("business_email") or user["email"]).strip().lower()
            if len(store_name) < 3 or not EMAIL_RE.match(biz_email):
                flash("Enter a valid store name and business email.", "error")
                return redirect(url_for("business.seller"))
            db.execute(
                """
                INSERT INTO sellers (seller_uid, user_id, store_name, business_email, commission_rate, status, balance_cents, created_at)
                VALUES (?, ?, ?, ?, ?, 'pending', 0, ?)
                """,
                (new_uid("sel"), user["id"], store_name, biz_email, DEFAULT_COMMISSION_RATE, utc_now()),
            )
            audit(db, user["id"], "seller_applied", "seller", f"Applied for store {store_name}")
            db.commit()
            flash("Seller application submitted! Awaiting admin verification.", "success")
            return redirect(url_for("business.seller"))

        if not seller_row or seller_row["status"] != "approved":
            flash("Approved seller status is required for this action.", "error")
            return redirect(url_for("business.seller"))

        if action == "add_product":
            name = (request.form.get("name") or "").strip()[:80]
            category = (request.form.get("category") or "Accessories").strip()[:40]
            desc = (request.form.get("description") or "").strip()[:500]
            try:
                price_cents = int(round(float(request.form.get("price") or "0") * 100))
                stock = int(request.form.get("stock") or "1")
            except ValueError:
                price_cents, stock = 0, 0
            if len(name) < 3 or price_cents < 100 or stock < 0 or len(desc) < 10:
                flash("Provide a valid product name, description, price (>= $1.00), and stock.", "error")
                return redirect(url_for("business.seller"))
            slug = f"{_slugify(name)}-{secrets.token_hex(2)}"
            sku = f"SLR-{secrets.token_hex(3).upper()}"
            image_choices = ("products/ssd.svg", "products/hub.svg", "products/keyboard.svg", "products/mouse.svg", "products/router.svg", "products/webcam.svg")
            img = request.form.get("image") if request.form.get("image") in image_choices else "products/hub.svg"
            db.execute(
                """
                INSERT INTO products (
                    product_uid, seller_id, slug, sku, name, category, price_cents, stock, image,
                    badge, description, variants_json, specs_json, approval_status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Seller', ?, ?, ?, 'pending', ?)
                """,
                (new_uid("prd"), seller_row["id"], slug, sku, name, category, price_cents, stock, img, desc, json.dumps(["Standard"]), json.dumps({"SKU": sku, "Seller": seller_row["store_name"]}), utc_now()),
            )
            audit(db, user["id"], "seller_product_submitted", "seller", f"Submitted product {sku}")
            db.commit()
            flash("Product submitted for catalog approval.", "success")
            return redirect(url_for("business.seller"))

        if action == "request_payout":
            if seller_row["balance_cents"] < 1000:
                flash("Minimum payout balance is $10.00.", "error")
                return redirect(url_for("business.seller"))
            gross = seller_row["balance_cents"]
            comm = int(round(gross * seller_row["commission_rate"]))
            net = gross - comm
            cur = db.execute("UPDATE sellers SET balance_cents = 0 WHERE id = ? AND balance_cents >= ?", (seller_row["id"], gross))
            if cur.rowcount == 0:
                flash("Payout could not be processed.", "error")
                return redirect(url_for("business.seller"))
            p_uid = new_uid("pay")
            db.execute(
                "INSERT INTO seller_payouts (payout_uid, seller_id, amount_cents, commission_cents, status, created_at) VALUES (?, ?, ?, ?, 'completed', ?)",
                (p_uid, seller_row["id"], net, comm, utc_now()),
            )
            db.execute("UPDATE users SET wallet_cents = wallet_cents + ? WHERE id = ?", (net, user["id"]))
            bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (user["id"],)).fetchone()["wallet_cents"]
            db.execute(
                "INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at) VALUES (?, ?, 'payout', ?, ?, ?, ?, ?)",
                (new_uid("txn"), user["id"], net, bal, p_uid, f"Seller payout ({seller_row['store_name']})", utc_now()),
            )
            audit(db, user["id"], "seller_payout", "seller", f"Payout {p_uid} net {net}c")
            db.commit()
            flash(f"Payout of ${net / 100:,.2f} credited to your wallet.", "success")
            return redirect(url_for("business.seller"))

    products = []
    payouts = []
    sales_rows = []
    if seller_row:
        products = db.execute("SELECT * FROM products WHERE seller_id = ? ORDER BY id DESC", (seller_row["id"],)).fetchall()
        payouts = db.execute("SELECT * FROM seller_payouts WHERE seller_id = ? ORDER BY id DESC LIMIT 10", (seller_row["id"],)).fetchall()
        sales_rows = db.execute(
            """
            SELECT oi.*, o.order_uid, o.created_at, o.status FROM order_items oi
            JOIN orders o ON o.id = oi.order_id
            WHERE oi.seller_id = ?
            ORDER BY oi.id DESC LIMIT 20
            """,
            (seller_row["id"],),
        ).fetchall()
    return render_template("business/seller.html", seller=seller_row, products=products, payouts=payouts, sales=sales_rows)


@bp.route("/organization", methods=["GET", "POST"])
@login_required
def organization():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "invite"
        if action == "create_org":
            name = (request.form.get("name") or "").strip()[:80]
            industry = (request.form.get("industry") or "Technology").strip()[:60]
            domain = (request.form.get("domain") or "").strip()[:80]
            if len(name) < 3:
                flash("Organization name must be at least 3 characters.", "error")
                return redirect(url_for("business.organization"))
            cur = db.execute(
                "INSERT INTO organizations (org_uid, name, industry, domain, plan_code, created_at) VALUES (?, ?, ?, ?, 'pro', ?)",
                (new_uid("org"), name, industry, domain or None, utc_now()),
            )
            org_id = cur.lastrowid
            db.execute("UPDATE users SET org_id = ?, role = CASE WHEN role IN ('customer','premium_customer') THEN 'org_manager' ELSE role END WHERE id = ?", (org_id, user["id"]))
            audit(db, user["id"], "org_created", "organization", f"Created organization {name}")
            db.commit()
            flash(f"Organization '{name}' created.", "success")
            return redirect(url_for("business.organization"))

        if action == "invite":
            if not user["org_id"] or not has_permission(user["role"], "org.manage"):
                abort(403, description="Organization management permission is required to invite members.")
            email = (request.form.get("email") or "").strip().lower()
            role = (request.form.get("assigned_role") or "customer").strip()
            if role not in ("customer", "premium_customer", "seller", "support_agent", "finance_manager", "moderator"):
                role = "customer"
            if not EMAIL_RE.match(email):
                flash("Please enter a valid invite email.", "error")
                return redirect(url_for("business.organization"))
            db.execute(
                "INSERT INTO org_invitations (invite_uid, org_id, email, assigned_role, invited_by, status, created_at) VALUES (?, ?, ?, ?, ?, 'pending', ?)",
                (new_uid("inv"), user["org_id"], email, role, user["id"], utc_now()),
            )
            audit(db, user["id"], "org_invited", "organization", f"Invited {email} as {role}")
            db.commit()
            flash(f"Invitation sent to {email} ({ROLE_LABELS.get(role, role)}).", "success")
            return redirect(url_for("business.organization"))

    org = db.execute("SELECT * FROM organizations WHERE id = ?", (user["org_id"],)).fetchone() if user["org_id"] else None
    can_manage = has_permission(user["role"], "org.manage")
    if org and can_manage:
        members = db.execute(
            "SELECT user_uid, full_name, email, role, email_verified, created_at FROM users WHERE org_id = ? ORDER BY id ASC",
            (user["org_id"],),
        ).fetchall()
        invites = db.execute(
            "SELECT * FROM org_invitations WHERE org_id = ? ORDER BY id DESC LIMIT 20",
            (user["org_id"],),
        ).fetchall()
    elif org:
        # Non-managers inside an org only see their own profile row (no peer/staff email disclosure)
        members = db.execute(
            "SELECT user_uid, full_name, email, role, email_verified, created_at FROM users WHERE id = ?",
            (user["id"],),
        ).fetchall()
        invites = []
    else:
        members = []
        invites = []
    return render_template("business/organization.html", org=org, members=members, invites=invites, role_labels=ROLE_LABELS, can_manage=can_manage)


@bp.route("/crm", methods=["GET", "POST"])
@login_required
def crm():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        if not has_permission(user["role"], "crm.manage"):
            abort(403, description="CRM management access requires an Organization Manager or Admin role.")
        action = request.form.get("action") or "create"
        if action == "create":
            company = (request.form.get("company") or "").strip()[:80]
            contact_name = (request.form.get("contact_name") or "").strip()[:80]
            email = (request.form.get("email") or "").strip().lower()
            phone = (request.form.get("phone") or "").strip()[:24]
            notes = (request.form.get("notes") or "").strip()[:300]
            try:
                value_cents = int(round(float(request.form.get("value") or "0") * 100))
            except ValueError:
                value_cents = 0
            if not company or not contact_name or not EMAIL_RE.match(email):
                flash("Company, contact name, and valid email are required.", "error")
                return redirect(url_for("business.crm"))
            db.execute(
                "INSERT INTO crm_leads (lead_uid, org_id, owner_id, company, contact_name, email, phone, value_cents, stage, notes, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'new', ?, ?)",
                (new_uid("led"), user["org_id"], user["id"], company, contact_name, email, phone, max(0, value_cents), notes, utc_now()),
            )
            audit(db, user["id"], "crm_lead_created", "crm", f"Created lead {company}")
            db.commit()
            flash("Lead added to CRM pipeline.", "success")
            return redirect(url_for("business.crm"))

        if action == "stage":
            lead_uid = (request.form.get("lead_uid") or "").strip()
            stage = (request.form.get("stage") or "new").strip()
            if stage in LEAD_STAGES:
                db.execute("UPDATE crm_leads SET stage = ? WHERE lead_uid = ? AND (org_id = ? OR ? = 1)", (stage, lead_uid, user["org_id"], 1 if has_permission(user["role"], "admin.access") else 0))
                db.commit()
                flash("Lead stage updated.", "info")
            return redirect(url_for("business.crm"))

    can_manage = has_permission(user["role"], "crm.manage")
    leads = db.execute("SELECT * FROM crm_leads WHERE org_id = ? ORDER BY id DESC", (user["org_id"],)).fetchall() if (user["org_id"] and can_manage) else []
    pipeline_cents = sum(l["value_cents"] for l in leads if l["stage"] != "lost")
    return render_template("business/crm.html", leads=leads, stages=LEAD_STAGES, pipeline_cents=pipeline_cents, can_manage=can_manage)


@bp.route("/crm/export")
@login_required
def crm_export():
    user = current_user()
    if not has_permission(user["role"], "crm.manage"):
        abort(403)
    db = get_db()
    rows = db.execute("SELECT lead_uid, company, contact_name, email, phone, value_cents, stage, created_at FROM crm_leads WHERE org_id = ? ORDER BY id DESC", (user["org_id"],)).fetchall()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Lead ID", "Company", "Contact", "Email", "Phone", "Value ($)", "Stage", "Created"])
    for r in rows:
        w.writerow([r["lead_uid"], r["company"], r["contact_name"], r["email"], r["phone"] or "", f"{r['value_cents']/100:.2f}", r["stage"], r["created_at"]])
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": 'attachment; filename="hp-enterprise-crm-leads.csv"'})


@bp.route("/erp", methods=["GET", "POST"])
@login_required
def erp():
    user = current_user()
    db = get_db()
    can_manage = has_permission(user["role"], "erp.manage")
    if request.method == "POST":
        require_csrf()
        if not can_manage:
            abort(403, description="ERP management access requires an Organization Manager or Admin role.")
        action = request.form.get("action") or ""
        if action == "add_vendor":
            name = (request.form.get("name") or "").strip()[:80]
            cat = (request.form.get("category") or "Hardware").strip()[:50]
            email = (request.form.get("contact_email") or "").strip().lower()
            try:
                lead_days = max(1, min(90, int(request.form.get("lead_time_days") or "7")))
            except ValueError:
                lead_days = 7
            if len(name) < 2 or not EMAIL_RE.match(email):
                flash("Valid vendor name and contact email are required.", "error")
                return redirect(url_for("business.erp"))
            db.execute(
                "INSERT INTO erp_vendors (vendor_uid, org_id, name, category, contact_email, lead_time_days, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (new_uid("vnd"), user["org_id"], name, cat, email, lead_days, utc_now()),
            )
            audit(db, user["id"], "erp_vendor_created", "erp", f"Added vendor {name}")
            db.commit()
            flash("Vendor registered.", "success")
            return redirect(url_for("business.erp"))

        if action == "create_po":
            try:
                vendor_id = int(request.form.get("vendor_id") or "0")
                product_id = int(request.form.get("product_id") or "0") or None
                qty = max(1, min(500, int(request.form.get("qty") or "1")))
                unit_cost_cents = max(100, int(round(float(request.form.get("unit_cost") or "0") * 100)))
            except ValueError:
                flash("Invalid purchase order values.", "error")
                return redirect(url_for("business.erp"))
            vnd = db.execute("SELECT id FROM erp_vendors WHERE id = ? AND org_id = ?", (vendor_id, user["org_id"])).fetchone()
            if not vnd:
                flash("Select a valid vendor.", "error")
                return redirect(url_for("business.erp"))
            po_uid = new_uid("po")
            db.execute(
                """
                INSERT INTO erp_purchase_orders (po_uid, org_id, vendor_id, product_id, created_by, qty, unit_cost_cents, total_cents, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending_approval', ?)
                """,
                (po_uid, user["org_id"], vendor_id, product_id, user["id"], qty, unit_cost_cents, qty * unit_cost_cents, utc_now()),
            )
            audit(db, user["id"], "erp_po_created", "erp", f"Created PO {po_uid}")
            db.commit()
            flash(f"Purchase order {po_uid} submitted for approval.", "success")
            return redirect(url_for("business.erp"))

        if action in ("approve_po", "receive_po"):
            po_uid = (request.form.get("po_uid") or "").strip()
            po = db.execute("SELECT * FROM erp_purchase_orders WHERE po_uid = ? AND org_id = ?", (po_uid, user["org_id"])).fetchone()
            if po:
                if action == "approve_po" and po["status"] == "pending_approval":
                    db.execute("UPDATE erp_purchase_orders SET status = 'approved', approved_by = ? WHERE id = ?", (user["id"], po["id"]))
                    flash(f"PO {po_uid} approved.", "success")
                elif action == "receive_po" and po["status"] == "approved":
                    db.execute("UPDATE erp_purchase_orders SET status = 'received' WHERE id = ?", (po["id"],))
                    if po["product_id"]:
                        db.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (po["qty"], po["product_id"]))
                    flash(f"PO {po_uid} marked received and inventory updated.", "success")
                db.commit()
            return redirect(url_for("business.erp"))

    vendors = db.execute("SELECT * FROM erp_vendors WHERE org_id = ? ORDER BY id DESC", (user["org_id"],)).fetchall() if (user["org_id"] and can_manage) else []
    pos = db.execute(
        """
        SELECT po.*, v.name AS vendor_name, p.name AS product_name FROM erp_purchase_orders po
        JOIN erp_vendors v ON v.id = po.vendor_id
        LEFT JOIN products p ON p.id = po.product_id
        WHERE po.org_id = ?
        ORDER BY po.id DESC
        """,
        (user["org_id"],),
    ).fetchall() if (user["org_id"] and can_manage) else []
    products = db.execute("SELECT id, name, sku, stock, price_cents FROM products ORDER BY stock ASC LIMIT 20").fetchall() if can_manage else []
    return render_template("business/erp.html", vendors=vendors, pos=pos, products=products, can_manage=can_manage)

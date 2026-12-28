from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .config import ROLE_HIERARCHY, ROLE_LABELS, has_permission, utc_now
from .db import audit, current_user, get_db, new_uid, notify, perm_required, require_csrf

bp = Blueprint("admin", __name__)


def _require_any_staff(user):
    if not user:
        return False
    return any(
        has_permission(user["role"], p)
        for p in ("admin.access", "finance.manage", "support.agent", "reviews.moderate")
    )


@bp.route("/admin", methods=["GET", "POST"])
def dashboard():
    user = current_user()
    if not user:
        return redirect(url_for("auth.login", next="/admin"))
    if not _require_any_staff(user):
        abort(403, description="Staff or administrative permissions are required.")

    db = get_db()
    tab = (request.values.get("tab") or "overview").strip()
    is_admin = has_permission(user["role"], "admin.access")
    is_super = user["role"] == "super_administrator"

    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or ""
        now = utc_now()

        if action == "set_role" and is_admin:
            target_uid = (request.form.get("user_uid") or "").strip()
            new_role = (request.form.get("role") or "").strip()
            if new_role not in ROLE_HIERARCHY:
                flash("Invalid role.", "error")
            elif target_uid == user["user_uid"] and new_role != user["role"]:
                flash("You cannot change your own role.", "error")
            elif new_role == "super_administrator" and not is_super:
                flash("Only a Super Administrator can assign the Super Administrator role.", "error")
            else:
                db.execute("UPDATE users SET role = ? WHERE user_uid = ?", (new_role, target_uid))
                audit(db, user["id"], "role_updated", "admin", f"Set {target_uid} role to {new_role}")
                db.commit()
                flash(f"Updated role to {ROLE_LABELS.get(new_role, new_role)}.", "success")
            return redirect(url_for("admin.dashboard", tab="users"))

        if action == "toggle_suspend" and is_admin:
            target_uid = (request.form.get("user_uid") or "").strip()
            if target_uid == user["user_uid"]:
                flash("You cannot suspend your own account.", "error")
            else:
                row = db.execute("SELECT id, is_suspended FROM users WHERE user_uid = ?", (target_uid,)).fetchone()
                if row:
                    nxt = 0 if row["is_suspended"] else 1
                    db.execute("UPDATE users SET is_suspended = ? WHERE id = ?", (nxt, row["id"]))
                    if nxt:
                        db.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (row["id"],))
                    audit(db, user["id"], "user_suspend_toggled", "admin", f"Set suspended={nxt} on {target_uid}")
                    db.commit()
                    flash("Account status updated.", "info")
            return redirect(url_for("admin.dashboard", tab="users"))

        if action in ("approve_seller", "reject_seller") and is_admin:
            s_uid = (request.form.get("seller_uid") or "").strip()
            status = "approved" if action == "approve_seller" else "rejected"
            srow = db.execute("SELECT * FROM sellers WHERE seller_uid = ?", (s_uid,)).fetchone()
            if srow:
                db.execute("UPDATE sellers SET status = ? WHERE id = ?", (status, srow["id"]))
                if status == "approved":
                    db.execute("UPDATE users SET role = CASE WHEN role IN ('customer','premium_customer') THEN 'seller' ELSE role END WHERE id = ?", (srow["user_id"],))
                notify(db, srow["user_id"], "seller", f"Seller Application {status.title()}", f"Your store '{srow['store_name']}' is now {status}.", "/seller")
                audit(db, user["id"], f"seller_{status}", "admin", f"{status} seller {s_uid}")
                db.commit()
                flash(f"Seller marked {status}.", "success")
            return redirect(url_for("admin.dashboard", tab="sellers"))

        if action in ("approve_product", "reject_product") and has_permission(user["role"], "catalog.moderate"):
            p_uid = (request.form.get("product_uid") or "").strip()
            status = "approved" if action == "approve_product" else "rejected"
            db.execute("UPDATE products SET approval_status = ? WHERE product_uid = ?", (status, p_uid))
            audit(db, user["id"], f"product_{status}", "admin", f"{status} product {p_uid}")
            db.commit()
            flash(f"Product marked {status}.", "success")
            return redirect(url_for("admin.dashboard", tab="products"))

        if action == "toggle_review" and has_permission(user["role"], "reviews.moderate"):
            rev_id = int(request.form.get("review_id") or "0")
            r = db.execute("SELECT status FROM reviews WHERE id = ?", (rev_id,)).fetchone()
            if r:
                nxt = "hidden" if r["status"] == "visible" else "visible"
                db.execute("UPDATE reviews SET status = ? WHERE id = ?", (nxt, rev_id))
                db.commit()
                flash(f"Review set to {nxt}.", "info")
            return redirect(url_for("admin.dashboard", tab="products"))

        if action in ("approve_refund", "reject_refund") and has_permission(user["role"], "finance.manage"):
            rfd_uid = (request.form.get("refund_uid") or "").strip()
            rfd = db.execute("SELECT r.*, o.order_uid FROM refunds r JOIN orders o ON o.id = r.order_id WHERE r.refund_uid = ? AND r.status = 'pending'", (rfd_uid,)).fetchone()
            if rfd:
                if action == "approve_refund":
                    db.execute("UPDATE refunds SET status = 'approved', reviewed_by = ?, updated_at = ? WHERE id = ?", (user["id"], now, rfd["id"]))
                    db.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (rfd["order_id"],))
                    db.execute("UPDATE users SET wallet_cents = wallet_cents + ? WHERE id = ?", (rfd["amount_cents"], rfd["user_id"]))
                    bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (rfd["user_id"],)).fetchone()["wallet_cents"]
                    db.execute(
                        "INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at) VALUES (?, ?, 'refund', ?, ?, ?, ?, ?)",
                        (new_uid("txn"), rfd["user_id"], rfd["amount_cents"], bal, rfd_uid, f"Approved {rfd['kind']} for {rfd['order_uid']}", now),
                    )
                    notify(db, rfd["user_id"], "payment", f"{rfd['kind'].title()} Approved", f"${rfd['amount_cents']/100:,.2f} credited to your wallet for {rfd['order_uid']}.", "/wallet")
                    flash("Refund approved and credited to customer wallet.", "success")
                else:
                    db.execute("UPDATE refunds SET status = 'rejected', reviewed_by = ?, updated_at = ? WHERE id = ?", (user["id"], now, rfd["id"]))
                    notify(db, rfd["user_id"], "payment", f"{rfd['kind'].title()} Declined", f"Your request for {rfd['order_uid']} was declined after review.", f"/orders/{rfd['order_uid']}")
                    flash("Refund declined.", "info")
                audit(db, user["id"], action, "finance", f"{action} on {rfd_uid}")
                db.commit()
            return redirect(url_for("admin.dashboard", tab="finance"))

        if action == "update_config" and is_admin:
            cfg_key = (request.form.get("cfg_key") or "").strip()
            cfg_val = (request.form.get("cfg_value") or "").strip()[:120]
            if cfg_key in ("otp_provider_mode", "free_shipping_threshold_cents", "tax_rate_pct", "seller_commission_pct", "maintenance_banner"):
                db.execute("INSERT INTO system_config (key, value, updated_at) VALUES (?, ?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at", (cfg_key, cfg_val, now))
                audit(db, user["id"], "config_updated", "admin", f"Set {cfg_key}={cfg_val}")
                db.commit()
                flash("System configuration updated.", "success")
            return redirect(url_for("admin.dashboard", tab="config"))

    kpis = {
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "revenue_cents": db.execute("SELECT COALESCE(SUM(total_cents), 0) FROM orders WHERE status != 'cancelled'").fetchone()[0],
        "orders": db.execute("SELECT COUNT(*) FROM orders").fetchone()[0],
        "pending_sellers": db.execute("SELECT COUNT(*) FROM sellers WHERE status = 'pending'").fetchone()[0],
        "pending_products": db.execute("SELECT COUNT(*) FROM products WHERE approval_status = 'pending'").fetchone()[0],
        "pending_refunds": db.execute("SELECT COUNT(*) FROM refunds WHERE status = 'pending'").fetchone()[0],
        "open_tickets": db.execute("SELECT COUNT(*) FROM support_tickets WHERE status NOT IN ('resolved','closed')").fetchone()[0],
        "orgs": db.execute("SELECT COUNT(*) FROM organizations").fetchone()[0],
    }

    users_list = db.execute("SELECT user_uid, username, email, full_name, role, email_verified, mfa_enabled, wallet_cents, is_suspended, created_at FROM users ORDER BY id ASC LIMIT 100").fetchall() if is_admin else []
    sellers_list = db.execute("SELECT s.*, u.full_name FROM sellers s JOIN users u ON u.id = s.user_id ORDER BY s.id DESC").fetchall() if is_admin else []
    products_list = db.execute("SELECT p.*, s.store_name FROM products p LEFT JOIN sellers s ON s.id = p.seller_id ORDER BY (CASE WHEN p.approval_status='pending' THEN 0 ELSE 1 END), p.id DESC").fetchall() if has_permission(user["role"], "catalog.moderate") else []
    reviews_list = db.execute("SELECT r.*, p.name AS product_name, u.full_name FROM reviews r JOIN products p ON p.id = r.product_id JOIN users u ON u.id = r.user_id ORDER BY r.id DESC LIMIT 30").fetchall() if has_permission(user["role"], "reviews.moderate") else []
    refunds_list = db.execute("SELECT r.*, o.order_uid, u.full_name FROM refunds r JOIN orders o ON o.id = r.order_id JOIN users u ON u.id = r.user_id ORDER BY (CASE WHEN r.status='pending' THEN 0 ELSE 1 END), r.id DESC").fetchall() if has_permission(user["role"], "finance.manage") else []
    orgs_list = db.execute("SELECT * FROM organizations ORDER BY id ASC").fetchall() if is_admin else []
    tickets_list = db.execute("SELECT t.*, u.full_name AS owner_name FROM support_tickets t JOIN users u ON u.id = t.user_id ORDER BY t.id DESC LIMIT 30").fetchall() if has_permission(user["role"], "support.agent") else []
    configs = db.execute("SELECT * FROM system_config ORDER BY key ASC").fetchall() if is_admin else []
    controls = db.execute("SELECT * FROM control_registry ORDER BY control_id ASC").fetchall() if is_admin else []
    logs = db.execute("SELECT a.*, u.username FROM audit_logs a LEFT JOIN users u ON u.id = a.actor_user_id ORDER BY a.id DESC LIMIT 80").fetchall() if has_permission(user["role"], "audit.read") else []

    return render_template(
        "admin/index.html",
        tab=tab,
        kpis=kpis,
        is_admin=is_admin,
        is_super=is_super,
        roles=ROLE_HIERARCHY,
        role_labels=ROLE_LABELS,
        users_list=users_list,
        sellers_list=sellers_list,
        products_list=products_list,
        reviews_list=reviews_list,
        refunds_list=refunds_list,
        orgs_list=orgs_list,
        tickets_list=tickets_list,
        configs=configs,
        controls=controls,
        logs=logs,
    )

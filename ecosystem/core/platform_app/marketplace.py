import json
import secrets

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from .config import CARRIERS, SUBSCRIPTION_PLANS, TAX_RATE, has_permission, utc_now
from .db import (
    UPI_RE,
    audit,
    current_user,
    get_db,
    login_required,
    luhn_check,
    new_uid,
    notify,
    require_csrf,
)

bp = Blueprint("market", __name__)


def _user_discount_pct(db, user_id: int) -> int:
    sub = db.execute(
        "SELECT plan_code FROM subscriptions WHERE user_id = ? AND status IN ('active', 'trialing') ORDER BY id DESC LIMIT 1",
        (user_id,),
    ).fetchone()
    if not sub:
        return 0
    return {"basic": 5, "pro": 10, "enterprise": 15}.get(sub["plan_code"], 0)


def _compute_cart(db, user_id: int, coupon_code: str = "", carrier_code: str = "apex_express"):
    rows = db.execute(
        """
        SELECT c.id AS cart_id, c.variant, c.qty,
               p.id AS product_id, p.slug, p.name, p.price_cents, p.stock, p.image, p.seller_id, p.category
        FROM carts c
        JOIN products p ON p.id = c.product_id
        WHERE c.user_id = ? AND p.approval_status = 'approved'
        ORDER BY c.id ASC
        """,
        (user_id,),
    ).fetchall()
    subtotal = sum(r["price_cents"] * r["qty"] for r in rows)
    plan_pct = _user_discount_pct(db, user_id)
    coupon_pct = 0
    applied_coupon = None
    if coupon_code:
        cp = db.execute("SELECT * FROM coupons WHERE UPPER(code) = UPPER(?) AND active = 1", (coupon_code.strip(),)).fetchone()
        if cp and subtotal >= cp["min_subtotal_cents"]:
            coupon_pct = cp["discount_pct"]
            applied_coupon = cp["code"]

    best_pct = max(plan_pct, coupon_pct)
    discount = int(round(subtotal * best_pct / 100.0))
    discounted = max(0, subtotal - discount)

    carrier_map = {c[0]: c for c in CARRIERS}
    carrier = carrier_map.get(carrier_code, CARRIERS[0])
    shipping = 0 if (discounted >= 15000 and carrier[0] == "apex_express") else carrier[2]
    tax = int(round(discounted * TAX_RATE))
    total = discounted + shipping + tax
    return {
        "items": rows,
        "subtotal": subtotal,
        "discount": discount,
        "discount_pct": best_pct,
        "plan_pct": plan_pct,
        "coupon_code": applied_coupon,
        "shipping": shipping,
        "carrier": carrier,
        "tax": tax,
        "total": total,
    }


@bp.route("/marketplace")
@login_required
def marketplace():
    db = get_db()
    cat = (request.args.get("category") or "").strip()
    sort = (request.args.get("sort") or "featured").strip()
    query = (request.args.get("q") or "").strip()

    sql = "SELECT p.*, COALESCE(AVG(r.rating), 0) AS avg_rating, COUNT(r.id) AS review_count FROM products p LEFT JOIN reviews r ON r.product_id = p.id AND r.status = 'visible' WHERE p.approval_status = 'approved'"
    params = []
    if cat:
        sql += " AND LOWER(p.category) = LOWER(?)"
        params.append(cat)
    if query:
        like = f"%{query}%"
        sql += " AND (p.name LIKE ? OR p.description LIKE ? OR p.category LIKE ? OR p.sku LIKE ?)"
        params.extend([like, like, like, like])
    sql += " GROUP BY p.id"
    order_map = {
        "price_asc": " ORDER BY p.price_cents ASC",
        "price_desc": " ORDER BY p.price_cents DESC",
        "newest": " ORDER BY p.id DESC",
        "featured": " ORDER BY (CASE WHEN p.badge IS NOT NULL THEN 0 ELSE 1 END), p.id ASC",
    }
    sql += order_map.get(sort, order_map["featured"])
    products = db.execute(sql, params).fetchall()
    categories = [r[0] for r in db.execute("SELECT DISTINCT category FROM products WHERE approval_status = 'approved' ORDER BY category").fetchall()]
    user = current_user()
    wish_ids = set()
    if user:
        wish_ids = {r[0] for r in db.execute("SELECT product_id FROM wishlists WHERE user_id = ?", (user["id"],)).fetchall()}
    return render_template(
        "marketplace/catalog.html",
        products=products,
        categories=categories,
        selected_cat=cat,
        selected_sort=sort,
        search_q=query,
        wish_ids=wish_ids,
    )


@bp.route("/category/<slug>")
@login_required
def category_view(slug: str):
    return redirect(url_for("market.marketplace", category=slug))


@bp.route("/search")
@login_required
def search():
    q = (request.args.get("q") or "").strip()
    return redirect(url_for("market.marketplace", q=q))


@bp.route("/product/<slug>")
@login_required
def product_detail(slug: str):
    db = get_db()
    product = db.execute(
        """
        SELECT p.*, s.store_name
        FROM products p
        LEFT JOIN sellers s ON s.id = p.seller_id
        WHERE p.slug = ? AND p.approval_status = 'approved'
        """,
        (slug,),
    ).fetchone()
    if not product:
        abort(404)
    variants = json.loads(product["variants_json"] or '["Standard"]')
    specs = json.loads(product["specs_json"] or "{}")
    reviews = db.execute(
        """
        SELECT r.*, u.full_name FROM reviews r
        JOIN users u ON u.id = r.user_id
        WHERE r.product_id = ? AND r.status = 'visible'
        ORDER BY r.id DESC
        """,
        (product["id"],),
    ).fetchall()
    avg_rating = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else 0.0
    related = db.execute(
        "SELECT * FROM products WHERE category = ? AND id != ? AND approval_status = 'approved' LIMIT 4",
        (product["category"], product["id"]),
    ).fetchall()
    user = current_user()
    in_wishlist = False
    if user:
        in_wishlist = bool(db.execute("SELECT 1 FROM wishlists WHERE user_id = ? AND product_id = ?", (user["id"], product["id"])).fetchone())
    return render_template(
        "marketplace/product.html",
        product=product,
        variants=variants,
        specs=specs,
        reviews=reviews,
        avg_rating=avg_rating,
        related=related,
        in_wishlist=in_wishlist,
    )


@bp.route("/product/<slug>/review", methods=["POST"])
@login_required
def add_review(slug: str):
    require_csrf()
    user = current_user()
    db = get_db()
    product = db.execute("SELECT id FROM products WHERE slug = ? AND approval_status = 'approved'", (slug,)).fetchone()
    if not product:
        abort(404)
    try:
        rating = int(request.form.get("rating") or "5")
    except ValueError:
        rating = 5
    rating = max(1, min(5, rating))
    comment = (request.form.get("comment") or "").strip()
    if len(comment) < 5 or len(comment) > 600:
        flash("Review comment must be between 5 and 600 characters.", "error")
        return redirect(url_for("market.product_detail", slug=slug))
    db.execute(
        "INSERT INTO reviews (product_id, user_id, rating, comment, status, created_at) VALUES (?, ?, ?, ?, 'visible', ?)",
        (product["id"], user["id"], rating, comment, utc_now()),
    )
    audit(db, user["id"], "review_created", "marketplace", f"Reviewed product {slug} ({rating}/5)")
    db.commit()
    flash("Thanks! Your review has been published.", "success")
    return redirect(url_for("market.product_detail", slug=slug))


@bp.route("/wishlist")
@login_required
def wishlist():
    user = current_user()
    db = get_db()
    items = db.execute(
        """
        SELECT p.* FROM wishlists w
        JOIN products p ON p.id = w.product_id
        WHERE w.user_id = ? AND p.approval_status = 'approved'
        ORDER BY w.id DESC
        """,
        (user["id"],),
    ).fetchall()
    return render_template("marketplace/wishlist.html", items=items)


@bp.route("/wishlist/toggle/<int:product_id>", methods=["POST"])
@login_required
def toggle_wishlist(product_id: int):
    require_csrf()
    user = current_user()
    db = get_db()
    prod = db.execute("SELECT id, slug FROM products WHERE id = ? AND approval_status = 'approved'", (product_id,)).fetchone()
    if not prod:
        abort(404)
    existing = db.execute("SELECT id FROM wishlists WHERE user_id = ? AND product_id = ?", (user["id"], product_id)).fetchone()
    if existing:
        db.execute("DELETE FROM wishlists WHERE id = ?", (existing["id"],))
        flash("Removed from wishlist.", "info")
    else:
        db.execute("INSERT OR IGNORE INTO wishlists (user_id, product_id, created_at) VALUES (?, ?, ?)", (user["id"], product_id, utc_now()))
        flash("Saved to your wishlist.", "success")
    db.commit()
    ref = request.form.get("next") or ""
    if ref.startswith("/") and not ref.startswith("//"):
        return redirect(ref)
    return redirect(url_for("market.product_detail", slug=prod["slug"]))


@bp.route("/cart")
@login_required
def cart():
    user = current_user()
    db = get_db()
    summary = _compute_cart(db, user["id"], session.get("cart_coupon", ""))
    return render_template("marketplace/cart.html", summary=summary)


@bp.route("/cart/add", methods=["POST"])
@login_required
def cart_add():
    require_csrf()
    user = current_user()
    db = get_db()
    try:
        product_id = int(request.form.get("product_id") or "0")
        qty = int(request.form.get("qty") or "1")
    except ValueError:
        flash("Invalid quantity.", "error")
        return redirect(url_for("market.marketplace"))
    qty = max(1, min(20, qty))
    variant = (request.form.get("variant") or "Standard").strip()[:48]
    prod = db.execute("SELECT * FROM products WHERE id = ? AND approval_status = 'approved'", (product_id,)).fetchone()
    if not prod:
        abort(404)
    if prod["stock"] < qty:
        flash("Requested quantity exceeds available stock.", "error")
        return redirect(url_for("market.product_detail", slug=prod["slug"]))

    existing = db.execute(
        "SELECT id, qty FROM carts WHERE user_id = ? AND product_id = ? AND variant = ?",
        (user["id"], product_id, variant),
    ).fetchone()
    if existing:
        new_qty = min(20, min(prod["stock"], existing["qty"] + qty))
        db.execute("UPDATE carts SET qty = ? WHERE id = ?", (new_qty, existing["id"]))
    else:
        db.execute(
            "INSERT INTO carts (user_id, product_id, variant, qty) VALUES (?, ?, ?, ?)",
            (user["id"], product_id, variant, qty),
        )
    db.commit()
    flash(f"Added {prod['name']} ({variant}) to your cart.", "success")
    return redirect(url_for("market.cart"))


@bp.route("/cart/update", methods=["POST"])
@login_required
def cart_update():
    require_csrf()
    user = current_user()
    db = get_db()
    try:
        cart_id = int(request.form.get("cart_id") or "0")
        qty = int(request.form.get("qty") or "1")
    except ValueError:
        return redirect(url_for("market.cart"))
    row = db.execute(
        "SELECT c.id, p.stock FROM carts c JOIN products p ON p.id = c.product_id WHERE c.id = ? AND c.user_id = ?",
        (cart_id, user["id"]),
    ).fetchone()
    if row:
        if qty <= 0:
            db.execute("DELETE FROM carts WHERE id = ?", (cart_id,))
        else:
            db.execute("UPDATE carts SET qty = ? WHERE id = ?", (min(20, min(row["stock"], qty)), cart_id))
        db.commit()
    return redirect(url_for("market.cart"))


@bp.route("/cart/remove", methods=["POST"])
@login_required
def cart_remove():
    require_csrf()
    user = current_user()
    db = get_db()
    try:
        cart_id = int(request.form.get("cart_id") or "0")
    except ValueError:
        return redirect(url_for("market.cart"))
    db.execute("DELETE FROM carts WHERE id = ? AND user_id = ?", (cart_id, user["id"]))
    db.commit()
    flash("Item removed from cart.", "info")
    return redirect(url_for("market.cart"))


@bp.route("/cart/coupon", methods=["POST"])
@login_required
def apply_coupon():
    require_csrf()
    code = (request.form.get("coupon_code") or "").strip().upper()
    if not code:
        session.pop("cart_coupon", None)
        flash("Coupon cleared.", "info")
        return redirect(url_for("market.cart"))
    db = get_db()
    cp = db.execute("SELECT * FROM coupons WHERE UPPER(code) = ? AND active = 1", (code,)).fetchone()
    if not cp:
        flash("Coupon code is not valid or has expired.", "error")
        return redirect(url_for("market.cart"))
    session["cart_coupon"] = cp["code"]
    flash(f"Coupon {cp['code']} ({cp['discount_pct']}% off) applied when minimum order is met.", "success")
    return redirect(url_for("market.cart"))


@bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    user = current_user()
    db = get_db()
    carrier_sel = request.values.get("carrier_code") or "apex_express"
    summary = _compute_cart(db, user["id"], session.get("cart_coupon", ""), carrier_sel)
    if not summary["items"]:
        flash("Your cart is empty.", "info")
        return redirect(url_for("market.marketplace"))

    addresses = db.execute("SELECT * FROM addresses WHERE user_id = ? ORDER BY is_default DESC, id DESC", (user["id"],)).fetchall()
    if request.method == "POST":
        require_csrf()
        shipping_name = (request.form.get("shipping_name") or user["full_name"]).strip()[:80]
        shipping_addr = (request.form.get("shipping_address") or "").strip()[:160]
        shipping_city = (request.form.get("shipping_city") or "").strip()[:64]
        shipping_postal = (request.form.get("shipping_postal") or "").strip()[:20]
        payment_method = (request.form.get("payment_method") or "card").strip().lower()
        add_plan = (request.form.get("add_subscription") or "").strip().lower()

        if not shipping_addr or not shipping_city or not shipping_postal:
            flash("Please provide a complete shipping address.", "error")
            return render_template("marketplace/checkout.html", summary=summary, addresses=addresses, carriers=CARRIERS, plans=SUBSCRIPTION_PLANS)

        # Recompute totals authoritatively on the server
        summary = _compute_cart(db, user["id"], session.get("cart_coupon", ""), carrier_sel)
        total_due = summary["total"]
        plan_obj = SUBSCRIPTION_PLANS.get(add_plan) if add_plan in ("basic", "pro", "enterprise") else None
        if plan_obj:
            total_due += plan_obj["monthly_cents"]

        last4 = None
        if payment_method == "card":
            digits = "".join(ch for ch in (request.form.get("card_number") or "") if ch.isdigit())
            if not luhn_check(digits):
                flash("Invalid card number. Please check the digits and try again.", "error")
                return render_template("marketplace/checkout.html", summary=summary, addresses=addresses, carriers=CARRIERS, plans=SUBSCRIPTION_PLANS)
            last4 = digits[-4:]
        elif payment_method == "upi":
            upi_id = (request.form.get("upi_id") or "").strip()
            if not UPI_RE.match(upi_id):
                flash("Please enter a valid UPI ID (e.g. name@bank).", "error")
                return render_template("marketplace/checkout.html", summary=summary, addresses=addresses, carriers=CARRIERS, plans=SUBSCRIPTION_PLANS)
            last4 = "UPI"
        elif payment_method == "bank":
            last4 = "NEFT"
        elif payment_method == "wallet":
            cur_u = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (user["id"],)).fetchone()
            if cur_u["wallet_cents"] < total_due:
                flash("Insufficient wallet balance. Top up your wallet or pick another payment method.", "error")
                return render_template("marketplace/checkout.html", summary=summary, addresses=addresses, carriers=CARRIERS, plans=SUBSCRIPTION_PLANS)
            last4 = "WLT"
        else:
            flash("Unsupported payment method.", "error")
            return render_template("marketplace/checkout.html", summary=summary, addresses=addresses, carriers=CARRIERS, plans=SUBSCRIPTION_PLANS)

        # Verify & atomically reserve inventory
        for item in summary["items"]:
            cur = db.execute("UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?", (item["qty"], item["product_id"], item["qty"]))
            if cur.rowcount == 0:
                db.rollback()
                flash(f"Insufficient stock for {item['name']}.", "error")
                return redirect(url_for("market.cart"))

        pay_ref = f"PAY-{secrets.token_hex(5).upper()}"
        if payment_method == "wallet":
            cur = db.execute("UPDATE users SET wallet_cents = wallet_cents - ? WHERE id = ? AND wallet_cents >= ?", (total_due, user["id"], total_due))
            if cur.rowcount == 0:
                db.rollback()
                flash("Insufficient wallet balance.", "error")
                return redirect(url_for("market.cart"))
            bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (user["id"],)).fetchone()["wallet_cents"]
            db.execute(
                """
                INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at)
                VALUES (?, ?, 'purchase', ?, ?, ?, ?, ?)
                """,
                (new_uid("txn"), user["id"], -total_due, bal, pay_ref, "Marketplace order checkout", utc_now()),
            )

        order_uid = f"ORD-{secrets.token_hex(4).upper()}"
        tracking_no = f"TRK-{secrets.token_hex(5).upper()}"
        now = utc_now()
        cur = db.execute(
            """
            INSERT INTO orders (
                order_uid, user_id, subtotal_cents, discount_cents, shipping_cents, tax_cents, total_cents,
                coupon_code, payment_method, payment_last4, payment_ref, payment_status, status,
                carrier_code, tracking_no, shipping_name, shipping_address, shipping_city, shipping_postal, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'paid', 'processing', ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_uid, user["id"], summary["subtotal"], summary["discount"], summary["shipping"], summary["tax"],
                summary["total"], summary["coupon_code"], payment_method, last4, pay_ref,
                summary["carrier"][0], tracking_no, shipping_name, shipping_addr, shipping_city, shipping_postal, now,
            ),
        )
        order_id = cur.lastrowid

        for item in summary["items"]:
            db.execute(
                """
                INSERT INTO order_items (order_id, product_id, seller_id, product_name, variant, unit_price_cents, qty)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (order_id, item["product_id"], item["seller_id"], item["name"], item["variant"], item["price_cents"], item["qty"]),
            )
            if item["seller_id"]:
                line_total = item["price_cents"] * item["qty"]
                seller_row = db.execute("SELECT commission_rate FROM sellers WHERE id = ?", (item["seller_id"],)).fetchone()
                comm_rate = seller_row["commission_rate"] if seller_row else 0.10
                net_credit = int(round(line_total * (1.0 - comm_rate)))
                db.execute("UPDATE sellers SET balance_cents = balance_cents + ? WHERE id = ?", (net_credit, item["seller_id"]))

        if plan_obj:
            db.execute("UPDATE subscriptions SET status = 'cancelled', auto_renew = 0, updated_at = ? WHERE user_id = ? AND status IN ('active', 'trialing')", (now, user["id"]))
            db.execute(
                """
                INSERT INTO subscriptions (sub_uid, user_id, plan_code, plan_name, billing_cycle, price_cents, status, auto_renew, payment_ref, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'monthly', ?, 'active', 1, ?, ?, ?)
                """,
                (new_uid("sub"), user["id"], plan_obj["code"], plan_obj["name"], plan_obj["monthly_cents"], pay_ref, now, now),
            )

        # Loyalty points: 1 pt per $1 spent
        pts_earned = max(10, summary["total"] // 100)
        db.execute("UPDATE users SET loyalty_points = loyalty_points + ? WHERE id = ?", (pts_earned, user["id"]))

        # Initial shipping milestone
        db.execute(
            "INSERT INTO shipments (tracking_no, order_id, carrier_name, milestone, location, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (tracking_no, order_id, summary["carrier"][1], "Order confirmed & queued for dispatch", "Fulfillment Hub — Hyderabad", now),
        )
        db.execute("DELETE FROM carts WHERE user_id = ?", (user["id"],))
        session.pop("cart_coupon", None)
        notify(db, user["id"], "order", f"Order {order_uid} Confirmed", f"Payment {pay_ref} succeeded. Earned {pts_earned} loyalty points.", f"/orders/{order_uid}")
        audit(db, user["id"], "order_placed", "orders", f"Placed {order_uid} ({summary['total']}c, {payment_method})")
        db.commit()
        flash(f"Order {order_uid} confirmed! Tracking ID: {tracking_no}", "success")
        return redirect(url_for("market.order_detail", order_uid=order_uid))

    return render_template("marketplace/checkout.html", summary=summary, addresses=addresses, carriers=CARRIERS, plans=SUBSCRIPTION_PLANS)


@bp.route("/orders")
@login_required
def orders():
    user = current_user()
    db = get_db()
    rows = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    return render_template("marketplace/orders.html", orders=rows)


def _load_authorized_order(db, user, order_uid: str):
    row = db.execute("SELECT * FROM orders WHERE order_uid = ?", (order_uid,)).fetchone()
    if not row:
        abort(404)
    if row["user_id"] != user["id"] and not has_permission(user["role"], "orders.read_all"):
        abort(403)
    return row


@bp.route("/orders/<order_uid>")
@login_required
def order_detail(order_uid: str):
    user = current_user()
    db = get_db()
    order = _load_authorized_order(db, user, order_uid)
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()
    shipments = db.execute("SELECT * FROM shipments WHERE order_id = ? ORDER BY id DESC", (order["id"],)).fetchall()
    refunds = db.execute("SELECT * FROM refunds WHERE order_id = ? ORDER BY id DESC", (order["id"],)).fetchall()
    return render_template("marketplace/order_detail.html", order=order, items=items, shipments=shipments, refunds=refunds)


@bp.route("/orders/<order_uid>/invoice")
@login_required
def order_invoice(order_uid: str):
    user = current_user()
    db = get_db()
    order = _load_authorized_order(db, user, order_uid)
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()
    return render_template("marketplace/invoice.html", order=order, items=items, owner=user)


@bp.route("/orders/<order_uid>/cancel", methods=["POST"])
@login_required
def cancel_order(order_uid: str):
    require_csrf()
    user = current_user()
    db = get_db()
    order = _load_authorized_order(db, user, order_uid)
    if order["status"] not in ("pending", "paid", "processing"):
        flash("Orders already shipped or closed cannot be cancelled directly.", "error")
        return redirect(url_for("market.order_detail", order_uid=order_uid))
    db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order["id"],))
    for item in db.execute("SELECT product_id, qty FROM order_items WHERE order_id = ?", (order["id"],)).fetchall():
        if item["product_id"]:
            db.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (item["qty"], item["product_id"]))
    # Credit refund to wallet
    db.execute("UPDATE users SET wallet_cents = wallet_cents + ? WHERE id = ?", (order["total_cents"], order["user_id"]))
    bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (order["user_id"],)).fetchone()["wallet_cents"]
    db.execute(
        """
        INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at)
        VALUES (?, ?, 'refund', ?, ?, ?, ?, ?)
        """,
        (new_uid("txn"), order["user_id"], order["total_cents"], bal, order["order_uid"], f"Cancellation refund for {order_uid}", utc_now()),
    )
    notify(db, order["user_id"], "order", f"Order {order_uid} Cancelled", "Full order value has been credited to your Wallet.", f"/orders/{order_uid}")
    audit(db, user["id"], "order_cancelled", "orders", f"Cancelled {order_uid} and refunded wallet")
    db.commit()
    flash("Order cancelled and refunded to your wallet.", "success")
    return redirect(url_for("market.order_detail", order_uid=order_uid))


@bp.route("/orders/<order_uid>/refund", methods=["POST"])
@login_required
def request_refund(order_uid: str):
    require_csrf()
    user = current_user()
    db = get_db()
    order = _load_authorized_order(db, user, order_uid)
    kind = request.form.get("kind") or "refund"
    if kind not in ("refund", "return", "replacement"):
        kind = "refund"
    reason = (request.form.get("reason") or "").strip()
    if len(reason) < 8:
        flash("Please provide a short reason (at least 8 characters).", "error")
        return redirect(url_for("market.order_detail", order_uid=order_uid))
    try:
        req_amt = int(float(request.form.get("amount") or (order["total_cents"] / 100.0)) * 100)
    except ValueError:
        req_amt = order["total_cents"]
    req_amt = max(100, min(order["total_cents"], req_amt))
    existing = db.execute("SELECT 1 FROM refunds WHERE order_id = ? AND status = 'pending'", (order["id"],)).fetchone()
    if existing:
        flash("A request for this order is already pending review.", "info")
        return redirect(url_for("market.order_detail", order_uid=order_uid))
    now = utc_now()
    db.execute(
        """
        INSERT INTO refunds (refund_uid, order_id, user_id, amount_cents, reason, kind, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)
        """,
        (new_uid("rfd"), order["id"], user["id"], req_amt, reason[:300], kind, now, now),
    )
    if kind in ("return", "replacement"):
        db.execute("UPDATE orders SET status = 'return_requested' WHERE id = ?", (order["id"],))
    notify(db, user["id"], "payment", f"{kind.title()} Request Submitted", f"Your {kind} request for {order_uid} is awaiting finance approval.", f"/orders/{order_uid}")
    audit(db, user["id"], "refund_requested", "orders", f"{kind} requested on {order_uid} ({req_amt}c)")
    db.commit()
    flash(f"Your {kind} request has been submitted for review.", "success")
    return redirect(url_for("market.order_detail", order_uid=order_uid))


@bp.route("/tracking/<tracking_no>")
def tracking(tracking_no: str):
    db = get_db()
    order = db.execute("SELECT order_uid, tracking_no, status, carrier_code, shipping_city, created_at FROM orders WHERE tracking_no = ?", (tracking_no.strip().upper(),)).fetchone()
    if not order:
        abort(404)
    milestones = db.execute("SELECT carrier_name, milestone, location, created_at FROM shipments WHERE tracking_no = ? ORDER BY id DESC", (order["tracking_no"],)).fetchall()
    return render_template("marketplace/tracking.html", order=order, milestones=milestones)

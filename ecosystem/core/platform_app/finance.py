import csv
import io
import secrets

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from .config import SUBSCRIPTION_PLANS, utc_now
from .db import audit, current_user, get_db, login_required, luhn_check, new_uid, notify, require_csrf

bp = Blueprint("finance", __name__)


@bp.route("/subscriptions")
@bp.route("/services")
def subscriptions():
    db = get_db()
    user = current_user()
    active_sub = None
    history = []
    if user:
        active_sub = db.execute(
            "SELECT * FROM subscriptions WHERE user_id = ? AND status IN ('active', 'trialing') ORDER BY id DESC LIMIT 1",
            (user["id"],),
        ).fetchone()
        history = db.execute("SELECT * FROM subscriptions WHERE user_id = ? ORDER BY id DESC LIMIT 12", (user["id"],)).fetchall()
    return render_template("finance/subscriptions.html", plans=SUBSCRIPTION_PLANS, active_sub=active_sub, history=history)


@bp.route("/subscriptions/select", methods=["POST"])
@login_required
def select_plan():
    require_csrf()
    user = current_user()
    plan_code = (request.form.get("plan_code") or "").strip().lower()
    cycle = (request.form.get("billing_cycle") or "monthly").strip().lower()
    start_trial = request.form.get("start_trial") == "1"
    if plan_code not in SUBSCRIPTION_PLANS or cycle not in ("monthly", "annual"):
        flash("Please choose a valid plan and billing cycle.", "error")
        return redirect(url_for("finance.subscriptions"))

    plan = SUBSCRIPTION_PLANS[plan_code]
    price = plan["annual_cents"] if cycle == "annual" else plan["monthly_cents"]
    status = "trialing" if (start_trial and plan["trial_days"] > 0) else "active"
    pay_ref = f"SUB-{secrets.token_hex(5).upper()}"
    now = utc_now()

    db = get_db()
    db.execute("UPDATE subscriptions SET status = 'cancelled', auto_renew = 0, updated_at = ? WHERE user_id = ? AND status IN ('active', 'trialing')", (now, user["id"]))
    db.execute(
        """
        INSERT INTO subscriptions (sub_uid, user_id, plan_code, plan_name, billing_cycle, price_cents, status, auto_renew, payment_ref, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
        """,
        (new_uid("sub"), user["id"], plan_code, plan["name"], cycle, 0 if status == "trialing" else price, status, pay_ref, now, now),
    )
    if plan_code in ("pro", "enterprise") and user["role"] == "customer":
        db.execute("UPDATE users SET role = 'premium_customer' WHERE id = ?", (user["id"],))
    notify(db, user["id"], "subscription", f"Subscription Updated: {plan['name']}", f"Plan switched to {plan['name']} ({cycle}, {status}).", "/subscriptions")
    audit(db, user["id"], "subscription_changed", "subscriptions", f"Switched to {plan_code}/{cycle}/{status}")
    db.commit()
    flash(f"Your {plan['name']} plan is now {status}.", "success")
    return redirect(url_for("finance.subscriptions"))


@bp.route("/subscriptions/toggle-renew", methods=["POST"])
@login_required
def toggle_auto_renew():
    require_csrf()
    user = current_user()
    db = get_db()
    sub = db.execute("SELECT * FROM subscriptions WHERE user_id = ? AND status IN ('active', 'trialing') ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
    if sub:
        nxt = 0 if sub["auto_renew"] else 1
        db.execute("UPDATE subscriptions SET auto_renew = ?, updated_at = ? WHERE id = ?", (nxt, utc_now(), sub["id"]))
        db.commit()
        flash(f"Auto-renewal turned {'on' if nxt else 'off'}.", "info")
    return redirect(url_for("finance.subscriptions"))


@bp.route("/subscriptions/cancel", methods=["POST"])
@login_required
def cancel_subscription():
    require_csrf()
    user = current_user()
    db = get_db()
    db.execute("UPDATE subscriptions SET status = 'cancelled', auto_renew = 0, updated_at = ? WHERE user_id = ? AND status IN ('active', 'trialing')", (utc_now(), user["id"]))
    audit(db, user["id"], "subscription_cancelled", "subscriptions", "Cancelled active subscription")
    db.commit()
    flash("Your active subscription has been cancelled.", "info")
    return redirect(url_for("finance.subscriptions"))


@bp.route("/wallet")
@login_required
def wallet():
    user = current_user()
    db = get_db()
    txns = db.execute("SELECT * FROM wallet_transactions WHERE user_id = ? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    return render_template("finance/wallet.html", txns=txns)


@bp.route("/wallet/topup", methods=["POST"])
@login_required
def wallet_topup():
    require_csrf()
    user = current_user()
    try:
        amount_dollars = float(request.form.get("amount") or "0")
    except ValueError:
        amount_dollars = 0.0
    amount_cents = int(round(amount_dollars * 100))
    if amount_cents < 500 or amount_cents > 500000:
        flash("Top-up amount must be between $5.00 and $5,000.00.", "error")
        return redirect(url_for("finance.wallet"))

    method = request.form.get("method") or "card"
    if method == "card":
        digits = "".join(ch for ch in (request.form.get("card_number") or "") if ch.isdigit())
        if not luhn_check(digits):
            flash("Please enter a valid card number.", "error")
            return redirect(url_for("finance.wallet"))

    ref = f"WLT-{secrets.token_hex(4).upper()}"
    db = get_db()
    db.execute("UPDATE users SET wallet_cents = wallet_cents + ? WHERE id = ?", (amount_cents, user["id"]))
    bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (user["id"],)).fetchone()["wallet_cents"]
    db.execute(
        """
        INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at)
        VALUES (?, ?, 'topup', ?, ?, ?, ?, ?)
        """,
        (new_uid("txn"), user["id"], amount_cents, bal, ref, f"Wallet deposit via {method.upper()}", utc_now()),
    )
    notify(db, user["id"], "payment", "Wallet Funded", f"${amount_cents / 100:,.2f} added to your wallet ({ref}).", "/wallet")
    audit(db, user["id"], "wallet_topup", "wallet", f"Added {amount_cents}c via {method}")
    db.commit()
    flash(f"${amount_cents / 100:,.2f} added to your wallet.", "success")
    return redirect(url_for("finance.wallet"))


@bp.route("/wallet/export")
@login_required
def wallet_export():
    user = current_user()
    db = get_db()
    rows = db.execute("SELECT txn_uid, txn_type, amount_cents, balance_after_cents, reference, note, created_at FROM wallet_transactions WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Transaction ID", "Type", "Amount ($)", "Balance After ($)", "Reference", "Note", "Created At"])
    for r in rows:
        writer.writerow([r["txn_uid"], r["txn_type"], f"{r['amount_cents'] / 100:.2f}", f"{r['balance_after_cents'] / 100:.2f}", r["reference"], r["note"], r["created_at"]])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": 'attachment; filename="hp-enterprise-wallet-statement.csv"'},
    )


@bp.route("/gift-cards", methods=["GET", "POST"])
@login_required
def gift_cards():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "redeem"
        if action == "redeem":
            code = (request.form.get("code") or "").strip().upper()
            card = db.execute("SELECT * FROM gift_cards WHERE UPPER(code) = ?", (code,)).fetchone()
            if not card or card["redeemed_by"] is not None:
                flash("Gift card code is invalid or has already been redeemed.", "error")
                return redirect(url_for("finance.gift_cards"))
            cur = db.execute("UPDATE gift_cards SET redeemed_by = ?, redeemed_at = ? WHERE id = ? AND redeemed_by IS NULL", (user["id"], utc_now(), card["id"]))
            if cur.rowcount == 0:
                flash("Gift card has already been redeemed.", "error")
                return redirect(url_for("finance.gift_cards"))
            db.execute("UPDATE users SET wallet_cents = wallet_cents + ? WHERE id = ?", (card["value_cents"], user["id"]))
            bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (user["id"],)).fetchone()["wallet_cents"]
            db.execute(
                """
                INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at)
                VALUES (?, ?, 'gift_card', ?, ?, ?, ?, ?)
                """,
                (new_uid("txn"), user["id"], card["value_cents"], bal, card["code"], "Gift card redemption", utc_now()),
            )
            audit(db, user["id"], "gift_card_redeemed", "wallet", f"Redeemed {card['code']} ({card['value_cents']}c)")
            db.commit()
            flash(f"Redeemed ${card['value_cents'] / 100:,.2f} into your wallet!", "success")
            return redirect(url_for("finance.wallet"))

        # Purchase gift card from wallet balance
        try:
            value_cents = int(request.form.get("value_cents") or "5000")
        except ValueError:
            value_cents = 5000
        if value_cents not in (2500, 5000, 10000, 25000):
            flash("Invalid gift card denomination.", "error")
            return redirect(url_for("finance.gift_cards"))
        cur = db.execute("UPDATE users SET wallet_cents = wallet_cents - ? WHERE id = ? AND wallet_cents >= ?", (value_cents, user["id"], value_cents))
        if cur.rowcount == 0:
            flash("Insufficient wallet balance to purchase this gift card.", "error")
            return redirect(url_for("finance.wallet"))
        code = f"HPV-{secrets.token_hex(3).upper()}-{secrets.token_hex(3).upper()}"
        bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (user["id"],)).fetchone()["wallet_cents"]
        db.execute("INSERT INTO gift_cards (code, value_cents, created_at) VALUES (?, ?, ?)", (code, value_cents, utc_now()))
        db.execute(
            """
            INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at)
            VALUES (?, ?, 'purchase', ?, ?, ?, ?, ?)
            """,
            (new_uid("txn"), user["id"], -value_cents, bal, code, "Purchased digital gift card", utc_now()),
        )
        db.commit()
        flash(f"Gift card issued! Share code {code} (${value_cents / 100:,.2f}).", "success")
        return redirect(url_for("finance.gift_cards"))

    redeemed = db.execute("SELECT code, value_cents, redeemed_at FROM gift_cards WHERE redeemed_by = ? ORDER BY redeemed_at DESC", (user["id"],)).fetchall()
    return render_template("finance/gift_cards.html", redeemed=redeemed)


@bp.route("/loyalty", methods=["GET", "POST"])
@login_required
def loyalty():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        try:
            pts = int(request.form.get("points") or "0")
        except ValueError:
            pts = 0
        if pts < 100 or pts % 100 != 0:
            flash("Redeem points in multiples of 100 (100 pts = $1.00 wallet credit).", "error")
            return redirect(url_for("finance.loyalty"))
        cur = db.execute("UPDATE users SET loyalty_points = loyalty_points - ? WHERE id = ? AND loyalty_points >= ?", (pts, user["id"], pts))
        if cur.rowcount == 0:
            flash("Not enough loyalty points.", "error")
            return redirect(url_for("finance.loyalty"))
        credit_cents = pts  # 100 pts -> 100 cents ($1)
        db.execute("UPDATE users SET wallet_cents = wallet_cents + ? WHERE id = ?", (credit_cents, user["id"]))
        bal = db.execute("SELECT wallet_cents FROM users WHERE id = ?", (user["id"],)).fetchone()["wallet_cents"]
        db.execute(
            """
            INSERT INTO wallet_transactions (txn_uid, user_id, txn_type, amount_cents, balance_after_cents, reference, note, created_at)
            VALUES (?, ?, 'loyalty', ?, ?, ?, ?, ?)
            """,
            (new_uid("txn"), user["id"], credit_cents, bal, f"PTS-{pts}", f"Converted {pts} loyalty points", utc_now()),
        )
        db.commit()
        flash(f"Converted {pts} points into ${credit_cents / 100:,.2f} wallet credit.", "success")
        return redirect(url_for("finance.wallet"))

    txns = db.execute("SELECT * FROM wallet_transactions WHERE user_id = ? AND txn_type = 'loyalty' ORDER BY id DESC", (user["id"],)).fetchall()
    return render_template("finance/loyalty.html", txns=txns)


@bp.route("/payments")
@login_required
def payments():
    user = current_user()
    db = get_db()
    order_pays = db.execute("SELECT order_uid, payment_ref, payment_method, payment_last4, payment_status, total_cents, created_at FROM orders WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    sub_pays = db.execute("SELECT sub_uid, plan_name, billing_cycle, price_cents, payment_ref, status, created_at FROM subscriptions WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    return render_template("finance/payments.html", order_pays=order_pays, sub_pays=sub_pays)

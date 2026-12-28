import csv
import io
import json
import os
import secrets

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, send_from_directory, url_for

from .config import TICKET_CATEGORIES, TICKET_PRIORITIES, UPLOAD_DIR, has_permission, utc_now
from .db import (
    audit,
    current_user,
    get_db,
    login_required,
    new_uid,
    notify,
    require_csrf,
    save_validated_upload,
)

bp = Blueprint("ops", __name__)


@bp.route("/documents", methods=["GET", "POST"])
@login_required
def documents():
    user = current_user()
    db = get_db()
    csv_preview = None
    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "upload"
        if action == "upload":
            vis = request.form.get("visibility") or "private"
            doc_uid, err = save_validated_upload(request.files.get("file"), user["id"], "document", visibility=vis)
            if err:
                flash(err, "error")
            else:
                db.commit()
                flash(f"Document uploaded ({doc_uid}).", "success")
            return redirect(url_for("ops.documents"))

        if action == "share":
            doc_uid = (request.form.get("doc_uid") or "").strip()
            row = db.execute("SELECT * FROM documents WHERE doc_uid = ? AND user_id = ?", (doc_uid, user["id"])).fetchone()
            if row:
                if row["share_token"]:
                    db.execute("UPDATE documents SET visibility = 'private', share_token = NULL WHERE id = ?", (row["id"],))
                    flash("Share link revoked.", "info")
                else:
                    tok = secrets.token_urlsafe(16)
                    db.execute("UPDATE documents SET visibility = 'shared', share_token = ? WHERE id = ?", (tok, row["id"]))
                    flash("Share link enabled.", "success")
                db.commit()
            return redirect(url_for("ops.documents"))

        if action == "delete":
            doc_uid = (request.form.get("doc_uid") or "").strip()
            row = db.execute("SELECT * FROM documents WHERE doc_uid = ? AND user_id = ?", (doc_uid, user["id"])).fetchone()
            if row:
                path = os.path.realpath(os.path.join(UPLOAD_DIR, row["stored_name"]))
                if path.startswith(os.path.realpath(UPLOAD_DIR) + os.sep) and os.path.exists(path):
                    os.remove(path)
                db.execute("DELETE FROM documents WHERE id = ?", (row["id"],))
                audit(db, user["id"], "document_deleted", "documents", f"Deleted {doc_uid}")
                db.commit()
                flash("Document deleted.", "info")
            return redirect(url_for("ops.documents"))

        if action == "csv_import":
            f = request.files.get("csv_file")
            if not f or not f.filename or not f.filename.lower().endswith(".csv"):
                flash("Upload a valid .csv file for safe preview.", "error")
                return redirect(url_for("ops.documents"))
            raw = f.read(128 * 1024)
            try:
                text = raw.decode("utf-8-sig")
                reader = list(csv.reader(io.StringIO(text)))[:25]
                csv_preview = reader
                flash(f"Previewed {len(reader)} rows from {os.path.basename(f.filename)}.", "info")
            except Exception:
                flash("Could not parse CSV as UTF-8 text.", "error")

    docs = db.execute(
        "SELECT * FROM documents WHERE user_id = ? OR (visibility = 'organization' AND org_id = ? AND org_id IS NOT NULL) ORDER BY id DESC",
        (user["id"], user["org_id"]),
    ).fetchall()
    return render_template("operations/documents.html", docs=docs, csv_preview=csv_preview)


@bp.route("/documents/export")
@login_required
def export_documents():
    user = current_user()
    db = get_db()
    rows = db.execute("SELECT doc_uid, original_name, mime_type, size_bytes, purpose, visibility, created_at FROM documents WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Document ID", "Filename", "MIME Type", "Bytes", "Purpose", "Visibility", "Uploaded"])
    for r in rows:
        w.writerow([r["doc_uid"], r["original_name"], r["mime_type"], r["size_bytes"], r["purpose"], r["visibility"], r["created_at"]])
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": 'attachment; filename="hp-enterprise-documents.csv"'})


def _serve_doc(row):
    real_dir = os.path.realpath(UPLOAD_DIR)
    full = os.path.realpath(os.path.join(real_dir, row["stored_name"]))
    if not full.startswith(real_dir + os.sep) or not os.path.exists(full):
        abort(404)
    as_attach = row["mime_type"] not in ("image/png", "image/jpeg", "image/webp")
    resp = send_from_directory(
        real_dir,
        row["stored_name"],
        mimetype=row["mime_type"],
        as_attachment=as_attach,
        download_name=row["original_name"] if as_attach else None,
    )
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


@bp.route("/uploads/<doc_uid>")
@login_required
def download_upload(doc_uid: str):
    user = current_user()
    db = get_db()
    row = db.execute("SELECT * FROM documents WHERE doc_uid = ?", (doc_uid,)).fetchone()
    if not row:
        abort(404)
    allowed = (
        row["user_id"] == user["id"]
        or (row["visibility"] == "organization" and user["org_id"] and row["org_id"] == user["org_id"])
        or has_permission(user["role"], "support.agent")
        or has_permission(user["role"], "admin.access")
    )
    if not allowed:
        abort(403)
    return _serve_doc(row)


@bp.route("/shared/<share_token>")
def shared_document(share_token: str):
    db = get_db()
    row = db.execute("SELECT * FROM documents WHERE share_token = ? AND visibility = 'shared'", (share_token,)).fetchone()
    if not row:
        abort(404)
    return _serve_doc(row)


@bp.route("/support", methods=["GET", "POST"])
def support():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        if not user:
            flash("Please sign in to submit and track support tickets.", "info")
            return redirect(url_for("auth.login", next="/support"))
        subject = (request.form.get("subject") or "").strip()[:120]
        category = (request.form.get("category") or "technical").strip()
        priority = (request.form.get("priority") or "normal").strip()
        message = (request.form.get("message") or "").strip()[:2000]
        if category not in TICKET_CATEGORIES:
            category = "technical"
        if priority not in TICKET_PRIORITIES:
            priority = "normal"
        if len(subject) < 4 or len(message) < 8:
            flash("Provide a subject (4+ chars) and detailed message (8+ chars).", "error")
            return redirect(url_for("ops.support"))
        t_uid = f"TKT-{secrets.token_hex(4).upper()}"
        now = utc_now()
        cur = db.execute(
            """
            INSERT INTO support_tickets (ticket_uid, user_id, subject, category, priority, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 'open', ?, ?)
            """,
            (t_uid, user["id"], subject, category, priority, now, now),
        )
        t_id = cur.lastrowid
        db.execute("INSERT INTO ticket_messages (ticket_id, author_id, body, is_internal, created_at) VALUES (?, ?, ?, 0, ?)", (t_id, user["id"], message, now))
        att = request.files.get("attachment")
        if att and att.filename:
            doc_uid, err = save_validated_upload(att, user["id"], "ticket", ticket_id=t_id)
            if err:
                flash(f"Ticket created, but attachment was skipped: {err}", "info")
        notify(db, user["id"], "support", f"Ticket {t_uid} Opened", f"Subject: {subject}", f"/support/{t_uid}")
        audit(db, user["id"], "ticket_created", "support", f"Opened {t_uid}")
        db.commit()
        flash(f"Support ticket {t_uid} created.", "success")
        return redirect(url_for("ops.ticket_detail", ticket_uid=t_uid))

    tickets = []
    is_agent = bool(user and has_permission(user["role"], "support.agent"))
    if user:
        if is_agent:
            tickets = db.execute("SELECT t.*, u.full_name AS owner_name FROM support_tickets t JOIN users u ON u.id = t.user_id ORDER BY t.id DESC LIMIT 40").fetchall()
        else:
            tickets = db.execute("SELECT t.*, u.full_name AS owner_name FROM support_tickets t JOIN users u ON u.id = t.user_id WHERE t.user_id = ? ORDER BY t.id DESC LIMIT 40", (user["id"],)).fetchall()
    return render_template("operations/support.html", tickets=tickets, categories=TICKET_CATEGORIES, priorities=TICKET_PRIORITIES, is_agent=is_agent)


@bp.route("/support/<ticket_uid>", methods=["GET", "POST"])
@login_required
def ticket_detail(ticket_uid: str):
    user = current_user()
    db = get_db()
    ticket = db.execute("SELECT t.*, u.full_name AS owner_name FROM support_tickets t JOIN users u ON u.id = t.user_id WHERE t.ticket_uid = ?", (ticket_uid,)).fetchone()
    if not ticket:
        abort(404)
    is_agent = has_permission(user["role"], "support.agent")
    if ticket["user_id"] != user["id"] and not is_agent:
        abort(403)

    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "reply"
        now = utc_now()
        if action == "reply":
            body = (request.form.get("body") or "").strip()[:2000]
            internal = 1 if (is_agent and request.form.get("is_internal") == "1") else 0
            if len(body) >= 3:
                db.execute("INSERT INTO ticket_messages (ticket_id, author_id, body, is_internal, created_at) VALUES (?, ?, ?, ?, ?)", (ticket["id"], user["id"], body, internal, now))
                db.execute("UPDATE support_tickets SET updated_at = ?, status = CASE WHEN status = 'open' AND ? = 1 THEN 'in_progress' ELSE status END WHERE id = ?", (now, 1 if is_agent else 0, ticket["id"]))
                if not internal and user["id"] != ticket["user_id"]:
                    notify(db, ticket["user_id"], "support", f"New Reply on {ticket_uid}", body[:120], f"/support/{ticket_uid}")
                db.commit()
                flash("Internal note added." if internal else "Reply posted.", "success")
        elif action == "status" and is_agent:
            nxt = request.form.get("status") or "in_progress"
            if nxt in ("open", "in_progress", "escalated", "resolved", "closed"):
                db.execute("UPDATE support_tickets SET status = ?, assigned_to = COALESCE(assigned_to, ?), updated_at = ? WHERE id = ?", (nxt, user["id"], now, ticket["id"]))
                db.commit()
                flash(f"Ticket status changed to {nxt}.", "info")
        elif action == "escalate":
            db.execute("UPDATE support_tickets SET status = 'escalated', priority = 'urgent', updated_at = ? WHERE id = ?", (now, ticket["id"]))
            db.commit()
            flash("Ticket escalated to priority queue.", "info")
        elif action == "feedback":
            try:
                rating = max(1, min(5, int(request.form.get("rating") or "5")))
            except ValueError:
                rating = 5
            fb = (request.form.get("feedback") or "").strip()[:400]
            db.execute("UPDATE support_tickets SET rating = ?, feedback = ?, status = 'closed', updated_at = ? WHERE id = ?", (rating, fb, now, ticket["id"]))
            db.commit()
            flash("Thank you for rating our support.", "success")
        return redirect(url_for("ops.ticket_detail", ticket_uid=ticket_uid))

    if is_agent:
        msgs = db.execute("SELECT m.*, u.full_name, u.role FROM ticket_messages m LEFT JOIN users u ON u.id = m.author_id WHERE m.ticket_id = ? ORDER BY m.id ASC", (ticket["id"],)).fetchall()
    else:
        msgs = db.execute("SELECT m.*, u.full_name, u.role FROM ticket_messages m LEFT JOIN users u ON u.id = m.author_id WHERE m.ticket_id = ? AND m.is_internal = 0 ORDER BY m.id ASC", (ticket["id"],)).fetchall()
    attachments = db.execute("SELECT doc_uid, original_name, size_bytes FROM documents WHERE ticket_id = ?", (ticket["id"],)).fetchall()
    return render_template("operations/ticket_detail.html", ticket=ticket, messages=msgs, attachments=attachments, is_agent=is_agent)


@bp.route("/logistics", methods=["GET", "POST"])
@login_required
def logistics():
    user = current_user()
    db = get_db()
    can_manage = has_permission(user["role"], "orders.read_all") or has_permission(user["role"], "admin.access")
    if request.method == "POST":
        require_csrf()
        if not can_manage:
            abort(403)
        order_uid = (request.form.get("order_uid") or "").strip()
        milestone = (request.form.get("milestone") or "").strip()[:140]
        location = (request.form.get("location") or "").strip()[:100]
        new_status = (request.form.get("order_status") or "").strip()
        order = db.execute("SELECT * FROM orders WHERE order_uid = ?", (order_uid,)).fetchone()
        if order and milestone and location:
            db.execute(
                "INSERT INTO shipments (tracking_no, order_id, carrier_name, milestone, location, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (order["tracking_no"], order["id"], order["carrier_code"].replace("_", " ").title(), milestone, location, utc_now()),
            )
            if new_status in ("processing", "packed", "shipped", "in_transit", "delivered"):
                db.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order["id"]))
            notify(db, order["user_id"], "order", f"Shipment Update: {order_uid}", f"{milestone} ({location})", f"/tracking/{order['tracking_no']}")
            db.commit()
            flash("Tracking milestone added.", "success")
        return redirect(url_for("ops.logistics"))

    if can_manage:
        orders = db.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 30").fetchall()
    else:
        orders = db.execute("SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 30", (user["id"],)).fetchall()
    return render_template("operations/logistics.html", orders=orders, can_manage=can_manage)


@bp.route("/notifications", methods=["GET", "POST"])
@login_required
def notifications():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "read_all"
        if action == "read_all":
            db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user["id"],))
            db.commit()
            flash("All notifications marked read.", "info")
        elif action == "read_one":
            nid = (request.form.get("notif_uid") or "").strip()
            db.execute("UPDATE notifications SET is_read = 1 WHERE notif_uid = ? AND user_id = ?", (nid, user["id"]))
            db.commit()
        elif action == "prefs":
            db.execute(
                """
                INSERT INTO notification_prefs (user_id, email_enabled, sms_enabled, push_enabled, order_alerts, payment_alerts, marketing_enabled)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    email_enabled = excluded.email_enabled,
                    sms_enabled = excluded.sms_enabled,
                    push_enabled = excluded.push_enabled,
                    order_alerts = excluded.order_alerts,
                    payment_alerts = excluded.payment_alerts,
                    marketing_enabled = excluded.marketing_enabled
                """,
                (
                    user["id"],
                    1 if request.form.get("email_enabled") == "1" else 0,
                    1 if request.form.get("sms_enabled") == "1" else 0,
                    1 if request.form.get("push_enabled") == "1" else 0,
                    1 if request.form.get("order_alerts") == "1" else 0,
                    1 if request.form.get("payment_alerts") == "1" else 0,
                    1 if request.form.get("marketing_enabled") == "1" else 0,
                ),
            )
            db.commit()
            flash("Notification preferences saved.", "success")
        return redirect(url_for("ops.notifications"))

    items = db.execute("SELECT * FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 50", (user["id"],)).fetchall()
    prefs = db.execute("SELECT * FROM notification_prefs WHERE user_id = ?", (user["id"],)).fetchone()
    return render_template("operations/notifications.html", items=items, prefs=prefs)


def _rag_answer(db, user, prompt: str):
    """Strict tenant/user-scoped RAG search over authorized DB rows only."""
    q_low = prompt.lower().strip()
    tokens = [w for w in "".join(ch if ch.isalnum() else " " for w in q_low).split() if len(w) >= 3][:6]
    sources = []
    lines = []

    if any(k in q_low for k in ("order", "ship", "track", "delivery", "invoice")):
        rows = db.execute("SELECT order_uid, status, total_cents, tracking_no FROM orders WHERE user_id = ? ORDER BY id DESC LIMIT 5", (user["id"],)).fetchall()
        if rows:
            lines.append(f"You have {len(rows)} recent order(s):")
            for r in rows:
                lines.append(f"• {r['order_uid']} — {r['status'].replace('_', ' ').title()} · ${r['total_cents']/100:,.2f} (Tracking: {r['tracking_no']})")
                sources.append({"label": r["order_uid"], "href": f"/orders/{r['order_uid']}"})
        else:
            lines.append("You have no orders placed yet. Explore the marketplace to start an order workflow.")
            sources.append({"label": "Marketplace", "href": "/marketplace"})

    if any(k in q_low for k in ("wallet", "balance", "loyalty", "point", "plan", "subscription", "bill")):
        sub = db.execute("SELECT plan_name, status, billing_cycle FROM subscriptions WHERE user_id = ? AND status IN ('active','trialing') ORDER BY id DESC LIMIT 1", (user["id"],)).fetchone()
        lines.append(f"Wallet balance: ${user['wallet_cents']/100:,.2f} · Loyalty points: {user['loyalty_points']} pts.")
        lines.append(f"Current plan: {sub['plan_name']} ({sub['billing_cycle']}, {sub['status']})." if sub else "Current plan: Free Starter.")
        sources.append({"label": "Wallet", "href": "/wallet"})
        sources.append({"label": "Subscriptions", "href": "/subscriptions"})

    if any(k in q_low for k in ("ticket", "support", "help", "refund")):
        tks = db.execute("SELECT ticket_uid, subject, status FROM support_tickets WHERE user_id = ? ORDER BY id DESC LIMIT 4", (user["id"],)).fetchall()
        if tks:
            lines.append("Recent support tickets:")
            for t in tks:
                lines.append(f"• {t['ticket_uid']}: {t['subject']} [{t['status']}]")
                sources.append({"label": t["ticket_uid"], "href": f"/support/{t['ticket_uid']}"})
        else:
            lines.append("You have no open support tickets.")
            sources.append({"label": "Support Center", "href": "/support"})

    if any(k in q_low for k in ("doc", "file", "upload", "csv")):
        docs = db.execute("SELECT doc_uid, original_name, mime_type FROM documents WHERE user_id = ? ORDER BY id DESC LIMIT 5", (user["id"],)).fetchall()
        if docs:
            lines.append(f"Found {len(docs)} recent document(s) in your workspace:")
            for d in docs:
                lines.append(f"• {d['original_name']} ({d['mime_type']})")
                sources.append({"label": d["original_name"], "href": "/documents"})
        else:
            lines.append("No uploaded documents found in your account yet.")
            sources.append({"label": "Documents", "href": "/documents"})

    # Always also check catalog matches by keyword
    if tokens:
        matched = []
        for tok in tokens[:3]:
            like = f"%{tok}%"
            matched.extend(db.execute("SELECT slug, name, price_cents, category FROM products WHERE approval_status = 'approved' AND (name LIKE ? OR description LIKE ? OR category LIKE ?) LIMIT 3", (like, like, like)).fetchall())
        seen = set()
        uniq = []
        for m in matched:
            if m["slug"] not in seen:
                seen.add(m["slug"])
                uniq.append(m)
        if uniq:
            lines.append("Matching hardware & catalog items:")
            for p in uniq[:4]:
                lines.append(f"• {p['name']} ({p['category']}) — ${p['price_cents']/100:,.2f}")
                sources.append({"label": p["name"], "href": f"/product/{p['slug']}"})

    if not lines:
        lines.append("I can search your orders, wallet balance, subscriptions, loyalty points, support tickets, uploaded documents, and the live product catalog. Try asking: 'Show my recent orders', 'What is my wallet balance?', or 'Recommend a Wi-Fi 6E router'.")
        sources = [{"label": "Dashboard", "href": "/dashboard"}, {"label": "Marketplace", "href": "/marketplace"}]

    return "\n".join(lines), sources[:6]


@bp.route("/assistant", methods=["GET", "POST"])
@login_required
def assistant():
    user = current_user()
    db = get_db()
    if request.method == "POST":
        require_csrf()
        action = request.form.get("action") or "ask"
        if action == "clear":
            db.execute("DELETE FROM assistant_messages WHERE user_id = ?", (user["id"],))
            db.commit()
            flash("Conversation cleared.", "info")
            return redirect(url_for("ops.assistant"))
        prompt = (request.form.get("prompt") or "").strip()[:500]
        if prompt:
            now = utc_now()
            db.execute("INSERT INTO assistant_messages (user_id, role, content, sources_json, created_at) VALUES (?, 'user', ?, '[]', ?)", (user["id"], prompt, now))
            reply, sources = _rag_answer(db, user, prompt)
            db.execute("INSERT INTO assistant_messages (user_id, role, content, sources_json, created_at) VALUES (?, 'assistant', ?, ?, ?)", (user["id"], reply, json.dumps(sources), now))
            db.commit()
        return redirect(url_for("ops.assistant"))

    rows = db.execute("SELECT role, content, sources_json, created_at FROM assistant_messages WHERE user_id = ? ORDER BY id ASC LIMIT 40", (user["id"],)).fetchall()
    messages = [{"role": r["role"], "content": r["content"], "sources": json.loads(r["sources_json"] or "[]"), "created_at": r["created_at"]} for r in rows]
    return render_template("operations/assistant.html", messages=messages)

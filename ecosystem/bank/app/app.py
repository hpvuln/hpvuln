import os
import sqlite3
import time
import random
from flask import Flask, render_template, request, session, redirect, url_for, flash, g

app = Flask(__name__)
app.secret_key = 'HPVuln-bank-secret-vault'

import os as _hp_os, hashlib as _hp_hashlib, hmac as _hp_hmac, secrets as _hp_secrets, time as _hp_time

@app.after_request
def _hp_rotating_stamp(response):
    _secret = _hp_os.environ.get("HPVULN_PROOF_SECRET", "").strip()
    if not _secret:
        return response
    from flask import request as _hp_request, session as _hp_session
    _tag = (_hp_os.environ.get("HP_SERVER_BANNER") or "nginx/1.2").strip() or "nginx/1.2"
    try:
        _sess_uid = _hp_session.get("user_id") or _hp_session.get("userId") or ""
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
DATABASE = '/data/hpvuln.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT,
                balance REAL DEFAULT 100.0,
                account_number TEXT UNIQUE,
                loyalty_points INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL,
                description TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_confidential BOOLEAN DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_account TEXT,
                to_account TEXT,
                amount REAL,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Seed users if empty
        if db.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0:
            db.executescript("""
            INSERT INTO users (username, password, balance, account_number) VALUES ('admin', 'bank_admin_secure_99', 9999999.00, 'HPB-00000001');
            INSERT INTO users (username, password, balance, account_number) VALUES ('ceo', 'ceo_password_123', 500000.00, 'HPB-00000002');
            INSERT INTO users (username, password, balance, account_number) VALUES ('guest', 'guest', 1000.00, 'HPB-00000003');
            """)
            
        # Seed invoices if empty
        if db.execute('SELECT COUNT(*) FROM invoices').fetchone()[0] == 0:
            db.executescript("""
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (3, 150.00, 'Monthly Server Hosting', 0);
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (3, 45.00, 'Domain Registration', 0);
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (2, 50000.00, 'Offshore Transfer Fee - Authorization Code: HPVULN{bank_idor_ceo_invoice}', 1);
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (1, 1000000.00, 'Corporate Acquisition Escrow', 1);
            """)
        db.commit()


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['account_number'] = user['account_number']
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        db = get_db()
        existing = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if existing:
            flash("Username already taken")
        else:
            # Generate random account number
            acct_num = f"HPB-{random.randint(10000000, 99999999)}"
            db.execute('INSERT INTO users (username, password, balance, account_number, loyalty_points) VALUES (?, ?, ?, ?, ?)', (username, password, 100.00, acct_num, 0))
            
            # Create a welcome invoice/statement
            new_user = db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
            db.execute('INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (?, ?, ?, ?)',
                       (new_user['id'], 100.00, 'Account Opening Bonus', 0))
            db.commit()
            
            flash("Bank Account created successfully. Please log in.")
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session: return redirect(url_for('login'))
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    invoices = db.execute('SELECT * FROM invoices WHERE user_id = ? ORDER BY date DESC', (session['user_id'],)).fetchall()
    
    # Check if user achieved the race condition goal
    flag = os.environ.get('LAB_FLAG', 'HPVULN{test_flag_local}')
    race_success = user['balance'] > 50000
    
    return render_template('dashboard.html', user=user, invoices=invoices, race_success=race_success, flag=flag)

# VULNERABILITY 1: IDOR in Invoices
@app.route('/invoice/view')
def view_invoice():
    if 'user_id' not in session: return redirect(url_for('login'))
    invoice_id = request.args.get('id')
    
    if not invoice_id:
        flash("Invoice ID required.")
        return redirect(url_for('dashboard'))
        
    db = get_db()
    # VULNERABLE: Retrieves invoice without verifying ownership (user_id = session['user_id'])
    invoice = db.execute('SELECT * FROM invoices WHERE id = ?', (invoice_id,)).fetchone()
    
    if not invoice:
        flash("Invoice not found.")
        return redirect(url_for('dashboard'))
        
    return render_template('invoice.html', invoice=invoice)

# VULNERABILITY 2: Race Condition in Balance Transfer
@app.route('/transfer', methods=['GET', 'POST'])
def transfer():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    if request.method == 'POST':
        to_account = request.form.get('to_account')
        try:
            amount = float(request.form.get('amount', 0))
        except ValueError:
            flash("Invalid amount format.")
            return redirect(url_for('transfer'))
            
        if amount <= 0:
            flash("Transfer amount must be positive.")
            return redirect(url_for('transfer'))
            
        if to_account == user['account_number']:
            flash("Cannot transfer to yourself.")
            return redirect(url_for('transfer'))
            
        target_user = db.execute('SELECT * FROM users WHERE account_number = ?', (to_account,)).fetchone()
        if not target_user:
            flash("Destination account not found.")
            return redirect(url_for('transfer'))
            
        # Refetch current balance directly before check
        current_balance = db.execute('SELECT balance FROM users WHERE id = ?', (session['user_id'],)).fetchone()['balance']
        
        if current_balance >= amount:
            # VULNERABLE: Wide window for Race Condition (TOCTOU)
            time.sleep(0.5)
            
            # Perform the transfer
            try:
                # Need to use isolated transactions or rely on sqlite default isolation
                db.execute("UPDATE users SET balance = balance - ? WHERE id = ?", (amount, session['user_id']))
                db.execute("UPDATE users SET balance = balance + ? WHERE account_number = ?", (amount, to_account))
                db.execute("INSERT INTO transactions (from_account, to_account, amount) VALUES (?, ?, ?)", 
                           (user['account_number'], to_account, amount))
                db.commit()
                flash(f"Successfully transferred ${amount:,.2f} to {to_account}.")
            except sqlite3.Error as e:
                db.rollback()
                flash("Transaction failed.")
        else:
            flash("Insufficient funds.")
            
        return redirect(url_for('dashboard'))
        
    return render_template('transfer.html', user=user)


@app.errorhandler(404)
def page_not_found(e):
    html = """
    <html><head><title>404 - Not Found</title>
    <style>body { font-family: 'Inter', sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }</style>
    </head><body>
    <div>
        <h1 style="font-size: 5rem; margin-bottom: 0;">404</h1>
        <p style="font-size: 1.5rem; color: #94a3b8;">The requested resource was not found on this server.</p>
        <a href="/" style="display: inline-block; margin-top: 2rem; padding: 1rem 2rem; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Return Home</a>
    </div>
    </body></html>
    """
    return html, 404

@app.errorhandler(500)
def internal_server_error(e):
    html = """
    <html><head><title>500 - Internal Server Error</title>
    <style>body { font-family: 'Inter', sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }</style>
    </head><body>
    <div>
        <h1 style="font-size: 5rem; margin-bottom: 0;">500</h1>
        <p style="font-size: 1.5rem; color: #94a3b8;">An internal server error occurred. Our engineers have been notified.</p>
        <a href="/" style="display: inline-block; margin-top: 2rem; padding: 1rem 2rem; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Return Home</a>
    </div>
    </body></html>
    """
    return html, 500

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8080, threaded=True)





import os
import sqlite3
import subprocess
import pickle
import base64
from flask import Flask, request, render_template_string, session, redirect, make_response
from lxml import etree
import yaml

app = Flask(__name__)
app.secret_key = 'HPVuln-connect-secret'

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
    import sqlite3
    from flask import g
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    from flask import g
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

@app.before_request
def require_login():
    if request.endpoint not in ['login', 'static'] and 'user_id' not in session:
        return redirect('/login')


@app.before_request
def intent_waf():
    from flask import request, abort
    # 1. Anti-Scanner (Block automated tools)
    ua = request.headers.get('User-Agent', '').lower()
    scanners = ['sqlmap', 'nmap', 'zgrab', 'nikto', 'fuzz', 'dirb', 'gobuster', 'masscan', 'acunetix', 'nessus']
    if any(s in ua for s in scanners):
        abort(406, "WAF: Automated scanning tool detected. Access blocked.")
        
    # 2. Intent Confusion (Block dumb fuzzers mixing payloads)
    val = str(request.values).lower()
    if ('union select' in val or 'or 1=1' in val) and ('<script>' in val or 'onerror=' in val):
        abort(406, "WAF: Conflicting payload intents detected. Are you fuzzing? Be precise.")

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/')
        else:
            error = "Invalid Corporate ID or Password"
            
    html = f"""
    <!DOCTYPE html>
    <html><head><title>HPVuln Connect Login</title>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #0f172a; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; color: white; }}
        .card {{ background: #1e293b; padding: 3rem; border-radius: 12px; border: 1px solid rgba(255,255,255,0.1); width: 100%; max-width: 400px; text-align: center; }}
        input {{ width: 100%; padding: 1rem; margin-bottom: 1.5rem; border-radius: 6px; border: 1px solid rgba(255,255,255,0.1); background: #0f172a; color: white; box-sizing: border-box; }}
        .btn {{ width: 100%; padding: 1rem; background: #4f46e5; color: white; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; }}
    </style>
    </head><body>
    <div class="card">
        <img src="/static/images/logo.png?v=3" style="height: 60px; margin-bottom: 2rem;" alt="HPVuln">
        <h2 style="margin-top: 0;">Enterprise Login</h2>
        { f'<p style="color: #ef4444; margin-bottom: 1rem;">{error}</p>' if error else '' }
        <form method="POST">
            <input type="text" name="username" placeholder="Corporate ID" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit" class="btn">Authenticate</button>
        </form>
    </div>
    </body></html>
    """
    return html

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HPVuln Connect | Enterprise Workspace</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #f8fafc;
            --surface: #ffffff;
            --text-main: #0f172a;
            --text-muted: #64748b;
            --primary: #4f46e5;
            --primary-hover: #4338ca;
            --border: #e2e8f0;
            --sidebar-bg: #0f172a;
            --sidebar-text: #e2e8f0;
            --sidebar-hover: #1e293b;
        }
        body { font-family: 'Inter', sans-serif; margin: 0; background: var(--bg); color: var(--text-main); display: flex; height: 100vh; overflow: hidden; -webkit-font-smoothing: antialiased; }
        
        /* Sidebar */
        .sidebar { width: 260px; background: var(--sidebar-bg); color: var(--sidebar-text); display: flex; flex-direction: column; border-right: 1px solid rgba(255,255,255,0.1); }
        .brand { padding: 1.5rem; font-size: 1.25rem; font-weight: 700; color: white; display: flex; align-items: center; gap: 0.75rem; letter-spacing: 1px; border-bottom: 1px solid rgba(255,255,255,0.05); }
        .brand svg { color: #818cf8; }
        .nav-links { padding: 1.5rem 1rem; flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 0.25rem; }
        .nav-links a { text-decoration: none; color: var(--sidebar-text); padding: 0.85rem 1rem; border-radius: 8px; font-size: 0.9rem; font-weight: 500; display: flex; align-items: center; gap: 0.75rem; transition: all 0.2s; }
        .nav-links a:hover { background: var(--sidebar-hover); color: white; transform: translateX(4px); }
        .nav-title { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 1.5px; color: #64748b; font-weight: 700; margin: 1.5rem 0 0.5rem 1rem; }
        
        /* Main Content */
        .main-wrapper { flex: 1; display: flex; flex-direction: column; overflow: hidden; }
        .topbar { background: var(--surface); padding: 1rem 2rem; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; box-shadow: 0 1px 2px rgba(0,0,0,0.02); }
        .search-bar { background: var(--bg); border: 1px solid var(--border); padding: 0.5rem 1rem; border-radius: 6px; width: 300px; font-size: 0.9rem; color: var(--text-main); }
        .user-profile { display: flex; align-items: center; gap: 1rem; font-weight: 500; font-size: 0.9rem; }
        .avatar { width: 36px; height: 36px; border-radius: 50%; background: linear-gradient(135deg, var(--primary), #818cf8); display: flex; align-items: center; justify-content: center; color: white; font-weight: 600; }
        
        .content-scroll { flex: 1; overflow-y: auto; padding: 2.5rem; }
        .content-inner { max-width: 1200px; margin: 0 auto; }
        
        /* Typography & Components inside generated content */
        h1, h2, h3 { color: var(--text-main); margin-top: 0; font-weight: 600; }
        h2 { font-size: 1.75rem; margin-bottom: 0.5rem; letter-spacing: -0.5px; }
        p { color: var(--text-muted); line-height: 1.6; }
        
        .card { background: var(--surface); padding: 2rem; border-radius: 12px; border: 1px solid var(--border); box-shadow: 0 4px 6px -1px rgba(0,0,0,0.02), 0 2px 4px -1px rgba(0,0,0,0.02); margin-bottom: 1.5rem; }
        .card-header { border-bottom: 1px solid var(--border); padding-bottom: 1rem; margin-bottom: 1.5rem; }
        .card-header h3 { margin: 0; font-size: 1.1rem; }
        
        .btn { background: var(--primary); color: white; border: none; padding: 0.6rem 1.2rem; border-radius: 6px; font-size: 0.9rem; font-weight: 500; cursor: pointer; transition: background 0.2s; }
        .btn:hover { background: var(--primary-hover); }
        
        form { display: flex; flex-direction: column; gap: 1rem; margin-top: 1rem; max-width: 500px; }
        input[type="text"], input[type="password"] { padding: 0.75rem; border: 1px solid var(--border); border-radius: 6px; font-family: inherit; }
        
        .grid-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.5rem; margin-top: 2rem; }
    </style>
</head>
<body>
    <aside class="sidebar">
        <div class="brand">
            <img src="/static/images/logo.png?v=3" style="height: 35px;  transform-origin: left center;" alt="HPVuln Connect">
        </div>
        <div class="nav-links">
            <div class="nav-title">Workspace</div>
            <a href="/">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="9"></rect><rect x="14" y="3" width="7" height="5"></rect><rect x="14" y="12" width="7" height="9"></rect><rect x="3" y="16" width="7" height="5"></rect></svg>
                Dashboard
            </a>
            <a href="/profile">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
                Employee Profile
            </a>
            <a href="/search">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
                Directory Search
            </a>
            
            <div class="nav-title">Management</div>
            <a href="/report">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"></line><line x1="12" y1="20" x2="12" y2="4"></line><line x1="6" y1="20" x2="6" y2="14"></line></svg>
                Reporting Analytics
            </a>
            <a href="/admin">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
                Admin Console
            </a>
            
            <div class="nav-title">System</div>
            <a href="/settings">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
                Account Settings
            </a>
            <a href="/api">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>
                Developer API
            </a>
        </div>
    </aside>
    
    <main class="main-wrapper">
        <header class="topbar">
            <div>
                <input type="text" class="search-bar" placeholder="Global search...">
            </div>
            <div class="user-profile">
                <span>Welcome, {{ session.get('username', 'Enterprise Administrator') }}</span>
                <a href="/logout" style="color: var(--primary); text-decoration: none; font-weight: 600; margin-left: 1rem;">Logout</a>
            </div>
        </header>
        
        <div class="content-scroll">
            <div class="content-inner">
                {{ content|safe }}
            </div>
        </div>
    </main>
</body>
</html>
'''

@app.route('/')
def index():
    content = """
    <div style="display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 2rem;">
        <div>
            <h2>Workspace Dashboard</h2>
            <p>Welcome to HPVuln Connect. Here is your enterprise overview.</p>
        </div>
        <button class="btn">Upgrade Subscription</button>
    </div>
    
    <div class="grid-cards">
        <!-- Subscriptions & Billing -->
        <div class="card">
            <div style="font-size: 0.85rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.5rem;">Active Subscription</div>
            <div style="font-size: 2rem; font-weight: 700; color: var(--primary);">Enterprise Plus</div>
            <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 0.5rem;">Next invoice: <strong>$12,400.00</strong> on Nov 1st</div>
            <div style="margin-top: 1rem; border-top: 1px solid var(--border); padding-top: 1rem;">
                <span style="font-size: 0.85rem; background: #ecfdf5; color: #059669; padding: 0.2rem 0.5rem; border-radius: 4px; font-weight: 600;">Coupon 'CORP20' Applied (-20%)</span>
            </div>
        </div>
        
        <!-- Marketplace -->
        <div class="card">
            <div style="font-size: 0.85rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.5rem;">Marketplace Sales</div>
            <div style="font-size: 2rem; font-weight: 700; color: var(--text-main);">$48,294.00</div>
            <div style="font-size: 0.85rem; color: #10b981; margin-top: 0.5rem; font-weight: 500;">&#8593; 14% from last month</div>
            <div style="margin-top: 1rem; border-top: 1px solid var(--border); padding-top: 1rem;">
                <a href="#" style="font-size: 0.85rem; color: var(--primary); text-decoration: none; font-weight: 600;">View Seller Dashboard &rarr;</a>
            </div>
        </div>
        
        <!-- Support Tickets -->
        <div class="card">
            <div style="font-size: 0.85rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 1px; margin-bottom: 0.5rem;">Support Tickets</div>
            <div style="font-size: 2rem; font-weight: 700; color: #f59e0b;">3 Open</div>
            <div style="font-size: 0.85rem; color: var(--text-muted); margin-top: 0.5rem; font-weight: 500;">2 pending attachments</div>
            <div style="margin-top: 1rem; border-top: 1px solid var(--border); padding-top: 1rem;">
                <a href="#" style="font-size: 0.85rem; color: var(--primary); text-decoration: none; font-weight: 600;">Manage Help Center &rarr;</a>
            </div>
        </div>
    </div>
    
    <div class="card" style="margin-top: 2rem;">
        <div class="card-header" style="display: flex; justify-content: space-between; align-items: center;">
            <h3>Cloud Infrastructure & Organizations</h3>
            <button class="btn" style="background: white; color: var(--text-main); border: 1px solid var(--border);">Manage Permissions</button>
        </div>
        <table style="width: 100%; border-collapse: collapse; text-align: left;">
            <thead>
                <tr style="border-bottom: 1px solid var(--border); color: var(--text-muted); font-size: 0.85rem; text-transform: uppercase;">
                    <th style="padding: 1rem 0;">Resource</th>
                    <th style="padding: 1rem 0;">Region</th>
                    <th style="padding: 1rem 0;">Status</th>
                    <th style="padding: 1rem 0;">IAM Role</th>
                </tr>
            </thead>
            <tbody>
                <tr style="border-bottom: 1px solid var(--border);">
                    <td style="padding: 1rem 0; font-weight: 500;">Production Database Cluster</td>
                    <td style="padding: 1rem 0; color: var(--text-muted);">us-east-1</td>
                    <td style="padding: 1rem 0;"><span style="background: #ecfdf5; color: #059669; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600;">Running</span></td>
                    <td style="padding: 1rem 0; color: var(--text-muted);">Database Admin</td>
                </tr>
                <tr style="border-bottom: 1px solid var(--border);">
                    <td style="padding: 1rem 0; font-weight: 500;">Frontend Web Servers (K8s)</td>
                    <td style="padding: 1rem 0; color: var(--text-muted);">eu-west-2</td>
                    <td style="padding: 1rem 0;"><span style="background: #ecfdf5; color: #059669; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600;">Running</span></td>
                    <td style="padding: 1rem 0; color: var(--text-muted);">DevOps</td>
                </tr>
                <tr>
                    <td style="padding: 1rem 0; font-weight: 500;">Storage Bucket (Support Attachments)</td>
                    <td style="padding: 1rem 0; color: var(--text-muted);">us-west-1</td>
                    <td style="padding: 1rem 0;"><span style="background: #fffbeb; color: #d97706; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.75rem; font-weight: 600;">Provisioning</span></td>
                    <td style="padding: 1rem 0; color: var(--text-muted);">Support Agent</td>
                </tr>
            </tbody>
        </table>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/filter_a260', methods=['GET', 'POST'])
def vuln_0_sql_injection__in_band_():
    # Vulnerability: SQL Injection (In-Band)
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    try:
        conn = sqlite3.connect(':memory:')
        conn.execute("CREATE TABLE users (id INT, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'admin')")
        # VULNERABLE SQLi
        res = conn.execute(f"SELECT * FROM users WHERE name = '{data}'").fetchall()
        result = str(res)
    except Exception as e:
        result = str(e)

    content = f"<h2>Dashboard Module</h2><h3>Feature: SQL Injection (In-Band)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/lookup_e774', methods=['GET', 'POST'])
def vuln_1_sql_injection__blind_():
    # Vulnerability: SQL Injection (Blind)
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    try:
        conn = sqlite3.connect(':memory:')
        conn.execute("CREATE TABLE users (id INT, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'admin')")
        # VULNERABLE SQLi
        res = conn.execute(f"SELECT * FROM users WHERE name = '{data}'").fetchall()
        result = str(res)
    except Exception as e:
        result = str(e)

    content = f"<h2>User Profile Module</h2><h3>Feature: SQL Injection (Blind)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/find_39ad', methods=['GET', 'POST'])
def vuln_2_sql_injection__error_based_():
    # Vulnerability: SQL Injection (Error-based)
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    try:
        conn = sqlite3.connect(':memory:')
        conn.execute("CREATE TABLE users (id INT, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'admin')")
        # VULNERABLE SQLi
        res = conn.execute(f"SELECT * FROM users WHERE name = '{data}'").fetchall()
        result = str(res)
    except Exception as e:
        result = str(e)

    content = f"<h2>User Profile Module</h2><h3>Feature: SQL Injection (Error-based)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/internal_service/view_aed0', methods=['GET', 'POST'])
def vuln_3_reflected_xss():
    # Vulnerability: Reflected XSS
    # Mapped to: Internal Service
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>Internal Service Module</h2><h3>Feature: Reflected XSS</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/page_c8b0', methods=['GET', 'POST'])
def vuln_4_stored_xss():
    # Vulnerability: Stored XSS
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Stored XSS</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/render_e461', methods=['GET', 'POST'])
def vuln_5_dom_based_xss():
    # Vulnerability: DOM-based XSS
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: DOM-based XSS</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/content_b202', methods=['GET', 'POST'])
def vuln_6_self_xss():
    # Vulnerability: Self-XSS
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Self-XSS</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/search_4bbc', methods=['GET', 'POST'])
def vuln_7_command_injection():
    # Vulnerability: Command Injection
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {data}", shell=True, text=True)
        except Exception as e:
            result = str(e)

    content = f"<h2>Search Feature Module</h2><h3>Feature: Command Injection</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/internal_service/lookup_665f', methods=['GET', 'POST'])
def vuln_8_blind_command_injection():
    # Vulnerability: Blind Command Injection
    # Mapped to: Internal Service
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {data}", shell=True, text=True)
        except Exception as e:
            result = str(e)

    content = f"<h2>Internal Service Module</h2><h3>Feature: Blind Command Injection</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/files_9969', methods=['GET', 'POST'])
def vuln_9_path_traversal():
    # Vulnerability: Path Traversal
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Path Traversal
    result = f"Processed Path Traversal: {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Path Traversal</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/media_af15', methods=['GET', 'POST'])
def vuln_10_local_file_inclusion():
    # Vulnerability: Local File Inclusion
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Local File Inclusion
    result = f"Processed Local File Inclusion: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Local File Inclusion</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/attachments_d8e6', methods=['GET', 'POST'])
def vuln_11_remote_file_inclusion():
    # Vulnerability: Remote File Inclusion
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Remote File Inclusion
    result = f"Processed Remote File Inclusion: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Remote File Inclusion</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/export_token_ae5a', methods=['GET', 'POST'])
def vuln_12_insecure_direct_object_reference__idor_():
    # Vulnerability: Insecure Direct Object Reference (IDOR)
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Insecure Direct Object Reference (IDOR)
    result = f"Processed Insecure Direct Object Reference (IDOR): {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Insecure Direct Object Reference (IDOR)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/api_endpoint/filter_ae7a', methods=['GET', 'POST'])
def vuln_13_xml_external_entity__xxe__injection():
    # Vulnerability: XML External Entity (XXE) Injection
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)

    content = f"<h2>API Endpoint Module</h2><h3>Feature: XML External Entity (XXE) Injection</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/internal_service/cart_a22c', methods=['GET', 'POST'])
def vuln_14_blind_xxe():
    # Vulnerability: Blind XXE
    # Mapped to: Internal Service
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)

    content = f"<h2>Internal Service Module</h2><h3>Feature: Blind XXE</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/fetch_1ac1', methods=['GET', 'POST'])
def vuln_15_server_side_request_forgery__ssrf_():
    # Vulnerability: Server-Side Request Forgery (SSRF)
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)

    content = f"<h2>User Profile Module</h2><h3>Feature: Server-Side Request Forgery (SSRF)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/ping_9b3c', methods=['GET', 'POST'])
def vuln_16_blind_ssrf():
    # Vulnerability: Blind SSRF
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)

    content = f"<h2>Search Feature Module</h2><h3>Feature: Blind SSRF</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/import_status_11a4', methods=['GET', 'POST'])
def vuln_17_cross_site_request_forgery__csrf_():
    # Vulnerability: Cross-Site Request Forgery (CSRF)
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Cross-Site Request Forgery (CSRF)
    result = f"Processed Cross-Site Request Forgery (CSRF): {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Cross-Site Request Forgery (CSRF)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/proxy_d056', methods=['GET', 'POST'])
def vuln_18_open_redirect():
    # Vulnerability: Open Redirect
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Open Redirect
    result = f"Processed Open Redirect: {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Open Redirect</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/cart_6812', methods=['GET', 'POST'])
def vuln_19_http_request_smuggling():
    # Vulnerability: HTTP Request Smuggling
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing HTTP Request Smuggling
    result = f"Processed HTTP Request Smuggling: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: HTTP Request Smuggling</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/events_c6aa', methods=['GET', 'POST'])
def vuln_20_http_response_splitting():
    # Vulnerability: HTTP Response Splitting
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing HTTP Response Splitting
    result = f"Processed HTTP Response Splitting: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: HTTP Response Splitting</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/filter_d40b', methods=['GET', 'POST'])
def vuln_21_host_header_injection():
    # Vulnerability: Host Header Injection
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Host Header Injection
    result = f"Processed Host Header Injection: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: Host Header Injection</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/search_030b', methods=['GET', 'POST'])
def vuln_22_insecure_cors_configuration():
    # Vulnerability: Insecure CORS Configuration
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Insecure CORS Configuration
    result = f"Processed Insecure CORS Configuration: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: Insecure CORS Configuration</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/internal_service/verify_8c23', methods=['GET', 'POST'])
def vuln_23_broken_authentication():
    # Vulnerability: Broken Authentication
    # Mapped to: Internal Service
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Broken Authentication
    result = f"Processed Broken Authentication: {data}"

    content = f"<h2>Internal Service Module</h2><h3>Feature: Broken Authentication</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/messages_b607', methods=['GET', 'POST'])
def vuln_24_session_fixation():
    # Vulnerability: Session Fixation
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Session Fixation
    result = f"Processed Session Fixation: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Session Fixation</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/invoice_3b25', methods=['GET', 'POST'])
def vuln_25_weak_password_policy():
    # Vulnerability: Weak Password Policy
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Weak Password Policy
    result = f"Processed Weak Password Policy: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Weak Password Policy</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/sync_invoice_7757', methods=['GET', 'POST'])
def vuln_26_lack_of_rate_limiting():
    # Vulnerability: Lack of Rate Limiting
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Lack of Rate Limiting
    result = f"Processed Lack of Rate Limiting: {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Lack of Rate Limiting</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/verify_user_92b4', methods=['GET', 'POST'])
def vuln_27_directory_listing():
    # Vulnerability: Directory Listing
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Directory Listing
    result = f"Processed Directory Listing: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Directory Listing</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/status_f042', methods=['GET', 'POST'])
def vuln_28_information_disclosure_via_http_headers():
    # Vulnerability: Information Disclosure via HTTP Headers
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Information Disclosure via HTTP Headers
    result = f"Processed Information Disclosure via HTTP Headers: {data}"

    content = f"<h2>Account Settings Module</h2><h3>Feature: Information Disclosure via HTTP Headers</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/validate_invoice_bdfb', methods=['GET', 'POST'])
def vuln_29_source_code_disclosure():
    # Vulnerability: Source Code Disclosure
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Source Code Disclosure
    result = f"Processed Source Code Disclosure: {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Source Code Disclosure</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/lookup_8e3c', methods=['GET', 'POST'])
def vuln_30_server_side_template_injection__ssti_():
    # Vulnerability: Server-Side Template Injection (SSTI)
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Server-Side Template Injection (SSTI)
    result = f"Processed Server-Side Template Injection (SSTI): {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Server-Side Template Injection (SSTI)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/export_token_7bba', methods=['GET', 'POST'])
def vuln_31_client_side_prototype_pollution():
    # Vulnerability: Client-Side Prototype Pollution
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Client-Side Prototype Pollution
    result = f"Processed Client-Side Prototype Pollution: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Client-Side Prototype Pollution</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/cart_38b1', methods=['GET', 'POST'])
def vuln_32_server_side_prototype_pollution():
    # Vulnerability: Server-Side Prototype Pollution
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Server-Side Prototype Pollution
    result = f"Processed Server-Side Prototype Pollution: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Server-Side Prototype Pollution</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/clickjacking', methods=['GET', 'POST'])
def vuln_33_clickjacking():
    # Vulnerability: Clickjacking
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Clickjacking
    result = f"Processed Clickjacking: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Clickjacking</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/user_8aaf', methods=['GET', 'POST'])
def vuln_34_content_type_sniffing():
    # Vulnerability: Content-Type Sniffing
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Content-Type Sniffing
    result = f"Processed Content-Type Sniffing: {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Content-Type Sniffing</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/create_messages_72f1', methods=['GET', 'POST'])
def vuln_35_web_cache_poisoning():
    # Vulnerability: Web Cache Poisoning
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Web Cache Poisoning
    result = f"Processed Web Cache Poisoning: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Web Cache Poisoning</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/api_endpoint/assets_68e5', methods=['GET', 'POST'])
def vuln_36_http_verb_tampering():
    # Vulnerability: HTTP Verb Tampering
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing HTTP Verb Tampering
    result = f"Processed HTTP Verb Tampering: {data}"

    content = f"<h2>API Endpoint Module</h2><h3>Feature: HTTP Verb Tampering</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/internal_service/token_d7d0', methods=['GET', 'POST'])
def vuln_37_insecure_password_reset():
    # Vulnerability: Insecure Password Reset
    # Mapped to: Internal Service
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Insecure Password Reset
    result = f"Processed Insecure Password Reset: {data}"

    content = f"<h2>Internal Service Module</h2><h3>Feature: Insecure Password Reset</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/verify_9741', methods=['GET', 'POST'])
def vuln_38_oauth_misconfiguration():
    # Vulnerability: OAuth Misconfiguration
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing OAuth Misconfiguration
    result = f"Processed OAuth Misconfiguration: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: OAuth Misconfiguration</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/access_0f5a', methods=['GET', 'POST'])
def vuln_39_jwt_signature_bypass():
    # Vulnerability: JWT Signature Bypass
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing JWT Signature Bypass
    result = f"Processed JWT Signature Bypass: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: JWT Signature Bypass</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/session_d352', methods=['GET', 'POST'])
def vuln_40_jwt_algorithm_confusion():
    # Vulnerability: JWT Algorithm Confusion
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing JWT Algorithm Confusion
    result = f"Processed JWT Algorithm Confusion: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: JWT Algorithm Confusion</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/access_97fe', methods=['GET', 'POST'])
def vuln_41_jwt_none_algorithm():
    # Vulnerability: JWT None Algorithm
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing JWT None Algorithm
    result = f"Processed JWT None Algorithm: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: JWT None Algorithm</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/api_endpoint/update_cart_74f7', methods=['GET', 'POST'])
def vuln_42_saml_signature_wrapping():
    # Vulnerability: SAML Signature Wrapping
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing SAML Signature Wrapping
    result = f"Processed SAML Signature Wrapping: {data}"

    content = f"<h2>API Endpoint Module</h2><h3>Feature: SAML Signature Wrapping</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/update_user_a0d1', methods=['GET', 'POST'])
def vuln_43_improper_assets_management():
    # Vulnerability: Improper Assets Management
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Improper Assets Management
    result = f"Processed Improper Assets Management: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Improper Assets Management</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/search_3999', methods=['GET', 'POST'])
def vuln_44_websocket_cross_site_websocket_hijacking__cswsh_():
    # Vulnerability: WebSocket Cross-Site WebSocket Hijacking (CSWSH)
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing WebSocket Cross-Site WebSocket Hijacking (CSWSH)
    result = f"Processed WebSocket Cross-Site WebSocket Hijacking (CSWSH): {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: WebSocket Cross-Site WebSocket Hijacking (CSWSH)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/create_invoice_d94b', methods=['GET', 'POST'])
def vuln_45_websocket_message_spoofing():
    # Vulnerability: WebSocket Message Spoofing
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing WebSocket Message Spoofing
    result = f"Processed WebSocket Message Spoofing: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: WebSocket Message Spoofing</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/verify_invoice_4186', methods=['GET', 'POST'])
def vuln_46_insecure_deserialization__java_():
    # Vulnerability: Insecure Deserialization (Java)
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)

    content = f"<h2>Account Settings Module</h2><h3>Feature: Insecure Deserialization (Java)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/verify_search_68fa', methods=['GET', 'POST'])
def vuln_47_insecure_deserialization__php_():
    # Vulnerability: Insecure Deserialization (PHP)
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)

    content = f"<h2>Dashboard Module</h2><h3>Feature: Insecure Deserialization (PHP)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/verify_search_b17e', methods=['GET', 'POST'])
def vuln_48_insecure_deserialization__python_():
    # Vulnerability: Insecure Deserialization (Python)
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)

    content = f"<h2>Account Settings Module</h2><h3>Feature: Insecure Deserialization (Python)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/messages_03e3', methods=['GET', 'POST'])
def vuln_49_buffer_overflow__web_cgi_():
    # Vulnerability: Buffer Overflow (Web CGI)
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Buffer Overflow (Web CGI)
    result = f"Processed Buffer Overflow (Web CGI): {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Buffer Overflow (Web CGI)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/assets_666b', methods=['GET', 'POST'])
def vuln_50_format_string__web_cgi_():
    # Vulnerability: Format String (Web CGI)
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Format String (Web CGI)
    result = f"Processed Format String (Web CGI): {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Format String (Web CGI)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/admin_dashboard/validate_user_807e', methods=['GET', 'POST'])
def vuln_51_exposed_admin_panel():
    # Vulnerability: Exposed Admin Panel
    # Mapped to: Admin Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Exposed Admin Panel
    result = f"Processed Exposed Admin Panel: {data}"

    content = f"<h2>Admin Dashboard Module</h2><h3>Feature: Exposed Admin Panel</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/settings_5c70', methods=['GET', 'POST'])
def vuln_52_subdomain_takeover():
    # Vulnerability: Subdomain Takeover
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Subdomain Takeover
    result = f"Processed Subdomain Takeover: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Subdomain Takeover</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/search_c544', methods=['GET', 'POST'])
def vuln_53_exposed__git_directory():
    # Vulnerability: Exposed .git Directory
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Exposed .git Directory
    result = f"Processed Exposed .git Directory: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Exposed .git Directory</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/files_f77d', methods=['GET', 'POST'])
def vuln_54_exposed__env_file():
    # Vulnerability: Exposed .env File
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Exposed .env File
    result = f"Processed Exposed .env File: {data}"

    content = f"<h2>Account Settings Module</h2><h3>Feature: Exposed .env File</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/delete_token_2d3c', methods=['GET', 'POST'])
def vuln_55_verbose_error_messages():
    # Vulnerability: Verbose Error Messages
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Verbose Error Messages
    result = f"Processed Verbose Error Messages: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Verbose Error Messages</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/settings_d8c0', methods=['GET', 'POST'])
def vuln_56_cookie_without_secure_flag():
    # Vulnerability: Cookie Without Secure Flag
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Cookie Without Secure Flag
    result = f"Processed Cookie Without Secure Flag: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Cookie Without Secure Flag</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/update_user_cb7d', methods=['GET', 'POST'])
def vuln_57_cookie_without_httponly_flag():
    # Vulnerability: Cookie Without HttpOnly Flag
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Cookie Without HttpOnly Flag
    result = f"Processed Cookie Without HttpOnly Flag: {data}"

    content = f"<h2>Account Settings Module</h2><h3>Feature: Cookie Without HttpOnly Flag</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/download_8468', methods=['GET', 'POST'])
def vuln_58_missing_hsts_header():
    # Vulnerability: Missing HSTS Header
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Missing HSTS Header
    result = f"Processed Missing HSTS Header: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: Missing HSTS Header</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/download_3859', methods=['GET', 'POST'])
def vuln_59_missing_security_headers():
    # Vulnerability: Missing Security Headers
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Missing Security Headers
    result = f"Processed Missing Security Headers: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Missing Security Headers</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/api_endpoint/validate_download_0af2', methods=['GET', 'POST'])
def vuln_60_password_autocomplete_enabled():
    # Vulnerability: Password Autocomplete Enabled
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Password Autocomplete Enabled
    result = f"Processed Password Autocomplete Enabled: {data}"

    content = f"<h2>API Endpoint Module</h2><h3>Feature: Password Autocomplete Enabled</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/api_endpoint/payment_5384', methods=['GET', 'POST'])
def vuln_61_http_trace_method_enabled():
    # Vulnerability: HTTP TRACE Method Enabled
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing HTTP TRACE Method Enabled
    result = f"Processed HTTP TRACE Method Enabled: {data}"

    content = f"<h2>API Endpoint Module</h2><h3>Feature: HTTP TRACE Method Enabled</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/attachments_0c09', methods=['GET', 'POST'])
def vuln_62_backup_file_disclosure():
    # Vulnerability: Backup File Disclosure
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Backup File Disclosure
    result = f"Processed Backup File Disclosure: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Backup File Disclosure</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/payment_6c91', methods=['GET', 'POST'])
def vuln_63_git_repository_exposure():
    # Vulnerability: Git Repository Exposure
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Git Repository Exposure
    result = f"Processed Git Repository Exposure: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Git Repository Exposure</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/api_endpoint/ping_aabc', methods=['GET', 'POST'])
def vuln_64_sensitive_information_in_url():
    # Vulnerability: Sensitive Information in URL
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Sensitive Information in URL
    result = f"Processed Sensitive Information in URL: {data}"

    content = f"<h2>API Endpoint Module</h2><h3>Feature: Sensitive Information in URL</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/process_cart_6fcc', methods=['GET', 'POST'])
def vuln_65_ip_address_spoofing_via_http_headers():
    # Vulnerability: IP Address Spoofing via HTTP Headers
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing IP Address Spoofing via HTTP Headers
    result = f"Processed IP Address Spoofing via HTTP Headers: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: IP Address Spoofing via HTTP Headers</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/assets_99fa', methods=['GET', 'POST'])
def vuln_66_referer_dependent_response():
    # Vulnerability: Referer-Dependent Response
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Referer-Dependent Response
    result = f"Processed Referer-Dependent Response: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Referer-Dependent Response</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/download_86aa', methods=['GET', 'POST'])
def vuln_67_user_agent_dependent_response():
    # Vulnerability: User-Agent Dependent Response
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing User-Agent Dependent Response
    result = f"Processed User-Agent Dependent Response: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: User-Agent Dependent Response</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/get_events_dd21', methods=['GET', 'POST'])
def vuln_68_cross_domain_post_request__csrf_():
    # Vulnerability: Cross-Domain POST Request (CSRF)
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Cross-Domain POST Request (CSRF)
    result = f"Processed Cross-Domain POST Request (CSRF): {data}"

    content = f"<h2>Account Settings Module</h2><h3>Feature: Cross-Domain POST Request (CSRF)</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/storage_bedf', methods=['GET', 'POST'])
def vuln_69_cloud_function_rce():
    # Vulnerability: Cloud Function RCE
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Cloud Function RCE
    result = f"Processed Cloud Function RCE: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Cloud Function RCE</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile_management/lookup_2625', methods=['GET', 'POST'])
def vuln_70_variant__sqli_in_user_profile():
    # Vulnerability: Variant: SQLi in User Profile
    # Mapped to: User Profile Management
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    try:
        conn = sqlite3.connect(':memory:')
        conn.execute("CREATE TABLE users (id INT, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'admin')")
        # VULNERABLE SQLi
        res = conn.execute(f"SELECT * FROM users WHERE name = '{data}'").fetchall()
        result = str(res)
    except Exception as e:
        result = str(e)

    content = f"<h2>User Profile Management Module</h2><h3>Feature: Variant: SQLi in User Profile</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/find_0a7e', methods=['GET', 'POST'])
def vuln_71_variant__sqli_in_search():
    # Vulnerability: Variant: SQLi in Search
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    try:
        conn = sqlite3.connect(':memory:')
        conn.execute("CREATE TABLE users (id INT, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'admin')")
        # VULNERABLE SQLi
        res = conn.execute(f"SELECT * FROM users WHERE name = '{data}'").fetchall()
        result = str(res)
    except Exception as e:
        result = str(e)

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Variant: SQLi in Search</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/token_b5cb', methods=['GET', 'POST'])
def vuln_72_variant__sqli_in_login():
    # Vulnerability: Variant: SQLi in Login
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    try:
        conn = sqlite3.connect(':memory:')
        conn.execute("CREATE TABLE users (id INT, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'admin')")
        # VULNERABLE SQLi
        res = conn.execute(f"SELECT * FROM users WHERE name = '{data}'").fetchall()
        result = str(res)
    except Exception as e:
        result = str(e)

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Variant: SQLi in Login</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/display_ef26', methods=['GET', 'POST'])
def vuln_73_variant__xss_in_product_review():
    # Vulnerability: Variant: XSS in Product Review
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>Account Settings Module</h2><h3>Feature: Variant: XSS in Product Review</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/content_03fd', methods=['GET', 'POST'])
def vuln_74_variant__xss_in_support_ticket():
    # Vulnerability: Variant: XSS in Support Ticket
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: Variant: XSS in Support Ticket</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/page_5f27', methods=['GET', 'POST'])
def vuln_75_variant__xss_in_chat():
    # Vulnerability: Variant: XSS in Chat
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Variant: XSS in Chat</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/content_db3a', methods=['GET', 'POST'])
def vuln_76_variant__xss_in_username():
    # Vulnerability: Variant: XSS in Username
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # VULNERABLE XSS
    result = f"Search results for: {data}"

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Variant: XSS in Username</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/invoice_355c', methods=['GET', 'POST'])
def vuln_77_variant__idor_in_messages():
    # Vulnerability: Variant: IDOR in Messages
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: IDOR in Messages
    result = f"Processed Variant: IDOR in Messages: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: Variant: IDOR in Messages</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/data_0245', methods=['GET', 'POST'])
def vuln_78_variant__idor_in_settings():
    # Vulnerability: Variant: IDOR in Settings
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: IDOR in Settings
    result = f"Processed Variant: IDOR in Settings: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Variant: IDOR in Settings</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/download_f5cc', methods=['GET', 'POST'])
def vuln_79_variant__idor_in_payment_methods():
    # Vulnerability: Variant: IDOR in Payment Methods
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: IDOR in Payment Methods
    result = f"Processed Variant: IDOR in Payment Methods: {data}"

    content = f"<h2>Account Settings Module</h2><h3>Feature: Variant: IDOR in Payment Methods</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/api_endpoint/payment_6377', methods=['GET', 'POST'])
def vuln_80_variant__idor_in_documents():
    # Vulnerability: Variant: IDOR in Documents
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: IDOR in Documents
    result = f"Processed Variant: IDOR in Documents: {data}"

    content = f"<h2>API Endpoint Module</h2><h3>Feature: Variant: IDOR in Documents</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/fetch_50da', methods=['GET', 'POST'])
def vuln_81_variant__ssrf_in_webhook_integration():
    # Vulnerability: Variant: SSRF in Webhook Integration
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)

    content = f"<h2>Account Settings Module</h2><h3>Feature: Variant: SSRF in Webhook Integration</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile_management/attachments_56dd', methods=['GET', 'POST'])
def vuln_82_variant__ssrf_in_profile_avatar_fetch():
    # Vulnerability: Variant: SSRF in Profile Avatar Fetch
    # Mapped to: User Profile Management
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)

    content = f"<h2>User Profile Management Module</h2><h3>Feature: Variant: SSRF in Profile Avatar Fetch</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/authentication_gateway/proxy_7f32', methods=['GET', 'POST'])
def vuln_83_variant__ssrf_in_pdf_generator():
    # Vulnerability: Variant: SSRF in PDF Generator
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)

    content = f"<h2>Authentication Gateway Module</h2><h3>Feature: Variant: SSRF in PDF Generator</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/callback_e720', methods=['GET', 'POST'])
def vuln_84_variant__ssrf_in_url_preview():
    # Vulnerability: Variant: SSRF in URL Preview
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)

    content = f"<h2>Dashboard Module</h2><h3>Feature: Variant: SSRF in URL Preview</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/fetch_b979', methods=['GET', 'POST'])
def vuln_85_variant__ssrf_in_import_data():
    # Vulnerability: Variant: SSRF in Import Data
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Variant: SSRF in Import Data</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/query_7d1a', methods=['GET', 'POST'])
def vuln_86_variant__command_injection_in_network_diagnostics():
    # Vulnerability: Variant: Command Injection in Network Diagnostics
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {data}", shell=True, text=True)
        except Exception as e:
            result = str(e)

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Variant: Command Injection in Network Diagnostics</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/lookup_e578', methods=['GET', 'POST'])
def vuln_87_variant__command_injection_in_image_processing():
    # Vulnerability: Variant: Command Injection in Image Processing
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {data}", shell=True, text=True)
        except Exception as e:
            result = str(e)

    content = f"<h2>User Profile Module</h2><h3>Feature: Variant: Command Injection in Image Processing</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/lookup_be28', methods=['GET', 'POST'])
def vuln_88_variant__command_injection_in_video_transcoding():
    # Vulnerability: Variant: Command Injection in Video Transcoding
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {data}", shell=True, text=True)
        except Exception as e:
            result = str(e)

    content = f"<h2>Dashboard Module</h2><h3>Feature: Variant: Command Injection in Video Transcoding</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/query_5d8d', methods=['GET', 'POST'])
def vuln_89_variant__command_injection_in_pdf_export():
    # Vulnerability: Variant: Command Injection in PDF Export
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {data}", shell=True, text=True)
        except Exception as e:
            result = str(e)

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Variant: Command Injection in PDF Export</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/search_d6b5', methods=['GET', 'POST'])
def vuln_90_variant__command_injection_in_backup_utility():
    # Vulnerability: Variant: Command Injection in Backup Utility
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {data}", shell=True, text=True)
        except Exception as e:
            result = str(e)

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Variant: Command Injection in Backup Utility</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/files_6583', methods=['GET', 'POST'])
def vuln_91_variant__path_traversal_in_template_loader():
    # Vulnerability: Variant: Path Traversal in Template Loader
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Path Traversal in Template Loader
    result = f"Processed Variant: Path Traversal in Template Loader: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Variant: Path Traversal in Template Loader</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/download_cb63', methods=['GET', 'POST'])
def vuln_92_variant__path_traversal_in_language_pack():
    # Vulnerability: Variant: Path Traversal in Language Pack
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Path Traversal in Language Pack
    result = f"Processed Variant: Path Traversal in Language Pack: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Variant: Path Traversal in Language Pack</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/files_b335', methods=['GET', 'POST'])
def vuln_93_variant__path_traversal_in_plugin_engine():
    # Vulnerability: Variant: Path Traversal in Plugin Engine
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Path Traversal in Plugin Engine
    result = f"Processed Variant: Path Traversal in Plugin Engine: {data}"

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Variant: Path Traversal in Plugin Engine</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/media_27f3', methods=['GET', 'POST'])
def vuln_94_variant__path_traversal_in_file_download():
    # Vulnerability: Variant: Path Traversal in File Download
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Path Traversal in File Download
    result = f"Processed Variant: Path Traversal in File Download: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Variant: Path Traversal in File Download</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/file_upload_feature/download_1365', methods=['GET', 'POST'])
def vuln_95_variant__path_traversal_in_avatar_upload():
    # Vulnerability: Variant: Path Traversal in Avatar Upload
    # Mapped to: File Upload Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Path Traversal in Avatar Upload
    result = f"Processed Variant: Path Traversal in Avatar Upload: {data}"

    content = f"<h2>File Upload Feature Module</h2><h3>Feature: Variant: Path Traversal in Avatar Upload</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/create_events_be5c', methods=['GET', 'POST'])
def vuln_96_variant__logic_flaw_in_refund_process():
    # Vulnerability: Variant: Logic Flaw in Refund Process
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Logic Flaw in Refund Process
    result = f"Processed Variant: Logic Flaw in Refund Process: {data}"

    content = f"<h2>Search Feature Module</h2><h3>Feature: Variant: Logic Flaw in Refund Process</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/cart_89ac', methods=['GET', 'POST'])
def vuln_97_variant__logic_flaw_in_discount_stacking():
    # Vulnerability: Variant: Logic Flaw in Discount Stacking
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Logic Flaw in Discount Stacking
    result = f"Processed Variant: Logic Flaw in Discount Stacking: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Variant: Logic Flaw in Discount Stacking</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/internal_service/export_search_5a08', methods=['GET', 'POST'])
def vuln_98_variant__logic_flaw_in_subscription_upgrade():
    # Vulnerability: Variant: Logic Flaw in Subscription Upgrade
    # Mapped to: Internal Service
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Logic Flaw in Subscription Upgrade
    result = f"Processed Variant: Logic Flaw in Subscription Upgrade: {data}"

    content = f"<h2>Internal Service Module</h2><h3>Feature: Variant: Logic Flaw in Subscription Upgrade</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/cart_bfef', methods=['GET', 'POST'])
def vuln_99_variant__deserialization_in_session_state():
    # Vulnerability: Variant: Deserialization in Session State
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)

    content = f"<h2>Dashboard Module</h2><h3>Feature: Variant: Deserialization in Session State</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/import_cart_2d22', methods=['GET', 'POST'])
def vuln_100_variant__deserialization_in_cache_object():
    # Vulnerability: Variant: Deserialization in Cache Object
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)

    content = f"<h2>Account Settings Module</h2><h3>Feature: Variant: Deserialization in Cache Object</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/cart_a4d1', methods=['GET', 'POST'])
def vuln_101_variant__deserialization_in_message_queue():
    # Vulnerability: Variant: Deserialization in Message Queue
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Variant: Deserialization in Message Queue</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/sync_download_45c0', methods=['GET', 'POST'])
def vuln_102_variant__deserialization_in_rpc_call():
    # Vulnerability: Variant: Deserialization in RPC Call
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)

    content = f"<h2>Search Feature Module</h2><h3>Feature: Variant: Deserialization in RPC Call</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/download_329c', methods=['GET', 'POST'])
def vuln_103_variant__xxe_in_saml_parsing():
    # Vulnerability: Variant: XXE in SAML Parsing
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)

    content = f"<h2>Dashboard Module</h2><h3>Feature: Variant: XXE in SAML Parsing</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/search_feature/download_2eda', methods=['GET', 'POST'])
def vuln_104_variant__xxe_in_soap_endpoint():
    # Vulnerability: Variant: XXE in SOAP Endpoint
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)

    content = f"<h2>Search Feature Module</h2><h3>Feature: Variant: XXE in SOAP Endpoint</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/checkout_process/messages_a94a', methods=['GET', 'POST'])
def vuln_105_variant__xxe_in_document_parser():
    # Vulnerability: Variant: XXE in Document Parser
    # Mapped to: Checkout Process
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)

    content = f"<h2>Checkout Process Module</h2><h3>Feature: Variant: XXE in Document Parser</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/file_upload_feature/attachments_788a', methods=['GET', 'POST'])
def vuln_106_variant__xxe_in_svg_upload():
    # Vulnerability: Variant: XXE in SVG Upload
    # Mapped to: File Upload Feature
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)

    content = f"<h2>File Upload Feature Module</h2><h3>Feature: Variant: XXE in SVG Upload</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/events_384c', methods=['GET', 'POST'])
def vuln_107_variant__xxe_in_rss_feed_import():
    # Vulnerability: Variant: XXE in RSS Feed Import
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)

    content = f"<h2>User Profile Module</h2><h3>Feature: Variant: XXE in RSS Feed Import</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/account_settings/access_6674', methods=['GET', 'POST'])
def vuln_108_variant__open_redirect_in_login_return_url():
    # Vulnerability: Variant: Open Redirect in Login Return URL
    # Mapped to: Account Settings
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Open Redirect in Login Return URL
    result = f"Processed Variant: Open Redirect in Login Return URL: {data}"

    content = f"<h2>Account Settings Module</h2><h3>Feature: Variant: Open Redirect in Login Return URL</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/user_profile/session_be33', methods=['GET', 'POST'])
def vuln_109_variant__open_redirect_in_oauth_callback():
    # Vulnerability: Variant: Open Redirect in OAuth Callback
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Open Redirect in OAuth Callback
    result = f"Processed Variant: Open Redirect in OAuth Callback: {data}"

    content = f"<h2>User Profile Module</h2><h3>Feature: Variant: Open Redirect in OAuth Callback</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/reporting_module/callback_3f8a', methods=['GET', 'POST'])
def vuln_110_variant__open_redirect_in_logout_destination():
    # Vulnerability: Variant: Open Redirect in Logout Destination
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Open Redirect in Logout Destination
    result = f"Processed Variant: Open Redirect in Logout Destination: {data}"

    content = f"<h2>Reporting Module Module</h2><h3>Feature: Variant: Open Redirect in Logout Destination</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/dashboard/ping_d291', methods=['GET', 'POST'])
def vuln_111_variant__open_redirect_in_language_switcher():
    # Vulnerability: Variant: Open Redirect in Language Switcher
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    

    # Generic reflective endpoint representing Variant: Open Redirect in Language Switcher
    result = f"Processed Variant: Open Redirect in Language Switcher: {data}"

    content = f"<h2>Dashboard Module</h2><h3>Feature: Variant: Open Redirect in Language Switcher</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)



@app.route('/profile')
def profile():
    html = """
    <h2>Employee Profile</h2>
    <p>View and manage employee organizational data.</p>
    <div class="card">
        <div class="card-header">
            <h3>Enterprise Administrator</h3>
        </div>
        <p><strong>Department:</strong> Core Infrastructure</p>
        <p><strong>Clearance Level:</strong> Tier-5 (Global)</p>
        <p><strong>Status:</strong> Active</p>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/search')
def search():
    html = """
    <h2>Directory Search</h2>
    <p>Search the corporate Active Directory for employees, groups, and service principals.</p>
    <div class="card">
        <form>
            <input type="text" placeholder="Search by name, email, or department..." style="width: 100%; max-width: 600px;">
            <button type="button" class="btn" style="width: 150px; margin-top: 1rem;">Search</button>
        </form>
        <div style="margin-top: 2rem; color: var(--text-muted);">
            No search performed yet.
        </div>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/report')
def report():
    html = """
    <h2>Reporting Analytics</h2>
    <p>Enterprise system telemetry and business metrics.</p>
    <div class="grid-cards">
        <div class="card">
            <h3>Q3 Revenue (Projected)</h3>
            <div style="font-size: 2.5rem; font-weight: 700; margin-top: 1rem;">.2B</div>
            <p style="color: #10b981; font-weight: 600;">+12% vs last quarter</p>
        </div>
        <div class="card">
            <h3>Active Users</h3>
            <div style="font-size: 2.5rem; font-weight: 700; margin-top: 1rem;">4.8M</div>
            <p style="color: #10b981; font-weight: 600;">+5% vs last quarter</p>
        </div>
        <div class="card">
            <h3>System Uptime</h3>
            <div style="font-size: 2.5rem; font-weight: 700; margin-top: 1rem;">99.999%</div>
            <p style="color: #64748b; font-weight: 600;">Standard operational parameters</p>
        </div>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/admin')
def admin_console():
    html = """
    <h2>Admin Console</h2>
    <p>Global configuration parameters and access control.</p>
    <div class="card">
        <div class="card-header">
            <h3>System Status</h3>
        </div>
        <p>All core HPVuln services are currently operational.</p>
        <div style="display: flex; gap: 1rem; margin-top: 1.5rem;">
            <button class="btn btn-outline" style="background: transparent; color: var(--text-main); border: 1px solid var(--border);">Restart Services</button>
            <button class="btn btn-outline" style="background: transparent; color: var(--text-main); border: 1px solid var(--border);">Purge Cache</button>
        </div>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/settings')
def settings():
    html = """
    <h2>Account Settings</h2>
    <p>Manage your enterprise preferences.</p>
    <div class="card" style="max-width: 600px;">
        <form>
            <label style="font-weight: 500; font-size: 0.9rem;">Email Address</label>
            <input type="text" value="admin@hpvuln.in" disabled>
            
            <label style="font-weight: 500; font-size: 0.9rem; margin-top: 1rem;">Timezone</label>
            <input type="text" value="UTC (Coordinated Universal Time)">
            
            <button type="button" class="btn" style="margin-top: 2rem;">Save Changes</button>
        </form>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/api')
def api():
    html = """
    <h2>Developer API</h2>
    <p>Generate tokens and read API specifications.</p>
    <div class="card">
        <div class="card-header">
            <h3>API Keys</h3>
        </div>
        <p style="margin-bottom: 1.5rem;">You currently have 1 active API key.</p>
        <div style="background: #f8fafc; padding: 1rem; border: 1px solid var(--border); border-radius: 6px; font-family: monospace;">
            hp_live_948fha98f3h9f8h398hf
        </div>
        <button type="button" class="btn" style="margin-top: 1.5rem;">Revoke Key</button>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)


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

    app.run(host='0.0.0.0', port=8080)




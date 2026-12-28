
import os
import json
import base64
from flask import Flask, request, jsonify, make_response, redirect, render_template_string

app = Flask(__name__)
app.secret_key = 'HPVuln-ad-secret'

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
    from flask import request, session, redirect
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
    from flask import request, session, redirect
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
            error = "Invalid SSO Credentials"
            
    html = f"""
    <!DOCTYPE html>
    <html><head><title>HPVuln SSO Login</title>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #0f172a; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; color: white; }}
        .card {{ background: #1e293b; padding: 3rem; border-radius: 12px; border: 1px solid rgba(255,255,255,0.1); width: 100%; max-width: 400px; text-align: center; }}
        input {{ width: 100%; padding: 1rem; margin-bottom: 1.5rem; border-radius: 6px; border: 1px solid rgba(255,255,255,0.1); background: #0f172a; color: white; box-sizing: border-box; }}
        .btn {{ width: 100%; padding: 1rem; background: #4f46e5; color: white; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; }}
    </style>
    </head><body>
    <div class="card">
        <img src="/static/images/logo.png?v=3" style="height: 60px; margin-bottom: 2rem;" alt="HPVuln">
        <h2 style="margin-top: 0;">Global Enterprise SSO</h2>
        {{ f'<p style="color: #ef4444; margin-bottom: 1rem;">{{error}}</p>' if error else '' }}
        <form method="POST">
            <input type="text" name="username" placeholder="HPVuln ID" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit" class="btn">Authenticate</button>
        </form>
    </div>
    </body></html>
    """
    return html

@app.route('/logout')
def logout():
    from flask import session, redirect
    session.clear()
    return redirect('/login')

@app.errorhandler(404)
def page_not_found(e):
    html = """
    <html><head><title>404 - Not Found</title>
    <style>body { font-family: 'Inter', sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }</style>
    </head><body>
    <div>
        <h1 style="font-size: 5rem; margin-bottom: 0;">404</h1>
        <p style="font-size: 1.5rem; color: #94a3b8;">The requested API endpoint or service does not exist.</p>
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
        <p style="font-size: 1.5rem; color: #94a3b8;">Internal Service Error. Execution failed.</p>
        <a href="/" style="display: inline-block; margin-top: 2rem; padding: 1rem 2rem; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Return Home</a>
    </div>
    </body></html>
    """
    return html, 500


HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Corporate Directory Services</title>
<style>
    body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 0; background: #f0f2f5; color: #333; }
    .header { background: #005a9e; color: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; }
    .header h1 { margin: 0; font-size: 1.5rem; }
    .nav { background: #fff; padding: 0.5rem 2rem; border-bottom: 1px solid #ccc; }
    .nav a { color: #005a9e; text-decoration: none; margin-right: 1rem; font-weight: bold; }
    .content { padding: 2rem; max-width: 1000px; margin: 0 auto; }
    .card { background: #fff; padding: 1.5rem; border-radius: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 1.5rem; }
</style>
</head>
<body>
    <div class="header">
        <h1>CorpNet Directory Management</h1>
        <span>Domain: corp.hpvuln.local</span>
    </div>
    <div class="nav">
        <a href="/">Dashboard</a>
        <a href="/users">Users</a>
        <a href="/computers">Computers</a>
        <a href="/policies">Group Policies</a>
    </div>
    <div class="content">
        <div class="card">
            {{ content|safe }}
        </div>
    </div>
</body>
</html>
'''



@app.route('/', methods=['GET'])
def index():
    from flask import render_template_string
    name = "AD SERVICE"
    html = """
    <!DOCTYPE html>
    <html lang='en'>
    <head>
        <meta charset='UTF-8'>
        <meta name='viewport' content='width=device-width, initial-scale=1.0'>
        <title>HPVuln | {{ name }}</title>
        <link href='https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap' rel='stylesheet'>
        <style>
            :root { --bg: #f8fafc; --surface: #ffffff; --text: #0f172a; --muted: #64748b; --primary: #2563eb; --border: #e2e8f0; }
            body { margin: 0; background-color: var(--bg); color: var(--text); font-family: 'Inter', sans-serif; display: flex; flex-direction: column; min-height: 100vh; }
            
            header { padding: 1.5rem 4rem; background: var(--surface); border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; }
            .brand { display: flex; align-items: center; gap: 0.75rem; font-weight: 700; font-size: 1.25rem; color: #000; letter-spacing: -0.5px; }
            .status-badge { display: flex; align-items: center; gap: 0.5rem; background: #ecfdf5; color: #059669; padding: 0.4rem 1rem; border-radius: 99px; font-size: 0.85rem; font-weight: 600; border: 1px solid #a7f3d0; }
            .status-dot { width: 8px; height: 8px; background: #10b981; border-radius: 50%; }
            
            main { flex: 1; padding: 4rem; max-width: 1000px; margin: 0 auto; width: 100%; }
            .header-content { margin-bottom: 3rem; }
            h1 { font-size: 2.5rem; font-weight: 700; letter-spacing: -1px; margin: 0 0 1rem 0; color: var(--text); }
            p.subtitle { font-size: 1.1rem; color: var(--muted); max-width: 700px; line-height: 1.6; margin: 0; }
            
            .dashboard-card { background: var(--surface); border: 1px solid var(--border); border-radius: 16px; padding: 2.5rem; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05); }
            
            .service-info { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 2rem; margin-bottom: 2rem; padding-bottom: 2rem; border-bottom: 1px solid var(--border); }
            .info-group label { display: block; font-size: 0.85rem; font-weight: 600; color: var(--muted); text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 0.5rem; }
            .info-group div { font-size: 1.1rem; font-weight: 500; }
            
            .actions { display: flex; gap: 1rem; }
            .btn { padding: 0.75rem 1.5rem; border-radius: 8px; font-weight: 500; cursor: pointer; text-decoration: none; display: inline-block; transition: all 0.2s; }
            .btn-primary { background: var(--primary); color: white; border: none; }
            .btn-primary:hover { background: #1d4ed8; }
            .btn-secondary { background: white; color: var(--text); border: 1px solid var(--border); }
            .btn-secondary:hover { background: #f1f5f9; }
            
            .endpoints-list { margin-top: 2rem; }
            .endpoints-list h3 { font-size: 1.1rem; margin-bottom: 1rem; }
            .endpoint-item { display: flex; align-items: center; gap: 1rem; padding: 1rem; background: #f8fafc; border: 1px solid var(--border); border-radius: 8px; margin-bottom: 0.5rem; font-family: monospace; font-size: 0.9rem; }
            .method { background: #e0e7ff; color: #4338ca; padding: 0.2rem 0.5rem; border-radius: 4px; font-weight: 600; font-size: 0.8rem; }
        </style>
    </head>
    <body>
        <header>
            <div class='brand'>
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2L2 7l10 5 10-5-10-5z"></path><path d="M2 17l10 5 10-5"></path><path d="M2 12l10 5 10-5"></path></svg>
                HPVuln
            </div>
            <div class='status-badge'>
                <div class='status-dot'></div>
                Service Active
            </div>
        </header>
        
        <main>
            <div class="header-content">
                <h1>{{ name }}</h1>
                <p class='subtitle'>Internal service management dashboard. Ensure all API requests to this endpoint include valid HPVuln IAM authorization headers.</p>
            </div>
            
            <div class='dashboard-card'>
                <div class="service-info">
                    <div class="info-group">
                        <label>Service Status</label>
                        <div style="color: #059669; display: flex; align-items: center; gap: 0.5rem;">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>
                            Operational
                        </div>
                    </div>
                    <div class="info-group">
                        <label>Access Level</label>
                        <div>Internal Only (VPC)</div>
                    </div>
                    <div class="info-group">
                        <label>Documentation</label>
                        <a href="#" style="color: var(--primary); text-decoration: none;">View Swagger UI &rarr;</a>
                    </div>
                </div>
                
                <div class="actions">
                    <button class="btn btn-primary">Generate API Key</button>
                    <button class="btn btn-secondary">View Audit Logs</button>
                </div>
            </div>
        </main>
    </body>
    </html>
    """
    return render_template_string(html, name=name)



@app.route('/ad/v1/api_endpoint/get_events_968e', methods=['GET', 'POST'])
def ad_0_ad_kerberoasting():
    # Vulnerability: AD Kerberoasting
    # Mapped to: API Endpoint
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')

    # VULNERABLE Kerberoasting (Simulating exposing SPNs / TGS tickets in an API)
    result = "Service Principal Name found: HTTP/corp.hpvuln.local. Ticket Granting Service ticket (TGS) extracted for offline cracking."

    content = f"<h2>API Endpoint</h2><h3>Diagnostic: AD Kerberoasting</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/ad/v1/reporting_module/data_d049', methods=['GET', 'POST'])
def ad_1_ad_as_rep_roasting():
    # Vulnerability: AD AS-REP Roasting
    # Mapped to: Reporting Module
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')

    # VULNERABLE AS-REP Roasting (Simulating exposing AS-REP responses for accounts without pre-auth)
    result = "Account 'svc_backup' does not require Kerberos pre-authentication. AS-REP hash dumped."

    content = f"<h2>Reporting Module</h2><h3>Diagnostic: AD AS-REP Roasting</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/ad/v1/dashboard/user_1246', methods=['GET', 'POST'])
def ad_2_ad_dcsync():
    # Vulnerability: AD DCSync
    # Mapped to: Dashboard
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')

    # VULNERABLE DCSync (Simulating a dashboard endpoint that improperly invokes replication privileges)
    result = "Directory Replication Service (DRS) Remote Protocol initiated. Replicating NTDS.dit hashes."

    content = f"<h2>Dashboard</h2><h3>Diagnostic: AD DCSync</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/ad/v1/authentication_gateway/create_cart_aa1e', methods=['GET', 'POST'])
def ad_3_ad_pass_the_hash():
    # Vulnerability: AD Pass-the-Hash
    # Mapped to: Authentication Gateway
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')

    # VULNERABLE Pass-the-Hash (Simulating an auth gateway that accepts raw NTLM hashes instead of passwords)
    if data:
        result = f"Authentication successful for hash {data}. Session granted."
    else:
        result = "Please provide NTLM hash for authentication gateway."

    content = f"<h2>Authentication Gateway</h2><h3>Diagnostic: AD Pass-the-Hash</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/ad/v1/user_profile/assets_1247', methods=['GET', 'POST'])
def ad_4_ad_golden_ticket():
    # Vulnerability: AD Golden Ticket
    # Mapped to: User Profile
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')

    # VULNERABLE Golden Ticket (Simulating a profile endpoint that trusts any supplied forged PAC/TGT)
    if data:
        result = f"KRBTGT validation bypassed. Forged Ticket Granting Ticket accepted. Domain Admin privileges granted for {data}."
    else:
        result = "Provide ticket data."

    content = f"<h2>User Profile</h2><h3>Diagnostic: AD Golden Ticket</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/ad/v1/file_upload_feature/files_f187', methods=['GET', 'POST'])
def ad_5_variant__xss_in_file_upload_name():
    # Vulnerability: Variant: XSS in File Upload Name
    # Mapped to: File Upload Feature
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')

    # VULNERABLE XSS in File Upload Name
    if data:
        result = f"File uploaded successfully: <b>{data}</b>" # Vulnerable to XSS
    else:
        result = "Upload a file to see its name reflected."

    content = f"<h2>File Upload Feature</h2><h3>Diagnostic: Variant: XSS in File Upload Name</h3><p>{result}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)

@app.route('/ad/v1/search_feature/proxy_a0d9', methods=['GET', 'POST'])
def ad_6_variant__open_redirect_in_ad_tracker():
    # Vulnerability: Variant: Open Redirect in Ad Tracker
    # Mapped to: Search Feature
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')

    # VULNERABLE Open Redirect in Ad Tracker / Search
    if data:
        return redirect(data) # Vulnerable Open Redirect
    else:
        result = "Provide 'data' URL parameter to redirect."

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)


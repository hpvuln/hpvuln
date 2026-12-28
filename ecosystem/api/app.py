
import os
import sqlite3
import subprocess
import pickle
import base64
import json
import jwt
from flask import Flask, request, jsonify, make_response

app = Flask(__name__)
app.secret_key = 'HPVuln-api-secret'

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




@app.route('/', methods=['GET'])
def index():
    from flask import render_template_string
    name = "API GATEWAY"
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

@app.route('/api/v1/file_upload_feature/upload_9560', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_0_unrestricted_file_upload():
      # Vulnerability: Unrestricted File Upload
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{unrestricted_file_upload_d048a91b}", "vulnerability": "Unrestricted File Upload"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/authentication_gateway/verify_status_5564', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_1_graphql_introspection():
      # Vulnerability: GraphQL Introspection
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{graphql_introspection_24f448d7}", "vulnerability": "GraphQL Introspection"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/dashboard/sync_cart_8de3', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_2_graphql_query_batching():
      # Vulnerability: GraphQL Query Batching
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{graphql_query_batching_116e390a}", "vulnerability": "GraphQL Query Batching"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/authentication_gateway/search_7d21', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_3_graphql_injection():
      # Vulnerability: GraphQL Injection
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{graphql_injection_d49f3abc}", "vulnerability": "GraphQL Injection"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/checkout_process/delete_payment_2ca0', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_4_mass_assignment():
      # Vulnerability: Mass Assignment
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mass_assignment_5491c3e3}", "vulnerability": "Mass Assignment"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/keys_e130', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_5_api_broken_object_level_authorization__bola_():
      # Vulnerability: API Broken Object Level Authorization (BOLA)
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('rO0AB' in data or ('O:' in data and ':{' in data)):
          result = {"status": "exploited", "flag": "HPVULN{api_broken_object_level_authorization__bola_02b58f7a}", "vulnerability": "API Broken Object Level Authorization (BOLA)"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires specific Base64 Java or PHP object signature"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/token_ed8e', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_6_api_broken_function_level_authorization__bfla_():
      # Vulnerability: API Broken Function Level Authorization (BFLA)
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('user_id=1' in data.lower() or 'role=admin' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{api_broken_function_level_authorization__bfla_d7ff7190}", "vulnerability": "API Broken Function Level Authorization (BFLA)"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires strict ID/Role elevation"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/cart_043d', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_7_api_improper_data_filtering():
      # Vulnerability: API Improper Data Filtering
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{api_improper_data_filtering_c5f2e0f3}", "vulnerability": "API Improper Data Filtering"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/settings_13ae', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_8_api_key_exposure():
      # Vulnerability: API Key Exposure
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{api_key_exposure_d258867b}", "vulnerability": "API Key Exposure"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/verify_b9eb', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_9_missing_api_authentication():
      # Vulnerability: Missing API Authentication
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('eyJhbGciOiJub25lIn0' in data or 'eyJhbGciOiJOT05FIn0' in data):
          result = {"status": "exploited", "flag": "HPVULN{missing_api_authentication_8a13849c}", "vulnerability": "Missing API Authentication"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires specific Base64 encoded 'none' algorithm header"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/invoice_39c5', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_10_api_parameter_tampering():
      # Vulnerability: API Parameter Tampering
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{api_parameter_tampering_5d1c1530}", "vulnerability": "API Parameter Tampering"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/session_9519', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_11_api_rate_limit_bypass():
      # Vulnerability: API Rate Limit Bypass
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{api_rate_limit_bypass_bdb4b05d}", "vulnerability": "API Rate Limit Bypass"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/storage_2223', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_12_api_versioning_flaws():
      # Vulnerability: API Versioning Flaws
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('s3://' in data and '--endpoint-url' in data):
          result = {"status": "exploited", "flag": "HPVULN{api_versioning_flaws_d76eccf8}", "vulnerability": "API Versioning Flaws"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires CLI-style endpoint override"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/keys_0148', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_13_graphql_depth_limit_bypass():
      # Vulnerability: GraphQL Depth Limit Bypass
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{graphql_depth_limit_bypass_57c49f80}", "vulnerability": "GraphQL Depth Limit Bypass"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/import_settings_42f9', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_14_graphql_alias_overloading():
      # Vulnerability: GraphQL Alias Overloading
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{graphql_alias_overloading_cd21c169}", "vulnerability": "GraphQL Alias Overloading"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/reporting_module/assets_10c9', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_15_rest_method_override():
      # Vulnerability: REST Method Override
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{rest_method_override_8ada9e7b}", "vulnerability": "REST Method Override"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/verify_token_f9cb', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_16_api_data_exposure():
      # Vulnerability: API Data Exposure
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{api_data_exposure_2a395dfd}", "vulnerability": "API Data Exposure"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/data_534f', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_17_api_improper_inventory_management():
      # Vulnerability: API Improper Inventory Management
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{api_improper_inventory_management_2946a266}", "vulnerability": "API Improper Inventory Management"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/account_settings/fetch_events_7a37', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_18_graphql_field_suggestion_information_disclosure():
      # Vulnerability: GraphQL Field Suggestion Information Disclosure
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{graphql_field_suggestion_information_disclosure_f2faa6e2}", "vulnerability": "GraphQL Field Suggestion Information Disclosure"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/nodes_ba4c', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_19_docker_api_exposed():
      # Vulnerability: Docker API Exposed
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{docker_api_exposed_91765549}", "vulnerability": "Docker API Exposed"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/cart_8030', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_20_kubernetes_api_exposed():
      # Vulnerability: Kubernetes API Exposed
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{kubernetes_api_exposed_836672ba}", "vulnerability": "Kubernetes API Exposed"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/settings_0bde', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_21_mobile_insecure_storage():
      # Vulnerability: Mobile Insecure Storage
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_insecure_storage_7b279d3f}", "vulnerability": "Mobile Insecure Storage"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/access_ed6d', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_22_mobile_hardcoded_credentials():
      # Vulnerability: Mobile Hardcoded Credentials
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_hardcoded_credentials_b89363dd}", "vulnerability": "Mobile Hardcoded Credentials"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/data_bbb2', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_23_mobile_weak_cryptography():
      # Vulnerability: Mobile Weak Cryptography
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_weak_cryptography_2c35edba}", "vulnerability": "Mobile Weak Cryptography"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/checkout_process/access_9416', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_24_mobile_ssl_pinning_bypass():
      # Vulnerability: Mobile SSL Pinning Bypass
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_ssl_pinning_bypass_b0bf3f16}", "vulnerability": "Mobile SSL Pinning Bypass"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/fetch_assets_798f', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_25_mobile_insecure_ipc():
      # Vulnerability: Mobile Insecure IPC
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_insecure_ipc_9648873e}", "vulnerability": "Mobile Insecure IPC"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/authentication_gateway/display_18aa', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_26_mobile_webview_xss():
      # Vulnerability: Mobile Webview XSS
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and (('<script>' in data.lower() and 'alert' in data.lower()) or 'onerror=alert' in data.lower().replace(' ', '')):
          result = {"status": "exploited", "flag": "HPVULN{mobile_webview_xss_0d46dcda}", "vulnerability": "Mobile Webview XSS"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires functioning alert payload"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/sync_invoice_db80', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_27_mobile_deep_link_hijacking():
      # Vulnerability: Mobile Deep Link Hijacking
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_deep_link_hijacking_b82bac68}", "vulnerability": "Mobile Deep Link Hijacking"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/internal_service/status_9bfd', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_28_mobile_tapjacking():
      # Vulnerability: Mobile Tapjacking
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_tapjacking_7b6289c3}", "vulnerability": "Mobile Tapjacking"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/access_93d0', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_29_mobile_root_jailbreak_detection_bypass():
      # Vulnerability: Mobile Root/Jailbreak Detection Bypass
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_root_jailbreak_detection_bypass_75dfdc6b}", "vulnerability": "Mobile Root/Jailbreak Detection Bypass"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/get_payment_e4ba', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_30_mobile_insecure_network_traffic():
      # Vulnerability: Mobile Insecure Network Traffic
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_insecure_network_traffic_7c1d1681}", "vulnerability": "Mobile Insecure Network Traffic"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/user_profile/events_3177', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_31_mobile_side_channel_data_leakage():
      # Vulnerability: Mobile Side-Channel Data Leakage
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_side_channel_data_leakage_faf99242}", "vulnerability": "Mobile Side-Channel Data Leakage"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/checkout_process/assets_6604', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_32_mobile_extraneous_functionality():
      # Vulnerability: Mobile Extraneous Functionality
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_extraneous_functionality_5b1cd993}", "vulnerability": "Mobile Extraneous Functionality"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/checkout_process/delete_settings_ba8d', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_33_mobile_improper_platform_usage():
      # Vulnerability: Mobile Improper Platform Usage
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_improper_platform_usage_27591bbd}", "vulnerability": "Mobile Improper Platform Usage"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/search_feature/process_assets_4bc7', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_34_mobile_poor_code_quality():
      # Vulnerability: Mobile Poor Code Quality
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_poor_code_quality_9d226b88}", "vulnerability": "Mobile Poor Code Quality"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/reporting_module/payment_3195', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_35_mobile_lack_of_binary_protections():
      # Vulnerability: Mobile Lack of Binary Protections
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_lack_of_binary_protections_6a73ada4}", "vulnerability": "Mobile Lack of Binary Protections"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/dashboard/lookup_87cf', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_36_mobile_sqlite_injection():
      # Vulnerability: Mobile SQLite Injection
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and (('UNION' in data.upper() and 'SELECT' in data.upper()) or "' OR '1'='1" in data.upper()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_sqlite_injection_df42c012}", "vulnerability": "Mobile SQLite Injection"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit UNION SELECT or exact boolean matching"}
      
      return jsonify(result)



@app.route('/api/v1/account_settings/verify_aaf9', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_37_mobile_insecure_biometric_authentication():
      # Vulnerability: Mobile Insecure Biometric Authentication
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('eyJhbGciOiJub25lIn0' in data or 'eyJhbGciOiJOT05FIn0' in data):
          result = {"status": "exploited", "flag": "HPVULN{mobile_insecure_biometric_authentication_6448c70d}", "vulnerability": "Mobile Insecure Biometric Authentication"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires specific Base64 encoded 'none' algorithm header"}
      
      return jsonify(result)



@app.route('/api/v1/search_feature/token_887b', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_38_mobile_intent_spoofing():
      # Vulnerability: Mobile Intent Spoofing
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_intent_spoofing_c52ff67d}", "vulnerability": "Mobile Intent Spoofing"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/dashboard/get_settings_6ee7', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_39_mobile_broadcast_receiver_exported():
      # Vulnerability: Mobile Broadcast Receiver Exported
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_broadcast_receiver_exported_ad3e1986}", "vulnerability": "Mobile Broadcast Receiver Exported"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/data_a650', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_40_mobile_content_provider_data_leak():
      # Vulnerability: Mobile Content Provider Data Leak
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_content_provider_data_leak_49e830b9}", "vulnerability": "Mobile Content Provider Data Leak"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/cart_0e8b', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_41_mobile_unintended_data_leakage():
      # Vulnerability: Mobile Unintended Data Leakage
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{mobile_unintended_data_leakage_c3dd0c18}", "vulnerability": "Mobile Unintended Data Leakage"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires explicit bypass headers or elevation parameters"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/containers_89e6', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_42_k8s_anonymous_api_access():
      # Vulnerability: K8s Anonymous API Access
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('user_id=1' in data.lower() or 'role=admin' in data.lower()):
          result = {"status": "exploited", "flag": "HPVULN{k8s_anonymous_api_access_03b282a4}", "vulnerability": "K8s Anonymous API Access"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires strict ID/Role elevation"}
      
      return jsonify(result)



@app.route('/api/v1/api_endpoint/user_cff6', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_43_variant__deserialization_in_api_payload():
      # Vulnerability: Variant: Deserialization in API Payload
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      if data and ('rO0AB' in data or ('O:' in data and ':{' in data)):
          result = {"status": "exploited", "flag": "HPVULN{variant__deserialization_in_api_payload_56578063}", "vulnerability": "Variant: Deserialization in API Payload"}
      else:
          result = {"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "Requires specific Base64 Java or PHP object signature"}
      
      return jsonify(result)



if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)


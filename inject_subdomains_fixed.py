import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\core\app.py'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

subdomain_logic = '''
from flask import request, abort, redirect
import random
import hashlib

@app.before_request
def handle_subdomains():
    host = request.headers.get('Host', '')
    
    # Allow localhost, 127.0.0.1, or core without subdomain interference
    # If the user accesses http://localhost or http://127.0.0.1, the host doesn't have a subdomain.
    if host.startswith('localhost') or host.startswith('127.0.0.1') or host.startswith('core') or host.count('.') == 0:
        return
        
    # If the request comes with a subdomain (e.g., dev.localhost, staging.hpvuln.local)
    parts = host.split('.')
    if len(parts) > 1:
        subdomain = parts[0].lower()
        
        # Don't intercept 'www'
        if subdomain == 'www':
            return
            
        # Map subdomains to realistic enterprise responses
        h = int(hashlib.md5(subdomain.encode()).hexdigest(), 16)
        
        # Categories of enterprise subdomains
        categories = ['vpn', 'dev', 'staging', 'admin', 'git', 'metrics', 'mail', 'sso', 'docs', 'legacy']
        cat = categories[h % len(categories)]
        
        # If the user specifically wrote "vpn", let's force it to "vpn" category for the best demo
        if subdomain == 'vpn': cat = 'vpn'
        elif subdomain == 'dev': cat = 'dev'
        elif subdomain == 'admin': cat = 'admin'
        elif subdomain == 'grafana' or subdomain == 'metrics': cat = 'metrics'
        
        if cat == 'vpn':
            html = f"""
            <html><head><title>Secure Global Protect | {{subdomain.upper()}}</title>
            <style>body {{ font-family: -apple-system, sans-serif; background: #000; color: #fff; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; }}
            .card {{ background: #111; padding: 3rem; border-radius: 8px; border-top: 4px solid #3b82f6; width: 350px; text-align: center; box-shadow: 0 10px 25px rgba(0,0,0,0.5); }}
            input {{ width: 100%; padding: 0.75rem; margin-bottom: 1rem; border: 1px solid #333; background: #000; color: #fff; box-sizing: border-box; border-radius: 4px; }}
            button {{ width: 100%; padding: 0.75rem; background: #3b82f6; color: white; border: none; border-radius: 4px; font-weight: bold; cursor: pointer; }}
            </style></head><body>
            <div class="card">
                <img src="/static/images/logo.png?v=3" style="height: 40px; margin-bottom: 1rem;">
                <h3 style="margin-top: 0; color: #9ca3af;">Zero-Trust VPN Gateway</h3>
                <p style="font-size: 0.8rem; color: #6b7280; margin-bottom: 2rem;">Authorized Personnel Only. Connections are monitored.</p>
                <input type="text" placeholder="Username / Certificate ID">
                <input type="password" placeholder="Passcode / RSA Token">
                <button>Authenticate</button>
            </div></body></html>
            """
            return html, 401
            
        elif cat == 'admin' or cat == 'legacy':
            html = f"""
            <html><head><title>Admin Console | {{subdomain}}</title>
            <style>body {{ font-family: 'Courier New', monospace; background: #0a0a0a; color: #00ff00; padding: 2rem; }}</style>
            </head><body>
            <h1>SYSTEM MANAGEMENT INTERFACE</h1>
            <p>WARNING: UNAUTHORIZED ACCESS PROHIBITED</p>
            <hr style="border-color: #00ff00;">
            <p>Error: Active Directory SSO Token Missing.</p>
            <p>Please login via the central identity provider.</p>
            <p>Diagnostic Code: {{h}}</p>
            </body></html>
            """
            return html, 403
            
        elif cat == 'metrics':
            html = f"""
            <html><head><title>Grafana - {{subdomain}}</title>
            <style>body {{ font-family: sans-serif; background: #181b1f; color: #c8c9ca; margin: 0; }}
            .nav {{ background: #202226; padding: 1rem; display: flex; justify-content: space-between; border-bottom: 1px solid #2c3235; }}
            .panel {{ margin: 2rem; border: 1px solid #2c3235; padding: 2rem; background: #202226; text-align: center; border-radius: 3px; }}
            </style></head><body>
            <div class="nav"><strong>System Observability</strong><span>Guest Session</span></div>
            <div class="panel">
                <h2 style="color: #e02f44;">Access Denied</h2>
                <p>You do not have permission to view this dashboard.</p>
            </div>
            </body></html>
            """
            return html, 403
            
        elif cat == 'dev' or cat == 'staging':
            html = f"""
            <html><head><title>Maintenance | {{subdomain}}</title>
            <style>body {{ font-family: system-ui; background: #f3f4f6; color: #374151; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; text-align: center; }}</style>
            </head><body>
            <div>
                <h1 style="font-size: 3rem; color: #111827;">Environment Paused</h1>
                <p>This {{cat}} environment is currently scaled down to zero to save costs.</p>
                <p style="color: #6b7280; font-size: 0.9rem;">Trigger a deployment in CI/CD to wake up the service.</p>
            </div>
            </body></html>
            """
            return html, 503
            
        else:
            html = f"""
            <html><head><title>Not Found</title></head>
            <body style="font-family: sans-serif; background: #fff; padding: 50px;">
            <h2>404 - Not Found</h2>
            <p>The requested service "<b>{{subdomain}}</b>" was not found on this node.</p>
            <hr>
            <address>Global Load Balancer / Enterprise Routing Layer</address>
            </body></html>
            """
            return html, 404

'''

# Inject before @app.route('/')
if 'def handle_subdomains():' not in content:
    content = content.replace("@app.route('/')", subdomain_logic + "\\n\\n@app.route('/')")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("Subdomain wildcard logic injected using replace.")

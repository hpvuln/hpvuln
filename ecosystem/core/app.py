from flask import Flask, render_template_string
import os

app = Flask(__name__)

BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HPVuln | {{ title }}</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root { 
            --bg: #f8fafc; 
            --surface: #ffffff; 
            --text-main: #0f172a; 
            --text-muted: #475569; 
            --primary: #0f172a; 
            --primary-hover: #1e293b;
            --accent: #2563eb; 
            --border: #e2e8f0;
            --max-width: 1200px;
        }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Inter', sans-serif; background-color: var(--bg); color: var(--text-main); line-height: 1.5; -webkit-font-smoothing: antialiased; display: flex; flex-direction: column; min-height: 100vh; }
        
        /* Unified Compact Header */
        header { background: var(--surface); border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 1000; }
        .header-container { max-width: var(--max-width); margin: 0 auto; padding: 0 2rem; display: flex; justify-content: space-between; align-items: center; height: 72px; }
        
        .brand { font-size: 1.25rem; font-weight: 700; letter-spacing: -0.5px; display: flex; align-items: center; gap: 0.5rem; text-decoration: none; color: var(--text-main); }
        .brand svg { width: 24px; height: 24px; color: var(--accent); }
        
        .nav-links { display: flex; gap: 1.5rem; align-items: center; }
        .nav-links a { text-decoration: none; color: var(--text-muted); font-weight: 500; font-size: 0.9rem; transition: color 0.2s; }
        .nav-links a:hover, .nav-links a.active { color: var(--text-main); }
        
        .nav-actions { display: flex; gap: 1.25rem; align-items: center; border-left: 1px solid var(--border); padding-left: 1.5rem; margin-left: 0.5rem; }
        .nav-actions a { color: var(--text-muted); text-decoration: none; transition: color 0.2s; display: flex; align-items: center; }
        .nav-actions a:hover { color: var(--text-main); }
        .btn { background: var(--primary); color: white !important; padding: 0.5rem 1.25rem; border-radius: 6px; font-weight: 500; font-size: 0.9rem; transition: background 0.2s; border: none; cursor: pointer; text-decoration: none; display: inline-flex; justify-content: center; align-items: center; }
        .btn:hover { background: var(--primary-hover); }
        .btn-outline { background: transparent; color: var(--text-main) !important; border: 1px solid var(--border); }
        .btn-outline:hover { background: var(--bg); }
        
        main { flex: 1; }
        .container { max-width: var(--max-width); margin: 0 auto; padding: 3rem 2rem; }
        
        /* Typography */
        h1, h2, h3 { color: var(--text-main); font-weight: 700; letter-spacing: -0.5px; margin-bottom: 1rem; }
        h1 { font-size: 2.5rem; line-height: 1.2; }
        h2 { font-size: 1.75rem; }
        h3 { font-size: 1.25rem; }
        p { color: var(--text-muted); margin-bottom: 1.5rem; font-size: 1.05rem; }
        
        /* Footer */
        footer { background: var(--surface); border-top: 1px solid var(--border); padding: 3rem 0; margin-top: auto; }
        .footer-container { max-width: var(--max-width); margin: 0 auto; padding: 0 2rem; display: flex; justify-content: space-between; align-items: flex-start; }
        .footer-links { display: flex; gap: 3rem; }
        .footer-col { display: flex; flex-direction: column; gap: 0.75rem; }
        .footer-col strong { font-size: 0.9rem; color: var(--text-main); }
        .footer-col a { color: var(--text-muted); text-decoration: none; font-size: 0.9rem; }
        .footer-col a:hover { color: var(--accent); }
        
        {{ page_style }}
    </style>
</head>
<body>
    <header>
        <div class="header-container">
            <div style="display: flex; align-items: center; gap: 2rem;">
                <a href="/" class="brand">
                    <img src="/static/images/logo.png?v=3" style="height: 50px;  transform-origin: left center;" alt="HPVuln">
                </a>
                <nav class="nav-links">
                    <a href="http://localhost:8081" class="{{ 'active' if active_nav == 'shop' else '' }}">Shop</a>
                    <a href="/services" class="{{ 'active' if active_nav == 'services' else '' }}">Services</a>
                    <a href="http://localhost:8082" class="{{ 'active' if active_nav == 'banking' else '' }}">Banking</a>
                    <a href="http://localhost:8083" class="{{ 'active' if active_nav == 'business' else '' }}">Business</a>
                    <a href="/developer" class="{{ 'active' if active_nav == 'developer' else '' }}">Developer</a>
                    <a href="/support" class="{{ 'active' if active_nav == 'support' else '' }}">Support</a>
                </nav>
            </div>
            <div class="nav-actions">
                <a href="#" aria-label="Search"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg></a>
                <a href="http://localhost:8081/cart" aria-label="Cart"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="9" cy="21" r="1"></circle><circle cx="20" cy="21" r="1"></circle><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"></path></svg></a>
                <a href="http://localhost:8081/profile" class="btn">Account</a>
            </div>
        </div>
    </header>
    
    <main>
        {{ page_content|safe }}
    </main>
    
    <footer>
        <div class="footer-container">
            <div>
                <a href="/" class="brand" style="margin-bottom: 1rem;">
                    <img src="/static/images/logo.png?v=3" style="height: 50px;  transform-origin: left center;" alt="HPVuln">
                </a>
                <p style="font-size: 0.85rem; max-width: 250px;">A unified platform for commerce, finance, business, and cloud infrastructure.</p>
                <div style="font-size: 0.8rem; color: var(--text-muted);">&copy; 2026 HPVuln Inc. All rights reserved.</div>
            </div>
            <div class="footer-links">
                <div class="footer-col">
                    <strong>Products</strong>
                    <a href="http://localhost:8081">Commerce</a>
                    <a href="http://localhost:8082">Financial</a>
                    <a href="http://localhost:8083">Workspace</a>
                </div>
                <div class="footer-col">
                    <strong>Resources</strong>
                    <a href="/developer">Documentation</a>
                    <a href="/support">Help Center</a>
                    <a href="#">System Status</a>
                </div>
                <div class="footer-col">
                    <strong>Company</strong>
                    <a href="#">About Us</a>
                    <a href="#">Privacy</a>
                    <a href="#">Terms</a>
                </div>
            </div>
        </div>
    </footer>
</body>
</html>
"""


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

\n\n@app.route('/')
def home():
    content = """
    <div class="container" style="padding-top: 4rem; padding-bottom: 4rem;">
        <div style="max-width: 700px;">
            <h1>One connected platform for commerce, finance, business and cloud.</h1>
            <p>HPVuln integrates enterprise-grade financial services, globally scalable cloud infrastructure, and seamless digital commerce into a single unified ecosystem.</p>
            <div style="display: flex; gap: 1rem; margin-top: 2rem;">
                <a href="http://localhost:8081" class="btn">Shop Hardware</a>
                <a href="http://localhost:8083" class="btn btn-outline">Enter Workspace</a>
            </div>
        </div>
        
        <div style="margin-top: 5rem; display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem;">
            <div style="background: var(--surface); border: 1px solid var(--border); padding: 2rem; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2" style="margin-bottom: 1rem;"><rect x="2" y="5" width="20" height="14" rx="2"></rect><line x1="2" y1="10" x2="22" y2="10"></line></svg>
                <h3>Digital Banking</h3>
                <p style="font-size: 0.95rem;">High-frequency wire transfers, encrypted statements, and elite corporate financial management.</p>
                <a href="http://localhost:8082" style="color: var(--accent); text-decoration: none; font-weight: 500; font-size: 0.9rem;">Access Banking &rarr;</a>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); padding: 2rem; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2" style="margin-bottom: 1rem;"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path><circle cx="9" cy="7" r="4"></circle></svg>
                <h3>Enterprise Workspace</h3>
                <p style="font-size: 0.95rem;">Single sign-on, employee dashboards, organization management, and secure document sharing.</p>
                <a href="http://localhost:8083" style="color: var(--accent); text-decoration: none; font-weight: 500; font-size: 0.9rem;">Open Workspace &rarr;</a>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); padding: 2rem; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2" style="margin-bottom: 1rem;"><polyline points="16 18 22 12 16 6"></polyline><polyline points="8 6 2 12 8 18"></polyline></svg>
                <h3>Developer APIs</h3>
                <p style="font-size: 0.95rem;">RESTful endpoints and GraphQL engines powering our massive microservice backend architecture.</p>
                <a href="/developer" style="color: var(--accent); text-decoration: none; font-weight: 500; font-size: 0.9rem;">View Documentation &rarr;</a>
            </div>
        </div>
    </div>
    """
    return render_template_string(BASE_TEMPLATE, title="Home", active_nav="home", page_content=content, page_style="")

@app.route('/services')
def services():
    content = """
    <div class="container">
        <h1 style="margin-bottom: 0.5rem;">Services & Pricing</h1>
        <p>Choose the right subscription plan for your organization's infrastructure.</p>
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem; margin-top: 3rem;">
            <div style="background: var(--surface); border: 1px solid var(--border); padding: 2.5rem; border-radius: 12px;">
                <h3>Cloud Basic</h3>
                <div style="font-size: 2.5rem; font-weight: 700; color: var(--text-main); margin: 1rem 0;"><span style="font-size: 1rem; color: var(--text-muted); font-weight: 400;">/mo</span></div>
                <ul style="list-style: none; margin: 2rem 0; display: flex; flex-direction: column; gap: 0.75rem;">
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> 1TB Storage</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> 5 Team Members</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Basic Support</li>
                </ul>
                <button class="btn btn-outline" style="width: 100%; cursor: not-allowed; opacity: 0.7;">Current Plan</button>
            </div>
            <div style="background: var(--surface); border: 2px solid var(--accent); padding: 2.5rem; border-radius: 12px; position: relative;">
                <div style="position: absolute; top: -12px; right: 24px; background: var(--accent); color: white; padding: 4px 12px; border-radius: 99px; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.5px;">RECOMMENDED</div>
                <h3>Cloud Pro</h3>
                <div style="font-size: 2.5rem; font-weight: 700; color: var(--text-main); margin: 1rem 0;"><span style="font-size: 1rem; color: var(--text-muted); font-weight: 400;">/mo</span></div>
                <ul style="list-style: none; margin: 2rem 0; display: flex; flex-direction: column; gap: 0.75rem;">
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> 10TB Storage</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Unlimited Team Members</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Priority Support</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Advanced API Access</li>
                </ul>
                <button class="btn" style="width: 100%;" onclick="openUpgradeModal('Cloud Pro', 199)">Upgrade to Pro</button>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); padding: 2.5rem; border-radius: 12px;">
                <h3>Enterprise</h3>
                <div style="font-size: 2.5rem; font-weight: 700; color: var(--text-main); margin: 1rem 0;">Custom</div>
                <ul style="list-style: none; margin: 2rem 0; display: flex; flex-direction: column; gap: 0.75rem;">
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Unlimited Storage</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Custom Integrations</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Dedicated Account Manager</li>
                </ul>
                <button class="btn btn-outline" style="width: 100%;" onclick="openUpgradeModal('Enterprise', 'Custom')">Contact Sales</button>
            </div>
        </div>
    </div>

    <!-- Upgrade Modal -->
    <div id="upgradeModal" style="display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(15, 23, 42, 0.8); backdrop-filter: blur(4px); z-index: 1000; align-items: center; justify-content: center;">
        <div style="background: var(--surface); width: 100%; max-width: 450px; border-radius: 12px; border: 1px solid var(--border); overflow: hidden; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);">
            <div style="padding: 1.5rem; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center;">
                <h3 style="margin: 0;" id="modalTitle">Confirm Upgrade</h3>
                <button onclick="closeModal()" style="background: none; border: none; color: var(--text-muted); cursor: pointer; font-size: 1.5rem;">&times;</button>
            </div>
            <div style="padding: 2rem;">
                <p style="margin-top: 0; color: var(--text-muted);">You are about to upgrade your infrastructure plan.</p>
                
                <div style="background: var(--bg); padding: 1.5rem; border-radius: 8px; border: 1px solid var(--border); margin: 1.5rem 0;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                        <span style="color: var(--text-muted);">Selected Plan</span>
                        <strong id="planName">Cloud Pro</strong>
                    </div>
                    <div style="display: flex; justify-content: space-between;">
                        <span style="color: var(--text-muted);">Monthly Cost</span>
                        <strong id="planPrice" style="color: var(--accent);">.00</strong>
                    </div>
                </div>
                
                <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1.5rem; color: var(--text-muted); font-size: 0.9rem;">
                    <svg width="20" height="20" stroke="currentColor" fill="none"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
                    Payment will be processed securely via HPVuln Bank SSO.
                </div>
                
                <button id="confirmBtn" class="btn" style="width: 100%;" onclick="processPayment()">Confirm Payment & Upgrade</button>
                <div id="loadingState" style="display: none; text-align: center; color: var(--accent); padding: 0.5rem 0;">
                    Processing secure transaction...
                </div>
                <div id="successState" style="display: none; text-align: center; color: #10b981; padding: 0.5rem 0; font-weight: 600;">
                    Upgrade Successful! Redirecting...
                </div>
            </div>
        </div>
    </div>
    
    <script>
        function openUpgradeModal(plan, price) {
            document.getElementById('planName').innerText = plan;
            document.getElementById('planPrice').innerText = price === 'Custom' ? 'Contact Sales' : '$' + price + '.00';
            
            if (price === 'Custom') {
                document.getElementById('modalTitle').innerText = 'Contact Enterprise Sales';
                document.getElementById('confirmBtn').innerText = 'Send Inquiry';
            } else {
                document.getElementById('modalTitle').innerText = 'Confirm Upgrade';
                document.getElementById('confirmBtn').innerText = 'Confirm Payment & Upgrade';
            }
            
            document.getElementById('upgradeModal').style.display = 'flex';
        }
        
        function closeModal() {
            document.getElementById('upgradeModal').style.display = 'none';
            document.getElementById('confirmBtn').style.display = 'block';
            document.getElementById('loadingState').style.display = 'none';
            document.getElementById('successState').style.display = 'none';
        }
        
        function processPayment() {
            document.getElementById('confirmBtn').style.display = 'none';
            document.getElementById('loadingState').style.display = 'block';
            
            setTimeout(() => {
                document.getElementById('loadingState').style.display = 'none';
                document.getElementById('successState').style.display = 'block';
                
                setTimeout(() => {
                    closeModal();
                    alert('Successfully upgraded to ' + document.getElementById('planName').innerText + '! The transaction has been recorded in your HPVuln Bank account.');
                }, 1500);
            }, 2000);
        }
    </script>
    """
    return render_template_string(BASE_TEMPLATE, title="Services", active_nav="services", page_content=content, page_style="")

@app.route('/developer')
def developer():
    content = """
    <div class="container">
        <div style="display: flex; justify-content: space-between; align-items: flex-end; margin-bottom: 3rem;">
            <div>
                <h1 style="margin-bottom: 0.5rem;">Developer Portal</h1>
                <p>Manage your API keys, read documentation, and configure webhooks.</p>
            </div>
            <button class="btn">Generate New API Key</button>
        </div>
        
        <div style="display: grid; grid-template-columns: 1fr 3fr; gap: 3rem;">
            <div style="display: flex; flex-direction: column; gap: 0.5rem;">
                <a href="#" style="padding: 0.75rem 1rem; background: var(--surface); border: 1px solid var(--border); border-radius: 6px; text-decoration: none; color: var(--text-main); font-weight: 500;">Overview</a>
                <a href="http://localhost:8084" style="padding: 0.75rem 1rem; text-decoration: none; color: var(--text-muted); font-weight: 500;">REST APIs (Port 8084)</a>
                <a href="http://localhost:8085" style="padding: 0.75rem 1rem; text-decoration: none; color: var(--text-muted); font-weight: 500;">GraphQL (Port 8085)</a>
                <a href="#" style="padding: 0.75rem 1rem; text-decoration: none; color: var(--text-muted); font-weight: 500;">Webhooks</a>
            </div>
            
            <div style="background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 2rem;">
                <h3 style="margin-bottom: 1.5rem; border-bottom: 1px solid var(--border); padding-bottom: 1rem;">Active Credentials</h3>
                <div style="display: flex; justify-content: space-between; align-items: center; padding: 1rem; border: 1px solid var(--border); border-radius: 6px; background: var(--bg);">
                    <div>
                        <div style="font-weight: 600; margin-bottom: 0.25rem;">Production API Key</div>
                        <div style="font-family: monospace; color: var(--text-muted);">pk_live_**********************</div>
                    </div>
                    <span style="background: #ecfdf5; color: #059669; padding: 0.25rem 0.75rem; border-radius: 99px; font-size: 0.8rem; font-weight: 600;">Active</span>
                </div>
            </div>
        </div>
    </div>
    """
    return render_template_string(BASE_TEMPLATE, title="Developer", active_nav="developer", page_content=content, page_style="")

@app.route('/support')
def support():
    content = """
    <div class="container" style="max-width: 800px;">
        <h1 style="margin-bottom: 0.5rem;">Support Center</h1>
        <p style="margin-bottom: 3rem;">Create a ticket or check the status of existing requests.</p>
        
        <div style="background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 2.5rem;">
            <h3 style="margin-bottom: 1.5rem;">Create New Ticket</h3>
            <form style="display: flex; flex-direction: column; gap: 1.25rem;">
                <div>
                    <label style="display: block; margin-bottom: 0.5rem; font-weight: 500; font-size: 0.9rem;">Subject</label>
                    <input type="text" placeholder="Brief description of the issue" style="width: 100%; padding: 0.75rem; border: 1px solid var(--border); border-radius: 6px; font-family: inherit;">
                </div>
                <div>
                    <label style="display: block; margin-bottom: 0.5rem; font-weight: 500; font-size: 0.9rem;">Category</label>
                    <select style="width: 100%; padding: 0.75rem; border: 1px solid var(--border); border-radius: 6px; font-family: inherit; background: white;">
                        <option>Billing & Subscriptions</option>
                        <option>Technical Support</option>
                        <option>Account Management</option>
                        <option>Security</option>
                    </select>
                </div>
                <div>
                    <label style="display: block; margin-bottom: 0.5rem; font-weight: 500; font-size: 0.9rem;">Message</label>
                    <textarea rows="5" placeholder="Detailed explanation..." style="width: 100%; padding: 0.75rem; border: 1px solid var(--border); border-radius: 6px; font-family: inherit;"></textarea>
                </div>
                <div>
                    <label style="display: block; margin-bottom: 0.5rem; font-weight: 500; font-size: 0.9rem;">Attachments</label>
                    <input type="file" style="width: 100%; padding: 0.5rem; border: 1px dashed var(--border); border-radius: 6px; background: var(--bg);">
                </div>
                <button type="button" class="btn" style="align-self: flex-start; margin-top: 1rem;">Submit Ticket</button>
            </form>
        </div>
    </div>
    """
    return render_template_string(BASE_TEMPLATE, title="Support", active_nav="support", page_content=content, page_style="")

@app.route('/health')
def health():
    return "OK", 200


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
    app.run(host='0.0.0.0', port=80)




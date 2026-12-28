from flask import Flask, render_template_string, request, send_from_directory, abort, redirect
import hashlib
import hashlib as _hp_hashlib
import hmac as _hp_hmac
import json
import os
import os as _hp_os
import random
import secrets as _hp_secrets
import time as _hp_time

app = Flask(__name__)

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
ASSET_VERSION = "20261228c"
CANONICAL_ORIGIN = os.environ.get("CANONICAL_ORIGIN", "https://hpvuln.in").rstrip("/")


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


def _service_urls(host_ip: str) -> dict[str, str]:
    return {
        "shop_url": os.environ.get("SHOP_URL", "").strip().rstrip("/") or f"http://{host_ip}:8081",
        "bank_url": os.environ.get("BANK_URL", "").strip().rstrip("/") or f"http://{host_ip}:8082",
        "portal_url": os.environ.get("PORTAL_URL", "").strip().rstrip("/") or f"http://{host_ip}:8083",
        "api_url": os.environ.get("API_URL", "").strip().rstrip("/") or f"http://{host_ip}:8084",
        "graph_url": os.environ.get("GRAPH_URL", "").strip().rstrip("/") or f"http://{host_ip}:8085",
        "mobile_url": os.environ.get("MOBILE_API_URL", "").strip().rstrip("/") or f"http://{host_ip}:8086",
        "infra_url": os.environ.get("INFRA_URL", "").strip().rstrip("/") or f"http://{host_ip}:8087",
        "cloud_url": os.environ.get("CLOUD_URL", "").strip().rstrip("/") or f"http://{host_ip}:8088",
        "dir_url": os.environ.get("DIRECTORY_URL", "").strip().rstrip("/") or f"http://{host_ip}:8089",
        "cluster_url": os.environ.get("CLUSTER_URL", "").strip().rstrip("/") or f"http://{host_ip}:8090",
    }


def build_json_ld(page_title, page_desc, canonical_url, page_path="/"):
    graph = [
        {
            "@type": "Organization",
            "@id": f"{CANONICAL_ORIGIN}/#organization",
            "name": "HPVuln Technologies",
            "url": f"{CANONICAL_ORIGIN}/",
            "email": "support@hpvuln.in",
        },
        {
            "@type": "WebSite",
            "@id": f"{CANONICAL_ORIGIN}/#website",
            "url": f"{CANONICAL_ORIGIN}/",
            "name": "HPVuln",
            "description": "Unified enterprise platform for digital commerce, banking, team workspaces, developer APIs, and cloud infrastructure.",
            "publisher": {"@id": f"{CANONICAL_ORIGIN}/#organization"},
            "inLanguage": "en-IN",
        },
        {
            "@type": "WebPage",
            "@id": f"{canonical_url}#webpage",
            "url": canonical_url,
            "name": page_title,
            "description": page_desc,
            "isPartOf": {"@id": f"{CANONICAL_ORIGIN}/#website"},
            "inLanguage": "en-IN",
        },
    ]
    if page_path != "/":
        label = page_path.strip("/").replace("-", " ").title()
        graph.append(
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{CANONICAL_ORIGIN}/"},
                    {"@type": "ListItem", "position": 2, "name": label, "item": canonical_url},
                ],
            }
        )
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, separators=(",", ":"))


BASE_TEMPLATE = """<!DOCTYPE html>
<html lang="en" data-hp-site="vuln">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>{{ meta_title }}</title>
  <meta name="description" content="{{ meta_desc }}" />
  <meta name="keywords" content="HPVuln, Enterprise Cloud, Digital Commerce, Digital Banking, Team Workspace, REST API, GraphQL, Cloud Infrastructure" />
  <meta name="author" content="HPVuln Technologies" />
  <meta name="robots" content="{{ robots_meta }}" />
  <meta name="theme-color" content="#030406" />
  <meta name="color-scheme" content="dark" />
  <meta name="format-detection" content="telephone=no" />
  <meta name="application-name" content="HPVuln" />
  <link rel="canonical" href="{{ canonical_url }}" />
  <link rel="alternate" hreflang="en-in" href="{{ canonical_url }}" />
  <link rel="alternate" hreflang="x-default" href="{{ canonical_url }}" />

  <!-- Icons & Web Manifest -->
  <link rel="icon" href="/favicon.ico" sizes="any" />
  <link rel="icon" type="image/webp" href="/static/logo_new.webp?v={{ asset_v }}" />
  <link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />
  <link rel="manifest" href="/manifest.webmanifest" />

  <!-- Open Graph / Twitter -->
  <meta property="og:site_name" content="HPVuln" />
  <meta property="og:locale" content="en_IN" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{{ meta_title }}" />
  <meta property="og:description" content="{{ meta_desc }}" />
  <meta property="og:url" content="{{ canonical_url }}" />
  <meta property="og:image" content="{{ og_image_url }}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="HPVuln — Unified Commerce, Banking, Workspace and Cloud Platform" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{{ meta_title }}" />
  <meta name="twitter:description" content="{{ meta_desc }}" />
  <meta name="twitter:image" content="{{ og_image_url }}" />
  <meta name="twitter:image:alt" content="HPVuln — Unified Commerce, Banking, Workspace and Cloud Platform" />

  <!-- Typography -->
  <link rel="dns-prefetch" href="https://fonts.googleapis.com" />
  <link rel="dns-prefetch" href="https://fonts.gstatic.com" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="preload" href="/static/logo_new.webp?v={{ asset_v }}" as="image" type="image/webp" />
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet" />

  <!-- Structural stylesheet FIRST, unified theme LAST -->
  <link rel="stylesheet" href="/static/hpvuln-base.css?v={{ asset_v }}" />
  <link rel="stylesheet" href="/static/hp-theme.css?v={{ asset_v }}" />

  {% if json_ld %}
  <script type="application/ld+json">{{ json_ld | safe }}</script>
  {% endif %}
  {{ page_style | safe }}
</head>
<body>
  <nav class="navbar" id="navbar" aria-label="Primary Navigation">
    <div class="nav-inner container">
      <a href="/" class="logo" aria-label="HPVuln Home">
        <div class="logo-img-wrap">
          <picture>
            <source srcset="/static/logo_new.webp?v={{ asset_v }}" type="image/webp" />
            <img src="/static/logo_new.png?v={{ asset_v }}" alt="HPVuln" class="logo-img" width="32" height="32" decoding="async" fetchpriority="high" />
          </picture>
        </div>
        <span class="logo-text">HP<span class="accent">Vuln</span></span>
      </a>

      <ul class="nav-links" id="navLinks">
        <li><a href="/" class="{{ 'active' if active_nav == 'home' else '' }}">Home</a></li>
        <li><a href="/#platforms" class="{{ 'active' if active_nav == 'platforms' else '' }}">Platform</a></li>
        <li><a href="/services" class="{{ 'active' if active_nav == 'services' else '' }}">Pricing</a></li>
        <li><a href="{{ shop_url }}" class="{{ 'active' if active_nav == 'shop' else '' }}">Store</a></li>
        <li><a href="/developer" class="{{ 'active' if active_nav == 'developer' else '' }}">Developers</a></li>
        <li><a href="/support" class="{{ 'active' if active_nav == 'support' else '' }}">Support</a></li>
      </ul>

      <a href="{{ shop_url }}" class="btn btn-primary nav-cta">Open Store</a>

      <button type="button" class="hamburger" id="hamburger" aria-label="Toggle menu" aria-expanded="false" aria-controls="navLinks">
        <span></span><span></span><span></span>
      </button>
    </div>
  </nav>

  <main id="main-content">
    {{ page_content | safe }}
  </main>

  <footer class="footer">
    <div class="container">
      <div class="footer-grid">
        <div class="footer-brand">
          <a href="/" class="logo" aria-label="HPVuln Home">
            <div class="logo-img-wrap">
              <picture>
                <source srcset="/static/logo_new.webp?v={{ asset_v }}" type="image/webp" />
                <img src="/static/logo_new.png?v={{ asset_v }}" alt="HPVuln" class="logo-img" width="30" height="30" decoding="async" />
              </picture>
            </div>
            <span class="logo-text">HP<span class="accent">Vuln</span></span>
          </a>
          <p>A unified enterprise technology platform combining commerce, digital banking, team workspaces, developer APIs, and globally scalable cloud infrastructure.</p>
        </div>

        <div class="footer-col">
          <h4>Products</h4>
          <ul>
            <li><a href="{{ shop_url }}">Hardware Store</a></li>
            <li><a href="{{ bank_url }}">Digital Banking</a></li>
            <li><a href="{{ portal_url }}">Enterprise Workspace</a></li>
            <li><a href="{{ api_url }}">REST API Gateway</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <h4>Platform</h4>
          <ul>
            <li><a href="/">Overview</a></li>
            <li><a href="/services">Plans &amp; Pricing</a></li>
            <li><a href="/developer">Developer Docs</a></li>
            <li><a href="/support">Support Center</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <h4>Developers</h4>
          <ul>
            <li><a href="{{ api_url }}">REST Endpoints</a></li>
            <li><a href="{{ graph_url }}">GraphQL Gateway</a></li>
            <li><a href="{{ mobile_url }}">Mobile SDK API</a></li>
            <li><a href="/sitemap.xml">Sitemap</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <h4>Company</h4>
          <ul>
            <li><a href="/services">Enterprise Sales</a></li>
            <li><a href="/support">Help Center</a></li>
            <li><a href="/robots.txt">robots.txt</a></li>
            <li><a href="mailto:support@hpvuln.in">support@hpvuln.in</a></li>
          </ul>
        </div>
      </div>

      <div class="footer-bottom">
        <span class="mono">&copy; 2026 HPVuln Technologies. All rights reserved.</span>
        <span class="mono">
          <a href="/services">Pricing</a>
          &middot;
          <a href="/developer">Developers</a>
          &middot;
          <a href="/support">Support</a>
        </span>
      </div>
    </div>
  </footer>

  <script src="/static/portal.js?v={{ asset_v }}" defer></script>
  <script src="/static/luxury-fx.js?v={{ asset_v }}" defer></script>
</body>
</html>
"""


def render_portal_page(
    *,
    meta_title,
    meta_desc,
    page_path,
    active_nav,
    page_content,
    page_style="",
    robots_meta="index,follow,max-image-preview:large,max-snippet:-1",
    status_code=200,
    include_schema=True,
):
    host_ip = request.host.split(":")[0]
    urls = _service_urls(host_ip)
    canonical_url = f"{CANONICAL_ORIGIN}{page_path}"
    json_ld = build_json_ld(meta_title, meta_desc, canonical_url, page_path) if include_schema else ""
    html = render_template_string(
        BASE_TEMPLATE,
        meta_title=meta_title,
        meta_desc=meta_desc,
        robots_meta=robots_meta,
        canonical_url=canonical_url,
        og_image_url=f"{CANONICAL_ORIGIN}/og-image.png",
        asset_v=ASSET_VERSION,
        json_ld=json_ld,
        host_ip=host_ip,
        active_nav=active_nav,
        page_content=page_content,
        page_style=page_style,
        **urls,
    )
    return html, status_code


# ── Static Root SEO & Icon Endpoints ─────────────────────────────────────────
@app.route('/robots.txt')
def robots_txt():
    return send_from_directory(STATIC_DIR, 'robots.txt', mimetype='text/plain')


@app.route('/sitemap.xml')
def sitemap_xml():
    return send_from_directory(STATIC_DIR, 'sitemap.xml', mimetype='application/xml')


@app.route('/manifest.webmanifest')
def manifest_webmanifest():
    return send_from_directory(STATIC_DIR, 'manifest.webmanifest', mimetype='application/manifest+json')


@app.route('/favicon.ico')
def favicon_ico():
    return send_from_directory(STATIC_DIR, 'favicon.ico', mimetype='image/x-icon')


@app.route('/apple-touch-icon.png')
def apple_touch_icon():
    return send_from_directory(STATIC_DIR, 'apple-touch-icon.png', mimetype='image/png')


@app.route('/icon-192.png')
def icon_192():
    return send_from_directory(STATIC_DIR, 'icon-192.png', mimetype='image/png')


@app.route('/icon-512.png')
def icon_512():
    return send_from_directory(STATIC_DIR, 'icon-512.png', mimetype='image/png')


@app.route('/og-image.png')
def og_image():
    return send_from_directory(STATIC_DIR, 'og-image.png', mimetype='image/png')


@app.before_request
def handle_subdomains():
    if request.path in (
        '/health', '/robots.txt', '/sitemap.xml', '/manifest.webmanifest',
        '/favicon.ico', '/apple-touch-icon.png', '/icon-192.png', '/icon-512.png', '/og-image.png',
    ) or request.path.startswith('/static/'):
        return

    host = request.headers.get('Host', '')
    host_only = host.split(':')[0].strip().lower()

    if (
        not host_only
        or host_only.startswith('localhost')
        or host_only.startswith('127.0.0.1')
        or host_only.startswith('core')
        or host_only.count('.') == 0
        or host_only[0].isdigit()
        or host_only.endswith('.onrender.com')
        or host_only in ('hpvuln.in', 'www.hpvuln.in')
    ):
        return

    parts = host_only.split('.')
    if len(parts) > 1:
        subdomain = parts[0].lower()

        if subdomain == 'www':
            return

        h = int(hashlib.md5(subdomain.encode()).hexdigest(), 16)
        categories = ['vpn', 'dev', 'staging', 'admin', 'git', 'metrics', 'mail', 'sso', 'docs', 'legacy']
        cat = categories[h % len(categories)]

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


@app.route('/')
def home():
    host_ip = request.host.split(":")[0]
    urls = _service_urls(host_ip)
    content = render_template_string(
        """
    <section class="vuln-hero" id="home">
      <div class="hero-cmd-grid" aria-hidden="true"></div>
      <div class="container hero-cmd-inner">
        <div class="hero-cmd-head">
          <div class="dual-pill reveal">
            <span class="dual-pill-item vuln-pill-crimson"><span class="dot-red"></span>Enterprise Cloud</span>
            <span class="dual-pill-sep">&times;</span>
            <span class="dual-pill-item vuln-pill-purple"><span class="dot-purple"></span>Unified Platform</span>
          </div>

          <h1 class="hero-cmd-title reveal">
            <span class="break-line hp-grad-red">One Platform.</span><br />
            <span class="break-line hp-grad-purple">Built for Modern Teams.</span>
          </h1>

          <p class="hero-cmd-sub reveal">
            <strong>HPVuln</strong> unifies enterprise-grade <strong>commerce</strong>, <strong>digital banking</strong>,
            <strong>team workspaces</strong>, and scalable <strong>cloud APIs</strong> into a single connected platform
            engineered for speed and reliability.
          </p>

          <div class="hero-pillars reveal" aria-label="Platform capabilities">
            <div class="hero-pillar hero-pillar-red">
              <strong>Unified Commerce</strong>
              <span>Modern storefront, inventory, orders, and subscription billing</span>
            </div>
            <div class="hero-pillar hero-pillar-purple">
              <strong>Connected APIs</strong>
              <span>REST, GraphQL, and mobile backend services ready to scale</span>
            </div>
            <div class="hero-pillar hero-pillar-blue">
              <strong>Cloud Workspace</strong>
              <span>Team dashboards, billing management, and document workflows</span>
            </div>
          </div>

          <div class="hero-cmd-ctas reveal">
            <a href="#platforms" class="btn btn-red btn-lg">
              Explore Platform
              <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </a>
            <a href="/developer" class="btn btn-ghost btn-lg">Developer Portal</a>
            <a href="{{ shop_url }}" class="btn btn-primary btn-lg">Visit Store</a>
          </div>
        </div>

        <!-- Platform Overview Deck -->
        <div class="cmd-deck reveal" id="platform-deck">
          <div class="cmd-topbar">
            <div class="cmd-top-left">
              <div class="cmd-dots" aria-hidden="true"><span></span><span></span><span></span></div>
              <span class="cmd-title">hpvuln.in &mdash; Unified Service Hub</span>
            </div>
            <div class="cmd-top-right">
              <span class="cmd-status">All Modules Online</span>
              <span class="cmd-meta">Global Cloud Stack</span>
            </div>
          </div>

          <div class="cmd-body">
            <aside class="cmd-pane cmd-pane-red" aria-label="Core business applications">
              <div class="cmd-pane-head">
                <span class="cmd-pane-label">
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
                  Business Apps
                </span>
                <span class="cmd-tag cmd-tag-red">Live</span>
              </div>
              <div class="cmd-list">
                <a class="cmd-row" href="{{ shop_url }}"><span>Hardware Store</span><span>Open</span></a>
                <a class="cmd-row" href="{{ bank_url }}"><span>Digital Banking</span><span>Open</span></a>
                <a class="cmd-row" href="{{ portal_url }}"><span>Workspace Portal</span><span>Open</span></a>
                <a class="cmd-row" href="{{ api_url }}"><span>REST API Gateway</span><span>v1</span></a>
                <a class="cmd-row" href="{{ graph_url }}"><span>GraphQL Service</span><span>v1</span></a>
              </div>
              <div class="cmd-metric">
                <strong>12</strong>
                <span>Connected Modules</span>
              </div>
            </aside>

            <div class="cmd-matrix">
              <div class="cmd-matrix-head">
                <span class="mono" style="color:#F8FAFC;">01 &middot; Service Suite</span>
                <span class="mono" style="color:#B8C5D8;">Cloud Infrastructure</span>
              </div>
              <div class="cmd-matrix-grid">
                <a class="cmd-target-tile" href="{{ shop_url }}">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">HPStore Commerce</span>
                    <span class="cmd-target-port">Store</span>
                  </div>
                  <span class="cmd-target-desc">Hardware catalog, shopping cart, orders, and membership plans.</span>
                </a>
                <a class="cmd-target-tile" href="{{ bank_url }}">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">Digital Banking</span>
                    <span class="cmd-target-port">Finance</span>
                  </div>
                  <span class="cmd-target-desc">Account transfers, invoices, statements, and corporate controls.</span>
                </a>
                <a class="cmd-target-tile" href="{{ portal_url }}">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">Connect Workspace</span>
                    <span class="cmd-target-port">Teams</span>
                  </div>
                  <span class="cmd-target-desc">Employee dashboards, document sharing, and organization tools.</span>
                </a>
                <a class="cmd-target-tile" href="{{ api_url }}">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">REST &amp; GraphQL APIs</span>
                    <span class="cmd-target-port">API</span>
                  </div>
                  <span class="cmd-target-desc">Developer-first endpoints powering mobile and web integrations.</span>
                </a>
                <a class="cmd-target-tile" href="{{ mobile_url }}">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">Mobile Services</span>
                    <span class="cmd-target-port">Apps</span>
                  </div>
                  <span class="cmd-target-desc">Fast backend APIs for iOS, Android, and desktop clients.</span>
                </a>
                <a class="cmd-target-tile" href="{{ cloud_url }}">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">Cloud Infrastructure</span>
                    <span class="cmd-target-port">Cloud</span>
                  </div>
                  <span class="cmd-target-desc">Compute orchestration, directory integration, and deployment tools.</span>
                </a>
              </div>
              <div class="cmd-console-bar">
                <span><strong>HTTPS / REST / GraphQL</strong> &mdash; unified platform gateway</span>
                <span style="color:#FB7185;">hpvuln.in</span>
              </div>
            </div>

            <aside class="cmd-pane cmd-pane-purple" aria-label="Infrastructure services">
              <div class="cmd-pane-head">
                <span class="cmd-pane-label">
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="3" width="20" height="8" rx="2"/><rect x="2" y="13" width="20" height="8" rx="2"/><line x1="6" y1="7" x2="6.01" y2="7"/><line x1="6" y1="17" x2="6.01" y2="17"/></svg>
                  Cloud Stack
                </span>
                <span class="cmd-tag cmd-tag-purple">Active</span>
              </div>
              <div class="cmd-list">
                <a class="cmd-row" href="{{ mobile_url }}"><span>Mobile API</span><span>Live</span></a>
                <a class="cmd-row" href="{{ infra_url }}"><span>Core Infra</span><span>Live</span></a>
                <a class="cmd-row" href="{{ cloud_url }}"><span>Cloud Console</span><span>Live</span></a>
                <a class="cmd-row" href="{{ dir_url }}"><span>Team Directory</span><span>Live</span></a>
                <a class="cmd-row" href="{{ cluster_url }}"><span>Cluster Control</span><span>Live</span></a>
              </div>
              <div class="cmd-metric">
                <strong>24/7</strong>
                <span>Platform Availability</span>
              </div>
            </aside>
          </div>

          <div class="cmd-foot">
            <div class="cmd-sectors">
              <span>Digital Commerce</span>
              <span>Corporate Banking</span>
              <span>Team Workspaces</span>
              <span>Developer APIs</span>
              <span>Cloud Hosting</span>
            </div>
            <div class="cmd-eco-strip">
              <span>Platform:</span>
              <a href="/">hpvuln.in</a>
              <span aria-hidden="true">&middot;</span>
              <a href="{{ shop_url }}" class="eco-v">Store</a>
              <span aria-hidden="true">&middot;</span>
              <a href="/developer" class="eco-l">API Docs</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Platform Stats -->
    <section class="stats-bar" aria-label="Platform highlights">
      <div class="container vuln-stats-inner">
        <div class="stat-item reveal">
          <div class="stat-num">12</div>
          <p>Integrated Modules</p>
        </div>
        <div class="stat-item reveal">
          <div class="stat-num">REST</div>
          <p>&amp; GraphQL APIs</p>
        </div>
        <div class="stat-item reveal">
          <div class="stat-num">TLS</div>
          <p>Encrypted Transport</p>
        </div>
        <div class="stat-item reveal">
          <div class="stat-num">24<span class="stat-suf">/7</span></div>
          <p>Cloud Availability</p>
        </div>
      </div>
    </section>

    <!-- Core Platforms -->
    <section class="vuln-section vuln-section-dark" id="platforms">
      <div class="container">
        <div class="section-header reveal">
          <span class="section-tag mono">01 &middot; Connected Suite</span>
          <h2>One Unified <span class="gradient-text">Ecosystem</span></h2>
          <p>Purpose-built applications for commerce, finance, collaboration, and cloud engineering—ready to launch from a single hub.</p>
          <div class="section-underline"></div>
        </div>

        <div class="target-grid">
          <article class="target-card why-card reveal">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/></svg>
              </div>
              <span class="target-port-badge">Commerce</span>
            </div>
            <h3>Hardware Store</h3>
            <p>Modern e-commerce storefront featuring workstation hardware, storage, networking gear, order tracking, and flexible membership plans.</p>
            <div class="target-card-meta">
              <span>HPStore</span>
              <a class="target-card-link" href="{{ shop_url }}">Visit Store &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>
              </div>
              <span class="target-port-badge">Finance</span>
            </div>
            <h3>Digital Banking</h3>
            <p>Corporate wire transfers, account dashboards, invoice management, and streamlined treasury operations for growing organizations.</p>
            <div class="target-card-meta">
              <span>Banking</span>
              <a class="target-card-link" href="{{ bank_url }}">Access Banking &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal" data-tone="purple">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
              </div>
              <span class="target-port-badge">Workspace</span>
            </div>
            <h3>Enterprise Workspace</h3>
            <p>Unified team dashboards, organization management, single sign-on, and streamlined document collaboration across departments.</p>
            <div class="target-card-meta">
              <span>Connect</span>
              <a class="target-card-link" href="{{ portal_url }}">Open Workspace &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
              </div>
              <span class="target-port-badge">API</span>
            </div>
            <h3>REST API Gateway</h3>
            <p>Low-latency microservice endpoints built for automated provisioning, catalog synchronization, and custom enterprise integrations.</p>
            <div class="target-card-meta">
              <span>REST v1</span>
              <a class="target-card-link" href="{{ api_url }}">Open REST API &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal" data-tone="purple">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>
              </div>
              <span class="target-port-badge">GraphQL</span>
            </div>
            <h3>GraphQL Service</h3>
            <p>Flexible typed queries and mutations that let frontend and mobile teams fetch exactly the data their applications need.</p>
            <div class="target-card-meta">
              <span>GraphQL</span>
              <a class="target-card-link" href="{{ graph_url }}">Open GraphQL &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal" data-tone="purple">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>
              </div>
              <span class="target-port-badge">Mobile</span>
            </div>
            <h3>Mobile Backend API</h3>
            <p>Scalable mobile backend powering push workflows, account sync, and fast responsive experiences across iOS and Android apps.</p>
            <div class="target-card-meta">
              <span>Mobile API</span>
              <a class="target-card-link" href="{{ mobile_url }}">Open Mobile API &rarr;</a>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- CTA Banner -->
    <section class="cta-banner">
      <div class="container cta-inner">
        <div class="cta-copy reveal">
          <h2>Ready to build with HPVuln?</h2>
          <p>Compare cloud plans, browse hardware inside HPStore, or connect your team to our developer APIs today.</p>
        </div>
        <div class="cta-actions reveal">
          <a href="/services" class="btn btn-primary btn-lg">View Plans</a>
          <a href="/support" class="btn btn-ghost btn-lg">Contact Support</a>
        </div>
      </div>
    </section>
    """,
        **urls,
    )
    return render_portal_page(
        meta_title="HPVuln | Unified Commerce, Banking, Workspace & Cloud Platform",
        meta_desc="HPVuln unifies enterprise commerce, digital banking, team workspaces, developer APIs, and scalable cloud infrastructure in one modern platform.",
        page_path="/",
        active_nav="home",
        page_content=content,
    )


@app.route('/services')
def services():
    content = """
    <section class="vuln-page-hero">
      <div class="hero-cmd-grid" aria-hidden="true"></div>
      <div class="container vuln-page-hero-inner">
        <span class="section-tag mono">01 &middot; Infrastructure Plans</span>
        <h1>Plans &amp; <span class="gradient-text">Pricing</span></h1>
        <p>Flexible cloud infrastructure subscriptions built to scale cleanly with your business, team size, and API volume.</p>
      </div>
    </section>

    <section class="vuln-section vuln-section-alt">
      <div class="container">
        <div class="pricing-grid">
          <article class="pricing-card why-card reveal">
            <div class="pricing-card-head">
              <h3>Cloud Basic</h3>
            </div>
            <p class="pricing-sub">Entry-level workspace tier for solo operators and small teams.</p>
            <div class="pricing-amount">$49<span>/mo</span></div>
            <ul class="pricing-features">
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> 1TB Cloud Storage</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> 5 Team Members</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Standard Support</li>
            </ul>
            <button type="button" class="btn btn-ghost" disabled>Current Plan</button>
          </article>

          <article class="pricing-card featured why-card reveal">
            <div class="pricing-card-head">
              <h3>Cloud Pro</h3>
              <span class="pricing-badge">Recommended</span>
            </div>
            <p class="pricing-sub">Expanded API quotas, unlimited seats, and priority assistance.</p>
            <div class="pricing-amount">$199<span>/mo</span></div>
            <ul class="pricing-features">
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> 10TB Cloud Storage</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Unlimited Team Members</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Priority Support</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Full API Access</li>
            </ul>
            <button type="button" class="btn btn-red" onclick="openUpgradeModal('Cloud Pro', 199)">Upgrade to Pro</button>
          </article>

          <article class="pricing-card why-card reveal">
            <div class="pricing-card-head">
              <h3>Enterprise</h3>
            </div>
            <p class="pricing-sub">Custom dedicated deployments for large organizations.</p>
            <div class="pricing-amount">Custom</div>
            <ul class="pricing-features">
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Unlimited Storage</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Custom Integrations</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Dedicated Account Manager</li>
            </ul>
            <button type="button" class="btn btn-ghost" onclick="openUpgradeModal('Enterprise', 'Custom')">Contact Sales</button>
          </article>
        </div>
      </div>
    </section>

    <!-- Upgrade Modal -->
    <div id="upgradeModal" class="hp-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="modalTitle" onclick="if (event.target === this) closeModal();">
      <div class="hp-modal">
        <div class="hp-modal-head">
          <h3 id="modalTitle">Confirm Upgrade</h3>
          <button type="button" class="hp-modal-close" onclick="closeModal()" aria-label="Close modal">&times;</button>
        </div>
        <div class="hp-modal-body">
          <p style="margin-top:0; color:#D8E2F0;">Review your selected infrastructure plan before continuing.</p>

          <div class="hp-modal-summary">
            <div class="hp-modal-row">
              <span>Selected Plan</span>
              <strong id="planName">Cloud Pro</strong>
            </div>
            <div class="hp-modal-row">
              <span>Monthly Cost</span>
              <strong id="planPrice" class="price-accent">$199.00</strong>
            </div>
          </div>

          <div class="hp-modal-security">
            <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/></svg>
            Billing is handled through your HPVuln organization account.
          </div>

          <button type="button" id="confirmBtn" class="btn btn-red" style="width:100%;" onclick="processPayment()">Confirm Upgrade</button>
          <div id="loadingState" class="hp-modal-status loading">Processing request...</div>
          <div id="successState" class="hp-modal-status success">Upgrade request confirmed.</div>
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
          document.getElementById('confirmBtn').innerText = 'Confirm Upgrade';
        }
        document.getElementById('confirmBtn').style.display = 'inline-flex';
        document.getElementById('loadingState').style.display = 'none';
        document.getElementById('successState').style.display = 'none';
        document.getElementById('upgradeModal').classList.add('is-open');
      }

      function closeModal() {
        var modal = document.getElementById('upgradeModal');
        if (!modal) return;
        modal.classList.remove('is-open');
        document.getElementById('confirmBtn').style.display = 'inline-flex';
        document.getElementById('loadingState').style.display = 'none';
        document.getElementById('successState').style.display = 'none';
      }

      function processPayment() {
        document.getElementById('confirmBtn').style.display = 'none';
        document.getElementById('loadingState').style.display = 'block';
        setTimeout(function () {
          document.getElementById('loadingState').style.display = 'none';
          document.getElementById('successState').style.display = 'block';
          setTimeout(function () {
            closeModal();
          }, 1200);
        }, 1000);
      }
    </script>
    """
    return render_portal_page(
        meta_title="Plans & Pricing | HPVuln",
        meta_desc="Flexible cloud infrastructure subscriptions built for growing teams and enterprise organizations on HPVuln.",
        page_path="/services",
        active_nav="services",
        page_content=content,
    )


@app.route('/developer')
def developer():
    host_ip = request.host.split(":")[0]
    urls = _service_urls(host_ip)
    content = render_template_string(
        """
    <section class="vuln-page-hero">
      <div class="hero-cmd-grid" aria-hidden="true"></div>
      <div class="container vuln-page-hero-inner">
        <span class="section-tag mono">01 &middot; Developer Documentation</span>
        <h1>Developer <span class="gradient-text">Portal</span></h1>
        <p>Manage API keys, explore REST and GraphQL service endpoints, and integrate your applications with the HPVuln platform.</p>
      </div>
    </section>

    <section class="vuln-section vuln-section-alt">
      <div class="container">
        <div class="dev-layout">
          <aside class="dev-sidebar" aria-label="Developer navigation">
            <a href="/developer" class="dev-nav-link active">
              <span>Overview</span>
              <span class="dev-nav-port">Docs</span>
            </a>
            <a href="{{ api_url }}" class="dev-nav-link">
              <span>REST API Gateway</span>
              <span class="dev-nav-port">v1</span>
            </a>
            <a href="{{ graph_url }}" class="dev-nav-link">
              <span>GraphQL Service</span>
              <span class="dev-nav-port">v1</span>
            </a>
            <a href="{{ mobile_url }}" class="dev-nav-link">
              <span>Mobile SDK API</span>
              <span class="dev-nav-port">v1</span>
            </a>
            <a href="/support" class="dev-nav-link">
              <span>Developer Support</span>
              <span class="dev-nav-port">Help</span>
            </a>
          </aside>

          <div class="dev-panel" id="credentials">
            <div class="dev-panel-head">
              <div>
                <h2 style="font-size:1.45rem; color:#FFFFFF; margin-bottom:4px;">API Credentials</h2>
                <p style="font-size:0.88rem; margin:0;">Manage project keys and review core service endpoints for your workspace.</p>
              </div>
              <a href="/support" class="btn btn-red btn-sm">Request API Key</a>
            </div>

            <div class="cred-row">
              <div>
                <div style="font-weight:600; color:#FFFFFF;">Production API Key</div>
                <div class="cred-key">pk_live_**********************</div>
              </div>
              <span class="status-pill-active">Active</span>
            </div>

            <div>
              <h3 style="font-size:1.12rem; color:#FFFFFF; margin-bottom:12px;">Core Service Endpoints</h3>
              <div class="endpoint-table-wrap">
                <table class="endpoint-table">
                  <thead>
                    <tr>
                      <th>Method</th>
                      <th>Endpoint</th>
                      <th>Description</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td><span class="method-badge method-get">GET</span></td>
                      <td class="mono-code">/health</td>
                      <td>Platform health and service availability check</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-get">GET</span></td>
                      <td class="mono-code">/api/v1/products</td>
                      <td>Fetch catalog listings, pricing, and stock availability</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-get">GET</span></td>
                      <td class="mono-code">/api/v1/orders</td>
                      <td>Retrieve customer order status and invoice records</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-post">POST</span></td>
                      <td class="mono-code">/api/v1/webhooks</td>
                      <td>Subscribe external endpoints to order and billing events</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-post">POST</span></td>
                      <td class="mono-code">/api/v1/auth/token</td>
                      <td>Exchange workspace credentials for an API session token</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
    """,
        **urls,
    )
    return render_portal_page(
        meta_title="Developer Portal & API Docs | HPVuln",
        meta_desc="API documentation, credentials management, and developer guides for integrating with HPVuln cloud services.",
        page_path="/developer",
        active_nav="developer",
        page_content=content,
    )


@app.route('/support')
def support():
    host_ip = request.host.split(":")[0]
    urls = _service_urls(host_ip)
    content = render_template_string(
        """
    <section class="vuln-page-hero">
      <div class="hero-cmd-grid" aria-hidden="true"></div>
      <div class="container vuln-page-hero-inner">
        <span class="section-tag mono">01 &middot; Help Center</span>
        <h1>Support <span class="gradient-text">Center</span></h1>
        <p>Create a support request for billing, account setup, store orders, or API integration inquiries.</p>
      </div>
    </section>

    <section class="vuln-section vuln-section-alt">
      <div class="container">
        <div class="support-grid">
          <div class="form-card reveal">
            <h2 style="font-size:1.38rem; color:#FFFFFF; margin-bottom:20px;">Create New Ticket</h2>
            <form class="form-stack" id="supportForm" onsubmit="event.preventDefault(); document.getElementById('ticketStatus').style.display='block';">
              <div class="form-group">
                <label for="ticketSubject">Subject</label>
                <input id="ticketSubject" type="text" placeholder="Brief description of the issue" required />
              </div>

              <div class="form-group">
                <label for="ticketCategory">Category</label>
                <select id="ticketCategory">
                  <option value="billing">Billing &amp; Subscriptions</option>
                  <option value="technical">Technical Support</option>
                  <option value="account">Account Management</option>
                  <option value="orders">Store Orders &amp; Hardware</option>
                </select>
              </div>

              <div class="form-group">
                <label for="ticketMessage">Message</label>
                <textarea id="ticketMessage" rows="5" placeholder="Detailed explanation of your request..." required></textarea>
              </div>

              <div class="form-group">
                <label for="ticketFile">Attachments</label>
                <input id="ticketFile" type="file" />
              </div>

              <button type="submit" class="btn btn-red" style="align-self:flex-start;">Submit Ticket</button>
              <div id="ticketStatus" class="hp-modal-status success" role="status">
                Your support request has been received. Our team will respond via email.
              </div>
            </form>
          </div>

          <aside class="support-aside">
            <div class="info-panel reveal">
              <h3>Contact Channels</h3>
              <p>Reach our operations desk directly for urgent account or enterprise procurement inquiries.</p>
              <ul class="info-list">
                <li>
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>
                  <a href="mailto:support@hpvuln.in" class="prose-link">support@hpvuln.in</a>
                </li>
                <li>
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
                  <span>Monday &ndash; Saturday, 9:00 AM &ndash; 7:00 PM IST</span>
                </li>
              </ul>
            </div>

            <div class="info-panel reveal">
              <h3>Quick Links</h3>
              <p>Jump straight to hardware orders, billing plans, or API documentation.</p>
              <div style="display:flex; flex-direction:column; gap:10px; margin-top:16px;">
                <a href="{{ shop_url }}" class="btn btn-ghost btn-sm" style="width:100%;">Open HPStore &rarr;</a>
                <a href="/developer" class="btn btn-primary btn-sm" style="width:100%;">Developer Docs &rarr;</a>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </section>
    """,
        **urls,
    )
    return render_portal_page(
        meta_title="Support Center | HPVuln",
        meta_desc="Contact the HPVuln support team for billing, orders, account management, and developer API help.",
        page_path="/support",
        active_nav="support",
        page_content=content,
    )


@app.route('/health')
def health():
    return "OK", 200


@app.errorhandler(404)
def page_not_found(e):
    content = """
    <section class="error-stage">
      <div class="error-card">
        <span class="section-tag mono">HTTP Status</span>
        <div class="error-code gradient-text">404</div>
        <h1>Page Not Found</h1>
        <p>The page you requested could not be found. Return to the home page or browse our documentation.</p>
        <div style="display:flex; gap:12px; justify-content:center; flex-wrap:wrap;">
          <a href="/" class="btn btn-red">Return Home</a>
          <a href="/developer" class="btn btn-ghost">Developer Docs</a>
        </div>
      </div>
    </section>
    """
    return render_portal_page(
        meta_title="404 Not Found | HPVuln",
        meta_desc="The requested HPVuln page could not be found.",
        page_path="/404",
        active_nav="",
        page_content=content,
        robots_meta="noindex,follow",
        status_code=404,
        include_schema=False,
    )


@app.errorhandler(500)
def internal_server_error(e):
    content = """
    <section class="error-stage">
      <div class="error-card">
        <span class="section-tag mono">HTTP Status</span>
        <div class="error-code gradient-text">500</div>
        <h1>Internal Server Error</h1>
        <p>An unexpected error occurred while processing your request. Please try again or reach out to Support.</p>
        <div style="display:flex; gap:12px; justify-content:center; flex-wrap:wrap;">
          <a href="/" class="btn btn-red">Return Home</a>
          <a href="/support" class="btn btn-ghost">Support Center</a>
        </div>
      </div>
    </section>
    """
    return render_portal_page(
        meta_title="500 Internal Error | HPVuln",
        meta_desc="An internal error occurred on HPVuln.",
        page_path="/500",
        active_nav="",
        page_content=content,
        robots_meta="noindex,follow",
        status_code=500,
        include_schema=False,
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', '80')))

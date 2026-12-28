from flask import Flask, render_template_string, request, send_from_directory, abort, redirect
import hashlib
import hashlib as _hp_hashlib
import hmac as _hp_hmac
import json
import os
import random
import secrets as _hp_secrets
import time as _hp_time

app = Flask(__name__)

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
ASSET_VERSION = "20261228b"
CANONICAL_ORIGIN = "https://hpvuln.in"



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
# ── Shared JSON-LD Schema Builder ────────────────────────────────────────────
def build_json_ld(page_title, page_desc, canonical_url, page_path="/"):
    graph = [
        {
            "@type": "Organization",
            "@id": "https://www.hackerplus.in/#organization",
            "name": "HackerPlus",
            "url": "https://www.hackerplus.in/",
            "sameAs": [
                "https://www.hackerplus.in",
                "https://hplabs.in",
                "https://hpvuln.in",
            ],
        },
        {
            "@type": "WebSite",
            "@id": f"{CANONICAL_ORIGIN}/#website",
            "url": f"{CANONICAL_ORIGIN}/",
            "name": "HPVuln",
            "description": "Authorized, isolated simulated vulnerable target infrastructure by HackerPlus for offensive security testing and lab validation.",
            "publisher": {"@id": "https://www.hackerplus.in/#organization"},
            "inLanguage": "en-IN",
        },
        {
            "@type": "SoftwareApplication",
            "@id": f"{CANONICAL_ORIGIN}/#platform",
            "name": "HPVuln",
            "url": f"{CANONICAL_ORIGIN}/",
            "applicationCategory": "SecurityApplication",
            "operatingSystem": "Web, Docker",
            "description": "Isolated Docker-based vulnerable target environments across Web, API, Mobile, Network, Cloud, and Enterprise ecosystems for authorized testing only.",
            "provider": {"@id": "https://www.hackerplus.in/#organization"},
        },
        {
            "@type": "WebPage",
            "@id": f"{canonical_url}#webpage",
            "url": canonical_url,
            "name": page_title,
            "description": page_desc,
            "isPartOf": {"@id": f"{CANONICAL_ORIGIN}/#website"},
            "about": {"@id": f"{CANONICAL_ORIGIN}/#platform"},
            "inLanguage": "en-IN",
        },
    ]
    if page_path != "/":
        label = page_path.strip("/").replace("-", " ").title()
        graph.append(
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Home",
                        "item": f"{CANONICAL_ORIGIN}/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": label,
                        "item": canonical_url,
                    },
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
  <meta name="keywords" content="HPVuln, HackerPlus, Vulnerable Targets, Cyber Range, Authorized Security Testing, Web Pentesting, API Security Labs, Mobile Security Labs, Network Pentesting, Simulated Targets" />
  <meta name="author" content="HackerPlus" />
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
  <meta property="og:site_name" content="HPVuln — HackerPlus" />
  <meta property="og:locale" content="en_IN" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{{ meta_title }}" />
  <meta property="og:description" content="{{ meta_desc }}" />
  <meta property="og:url" content="{{ canonical_url }}" />
  <meta property="og:image" content="{{ og_image_url }}" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="HPVuln — Authorized Simulated Vulnerable Target Platform by HackerPlus" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{{ meta_title }}" />
  <meta name="twitter:description" content="{{ meta_desc }}" />
  <meta name="twitter:image" content="{{ og_image_url }}" />
  <meta name="twitter:image:alt" content="HPVuln — Authorized Simulated Vulnerable Target Platform by HackerPlus" />

  <!-- Typography -->
  <link rel="dns-prefetch" href="https://fonts.googleapis.com" />
  <link rel="dns-prefetch" href="https://fonts.gstatic.com" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link rel="preload" href="/static/logo_new.webp?v={{ asset_v }}" as="image" type="image/webp" />
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet" />

  <!-- Legacy structural CSS FIRST, shared HackerPlus Dual-Spectrum theme LAST -->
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
            <img src="/static/logo_new.png?v={{ asset_v }}" alt="HackerPlus HPVuln" class="logo-img" width="32" height="32" decoding="async" fetchpriority="high" />
          </picture>
        </div>
        <span class="logo-text">HP<span class="accent">Vuln</span></span>
      </a>

      <ul class="nav-links" id="navLinks">
        <li><a href="/" class="{{ 'active' if active_nav == 'home' else '' }}">Home</a></li>
        <li><a href="/#targets" class="{{ 'active' if active_nav == 'targets' else '' }}">Targets</a></li>
        <li><a href="/services" class="{{ 'active' if active_nav == 'services' else '' }}">Services</a></li>
        <li><a href="http://{{ host_ip }}:8083" class="{{ 'active' if active_nav == 'business' else '' }}">Workspace</a></li>
        <li><a href="/developer" class="{{ 'active' if active_nav == 'developer' else '' }}">Developer</a></li>
        <li><a href="/support" class="{{ 'active' if active_nav == 'support' else '' }}">Support</a></li>
      </ul>

      <a href="/#targets" class="btn btn-primary nav-cta">Explore Targets</a>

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
                <img src="/static/logo_new.png?v={{ asset_v }}" alt="HackerPlus HPVuln" class="logo-img" width="30" height="30" decoding="async" />
              </picture>
            </div>
            <span class="logo-text">HP<span class="accent">Vuln</span></span>
          </a>
          <p>Isolated, Docker-based simulated vulnerable target infrastructure built by HackerPlus for authorized offensive security validation and hands-on lab research.</p>
          <span class="footer-eco-note">
            <svg class="hp-svg hp-svg-xs" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            Authorized Testing &amp; Simulated Targets Only
          </span>
        </div>

        <div class="footer-col">
          <h4>Targets</h4>
          <ul>
            <li><a href="http://{{ host_ip }}:8081">Commerce (8081)</a></li>
            <li><a href="http://{{ host_ip }}:8082">Digital Banking (8082)</a></li>
            <li><a href="http://{{ host_ip }}:8083">Workspace Portal (8083)</a></li>
            <li><a href="http://{{ host_ip }}:8084">REST API Gateway (8084)</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <h4>Portal</h4>
          <ul>
            <li><a href="/">Overview</a></li>
            <li><a href="/services">Services &amp; Plans</a></li>
            <li><a href="/developer">Developer Docs</a></li>
            <li><a href="/support">Support Center</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <h4>Ecosystem</h4>
          <ul>
            <li><a href="https://www.hackerplus.in" target="_blank" rel="noopener">HackerPlus Main</a></li>
            <li><a href="https://hplabs.in" target="_blank" rel="noopener">HP Labs Range</a></li>
            <li><a href="https://hpvuln.in">HPVuln Targets</a></li>
            <li><a href="/sitemap.xml">Sitemap</a></li>
          </ul>
        </div>

        <div class="footer-col">
          <h4>Safety &amp; Ops</h4>
          <ul>
            <li><a href="/#authorization">Rules of Use</a></li>
            <li><a href="/developer#credentials">API Credentials</a></li>
            <li><a href="/robots.txt">robots.txt</a></li>
            <li><a href="mailto:security@hackerplus.in">security@hackerplus.in</a></li>
          </ul>
        </div>
      </div>

      <div class="footer-bottom">
        <span class="mono">&copy; 2026 HackerPlus &middot; HPVuln.in &mdash; Authorized Testing &amp; Simulated Targets Only.</span>
        <span class="mono">
          <a href="https://www.hackerplus.in" target="_blank" rel="noopener">hackerplus.in</a>
          &middot;
          <a href="https://hplabs.in" target="_blank" rel="noopener">hplabs.in</a>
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

    # Allow localhost, 127.0.0.1, core, bare/IP hosts, Render service hosts, and main hpvuln.in portal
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

    # If the request comes with a subdomain (e.g., dev.localhost, staging.hpvuln.local)
    parts = host_only.split('.')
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


@app.route('/')
def home():
    host_ip = request.host.split(":")[0]
    content = render_template_string(
        """
    <section class="vuln-hero" id="home">
      <div class="hero-cmd-grid" aria-hidden="true"></div>
      <div class="container hero-cmd-inner">
        <div class="hero-cmd-head">
          <div class="dual-pill reveal">
            <span class="dual-pill-item vuln-pill-crimson"><span class="dot-red"></span>Surgical Crimson</span>
            <span class="dual-pill-sep">&times;</span>
            <span class="dual-pill-item vuln-pill-purple"><span class="dot-purple"></span>Isolated Range</span>
          </div>

          <h1 class="hero-cmd-title reveal">
            <span class="break-line hp-grad-red">Simulated Targets.</span><br />
            <span class="break-line hp-grad-purple">Real-World Validation.</span>
          </h1>

          <p class="hero-cmd-sub reveal">
            <strong>HPVuln</strong> is HackerPlus&rsquo;s isolated Docker-based vulnerable target infrastructure powering
            <strong>Web</strong>, <strong>API</strong>, <strong>Mobile</strong>, and <strong>Network</strong> security exercises
            for <strong>HP Labs (hplabs.in)</strong> and authorized red-team validation workflows.
          </p>

          <div class="hero-pillars reveal" aria-label="Platform capabilities">
            <div class="hero-pillar hero-pillar-red">
              <strong>Isolated Containers</strong>
              <span>Private Docker bridge networks with no cross-lab leakage</span>
            </div>
            <div class="hero-pillar hero-pillar-purple">
              <strong>HMAC-SHA256 Flags</strong>
              <span>Server-side cryptographic validation with zero hardcoded flags</span>
            </div>
            <div class="hero-pillar hero-pillar-blue">
              <strong>Unified Ecosystem</strong>
              <span>Seamless corporate apps spanning ports 8081&ndash;8092</span>
            </div>
          </div>

          <div class="hero-cmd-ctas reveal">
            <a href="#targets" class="btn btn-red btn-lg">
              Explore Targets
              <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><line x1="5" y1="12" x2="19" y2="12"/><polyline points="12 5 19 12 12 19"/></svg>
            </a>
            <a href="/developer" class="btn btn-ghost btn-lg">Developer Portal</a>
            <a href="https://hplabs.in" target="_blank" rel="noopener" class="btn btn-primary btn-lg">Open HP Labs</a>
          </div>

          <div class="auth-notice reveal" role="note">
            <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>
            Authorized Testing &amp; Simulated Targets Only &mdash; Use Exclusively Inside Approved Lab Sessions
          </div>
        </div>

        <!-- Flagship Command Deck -->
        <div class="cmd-deck reveal" id="range-deck">
          <div class="cmd-topbar">
            <div class="cmd-top-left">
              <div class="cmd-dots" aria-hidden="true"><span></span><span></span><span></span></div>
              <span class="cmd-title">hpvuln.in &mdash; Isolated Target Topology</span>
            </div>
            <div class="cmd-top-right">
              <span class="cmd-status">Simulated Environment</span>
              <span class="cmd-meta">HMAC Proof Enabled</span>
            </div>
          </div>

          <div class="cmd-body">
            <aside class="cmd-pane cmd-pane-red" aria-label="Primary web and API targets">
              <div class="cmd-pane-head">
                <span class="cmd-pane-label">
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg>
                  Core Targets
                </span>
                <span class="cmd-tag cmd-tag-red">Active</span>
              </div>
              <div class="cmd-list">
                <a class="cmd-row" href="http://{{ host_ip }}:8081"><span>Shop (E-Commerce)</span><span>:8081</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8082"><span>Bank (Finance)</span><span>:8082</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8083"><span>Connect (Workspace)</span><span>:8083</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8084"><span>API Gateway (REST)</span><span>:8084</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8085"><span>Graph (GraphQL)</span><span>:8085</span></a>
              </div>
              <div class="cmd-metric">
                <strong>12</strong>
                <span>Corporate Target Services</span>
              </div>
            </aside>

            <div class="cmd-matrix">
              <div class="cmd-matrix-head">
                <span class="mono" style="color:#F8FAFC;">01 &middot; Ecosystem Routing Matrix</span>
                <span class="mono" style="color:#B8C5D8;">Docker Bridge Isolation</span>
              </div>
              <div class="cmd-matrix-grid">
                <a class="cmd-target-tile" href="http://{{ host_ip }}:8081">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">HackerPlus Shop</span>
                    <span class="cmd-target-port">:8081</span>
                  </div>
                  <span class="cmd-target-desc">Simulated retail checkout, inventory, carts, and order APIs.</span>
                </a>
                <a class="cmd-target-tile" href="http://{{ host_ip }}:8082">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">HackerPlus Bank</span>
                    <span class="cmd-target-port">:8082</span>
                  </div>
                  <span class="cmd-target-desc">Digital transfers, invoices, statements, and session logic.</span>
                </a>
                <a class="cmd-target-tile" href="http://{{ host_ip }}:8083">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">Connect Workspace</span>
                    <span class="cmd-target-port">:8083</span>
                  </div>
                  <span class="cmd-target-desc">Enterprise portal simulating internal apps, SSO, and docs.</span>
                </a>
                <a class="cmd-target-tile" href="http://{{ host_ip }}:8084">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">REST &amp; GraphQL APIs</span>
                    <span class="cmd-target-port">:8084</span>
                  </div>
                  <span class="cmd-target-desc">Microservice endpoints built for BOLA, BFLA, and auth testing.</span>
                </a>
                <a class="cmd-target-tile" href="http://{{ host_ip }}:8086">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">Mobile Backend</span>
                    <span class="cmd-target-port">:8086</span>
                  </div>
                  <span class="cmd-target-desc">Simulated mobile client APIs, token flows, and storage logic.</span>
                </a>
                <a class="cmd-target-tile" href="http://{{ host_ip }}:8088">
                  <div class="cmd-target-top">
                    <span class="cmd-target-name">Cloud &amp; Infra</span>
                    <span class="cmd-target-port">:8088</span>
                  </div>
                  <span class="cmd-target-desc">Metadata simulation, IAM policies, AD, K8s, and CI/CD targets.</span>
                </a>
              </div>
              <div class="cmd-console-bar">
                <span><strong>POST /api/labs/start</strong> &rarr; isolated container + per-session flag</span>
                <span style="color:#FB7185;">Registry :3100</span>
              </div>
            </div>

            <aside class="cmd-pane cmd-pane-purple" aria-label="Extended infrastructure targets">
              <div class="cmd-pane-head">
                <span class="cmd-pane-label">
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="3" width="20" height="8" rx="2"/><rect x="2" y="13" width="20" height="8" rx="2"/><line x1="6" y1="7" x2="6.01" y2="7"/><line x1="6" y1="17" x2="6.01" y2="17"/></svg>
                  Infra Stack
                </span>
                <span class="cmd-tag cmd-tag-purple">Simulated</span>
              </div>
              <div class="cmd-list">
                <a class="cmd-row" href="http://{{ host_ip }}:8086"><span>Mobile API</span><span>:8086</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8087"><span>Infrastructure</span><span>:8087</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8088"><span>Cloud Environment</span><span>:8088</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8089"><span>Active Directory</span><span>:8089</span></a>
                <a class="cmd-row" href="http://{{ host_ip }}:8090"><span>Kubernetes API</span><span>:8090</span></a>
              </div>
              <div class="cmd-metric">
                <strong>204</strong>
                <span>Registry Catalogue Entries</span>
              </div>
            </aside>
          </div>

          <div class="cmd-foot">
            <div class="cmd-sectors">
              <span>Web Pentesting</span>
              <span>API Security</span>
              <span>Mobile Backends</span>
              <span>Network Services</span>
              <span>Authorized Labs Only</span>
            </div>
            <div class="cmd-eco-strip">
              <span>Ecosystem:</span>
              <a href="https://www.hackerplus.in" target="_blank" rel="noopener" class="eco-v">hackerplus.in</a>
              <span aria-hidden="true">&middot;</span>
              <a href="https://hplabs.in" target="_blank" rel="noopener" class="eco-l">hplabs.in</a>
              <span aria-hidden="true">&middot;</span>
              <a href="https://hpvuln.in">hpvuln.in</a>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Platform Stats -->
    <section class="stats-bar" aria-label="Platform architecture metrics">
      <div class="container vuln-stats-inner">
        <div class="stat-item reveal">
          <div class="stat-num">12</div>
          <p>Ecosystem Target Apps</p>
        </div>
        <div class="stat-item reveal">
          <div class="stat-num">204</div>
          <p>Registry Catalogue Specs</p>
        </div>
        <div class="stat-item reveal">
          <div class="stat-num">109</div>
          <p>Catalogue Entries Ready</p>
        </div>
        <div class="stat-item reveal">
          <div class="stat-num">HMAC<span class="stat-suf">-256</span></div>
          <p>Session Flag Validation</p>
        </div>
      </div>
    </section>

    <!-- Target Platforms -->
    <section class="vuln-section vuln-section-dark" id="targets">
      <div class="container">
        <div class="section-header reveal">
          <span class="section-tag mono">01 &middot; Target Environments</span>
          <h2>Simulated Corporate <span class="gradient-text">Ecosystem</span></h2>
          <p>Every target represents a realistic business application running inside an isolated environment. Select a service to launch manual security testing on your local range.</p>
          <div class="section-underline"></div>
        </div>

        <div class="target-grid">
          <article class="target-card why-card reveal">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/></svg>
              </div>
              <span class="target-port-badge">Port 8081</span>
            </div>
            <h3>Digital Commerce</h3>
            <p>Simulated e-commerce storefront with catalog browsing, cart state, checkout flows, and customer order histories built for web testing.</p>
            <div class="target-card-meta">
              <span>shop.hpvuln.in</span>
              <a class="target-card-link" href="http://{{ host_ip }}:8081">Launch Shop &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>
              </div>
              <span class="target-port-badge">Port 8082</span>
            </div>
            <h3>Digital Banking</h3>
            <p>High-frequency wire transfer workflows, account dashboards, invoice generation, and financial session validation in an isolated sandbox.</p>
            <div class="target-card-meta">
              <span>bank.hpvuln.in</span>
              <a class="target-card-link" href="http://{{ host_ip }}:8082">Access Banking &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal" data-tone="purple">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
              </div>
              <span class="target-port-badge">Port 8083</span>
            </div>
            <h3>Enterprise Workspace</h3>
            <p>Internal corporate portal modeling single sign-on, employee dashboards, document handling, and multi-module enterprise endpoints.</p>
            <div class="target-card-meta">
              <span>portal.hpvuln.in</span>
              <a class="target-card-link" href="http://{{ host_ip }}:8083">Open Workspace &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>
              </div>
              <span class="target-port-badge">Port 8084</span>
            </div>
            <h3>REST API Gateway</h3>
            <p>Dedicated microservice API endpoints for practicing object-level authorization, function-level checks, JWT validation, and schema review.</p>
            <div class="target-card-meta">
              <span>api.hpvuln.in</span>
              <a class="target-card-link" href="http://{{ host_ip }}:8084">Open REST API &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal" data-tone="purple">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>
              </div>
              <span class="target-port-badge">Port 8085</span>
            </div>
            <h3>GraphQL Service</h3>
            <p>Simulated GraphQL endpoint exposing typed queries, mutations, and introspection paths for structured API security assessment.</p>
            <div class="target-card-meta">
              <span>graphql.hpvuln.in</span>
              <a class="target-card-link" href="http://{{ host_ip }}:8085">Open GraphQL &rarr;</a>
            </div>
          </article>

          <article class="target-card why-card reveal" data-tone="purple">
            <div class="target-card-top">
              <div class="target-card-icon">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="2" width="14" height="20" rx="2" ry="2"/><line x1="12" y1="18" x2="12.01" y2="18"/></svg>
              </div>
              <span class="target-port-badge">Port 8086</span>
            </div>
            <h3>Mobile Backend API</h3>
            <p>Companion mobile backend supporting insecure storage simulations, crypto weakness validation, and certificate-pinning test flows.</p>
            <div class="target-card-meta">
              <span>m-api.hpvuln.in</span>
              <a class="target-card-link" href="http://{{ host_ip }}:8086">Open Mobile API &rarr;</a>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- Domain Coverage -->
    <section class="vuln-section vuln-section-alt">
      <div class="container">
        <div class="section-header reveal">
          <span class="section-tag mono">02 &middot; Domain Coverage</span>
          <h2>Structured Across <span class="gradient-text">Security Tracks</span></h2>
          <p>Target catalogues are separated by domain so researchers and trainees practice manually against realistic protocols and failure modes.</p>
          <div class="section-underline"></div>
        </div>

        <div class="domain-grid">
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">01</span>
            <h3>Web Pentesting</h3>
            <p>Injection, XSS, SSRF, file handling, cache issues, and authentication logic labs.</p>
            <span class="domain-status">Active &middot; 69 Ready</span>
          </div>
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">02</span>
            <h3>API Pentesting</h3>
            <p>BOLA, BFLA, mass assignment, GraphQL exposure, and token verification flaws.</p>
            <span class="domain-status">Active &middot; 20 Ready</span>
          </div>
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">03</span>
            <h3>Mobile Pentesting</h3>
            <p>Backend APIs simulating plaintext storage, weak cryptography, and pinning bypasses.</p>
            <span class="domain-status">Active &middot; 7 Ready</span>
          </div>
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">04</span>
            <h3>Network Services</h3>
            <p>FTP, Telnet, SMTP, SNMP, SSH, and infrastructure enumeration targets.</p>
            <span class="domain-status">Active &middot; 13 Ready</span>
          </div>
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">05</span>
            <h3>Active Directory</h3>
            <p>Simulated corporate identity, Kerberos, and domain escalation scenarios.</p>
            <span class="domain-status planned">In Roadmap</span>
          </div>
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">06</span>
            <h3>Cloud Security</h3>
            <p>Metadata endpoints, IAM policy misconfigurations, and storage exposure labs.</p>
            <span class="domain-status planned">In Roadmap</span>
          </div>
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">07</span>
            <h3>Kubernetes &amp; CI/CD</h3>
            <p>Container orchestration, pipeline secret leakage, and deployment hardening labs.</p>
            <span class="domain-status planned">In Roadmap</span>
          </div>
          <div class="domain-card why-card reveal">
            <span class="domain-card-num">08</span>
            <h3>Wireless &amp; Infra</h3>
            <p>Simulated wireless portals, internal dashboards, and legacy host interfaces.</p>
            <span class="domain-status planned">In Roadmap</span>
          </div>
        </div>
      </div>
    </section>

    <!-- Authorization & Safety -->
    <section class="vuln-section vuln-section-dark" id="authorization">
      <div class="container">
        <div class="auth-callout reveal">
          <div class="auth-callout-copy">
            <div class="auth-callout-icon">
              <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>
            </div>
            <div>
              <h3>Authorized Testing &amp; Simulated Targets Only</h3>
              <p>All applications on <strong>hpvuln.in</strong> are intentionally vulnerable, simulated training environments isolated from production systems and real user data. Test strictly against assigned lab instances inside approved sessions. Unauthorized testing against external hosts or real-world infrastructure is strictly prohibited.</p>
            </div>
          </div>
          <a href="/developer" class="btn btn-ghost">Review API Architecture</a>
        </div>
      </div>
    </section>

    <!-- HackerPlus Ecosystem Cross-Link -->
    <section class="vuln-section vuln-section-alt">
      <div class="container">
        <div class="section-header reveal">
          <span class="section-tag mono">03 &middot; HackerPlus Ecosystem</span>
          <h2>Connected Security <span class="gradient-text">Platforms</span></h2>
          <p>HPVuln provides the isolated target layer behind the wider HackerPlus cybersecurity services and training ecosystem.</p>
          <div class="section-underline"></div>
        </div>

        <div class="eco-grid eco-grid-2">
          <article class="eco-card reveal" data-tone="red">
            <div class="eco-card-glow"></div>
            <div class="eco-card-head">
              <div class="eco-icon-wrap">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
              </div>
              <span class="eco-badge-live">Live</span>
            </div>
            <span class="eco-domain">www.hackerplus.in</span>
            <h3 class="eco-title">HackerPlus Enterprise</h3>
            <p class="eco-desc">Enterprise Red Team, VAPT, 24/7 Blue Team SOC, Cloud Security, GRC compliance, and hands-on cybersecurity education headquartered in Hyderabad.</p>
            <a href="https://www.hackerplus.in" target="_blank" rel="noopener" class="btn btn-red btn-sm">Visit hackerplus.in &rarr;</a>
          </article>

          <article class="eco-card reveal" data-tone="blue">
            <div class="eco-card-glow"></div>
            <div class="eco-card-head">
              <div class="eco-icon-wrap">
                <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>
              </div>
              <span class="eco-badge-live">Live</span>
            </div>
            <span class="eco-domain">hplabs.in</span>
            <h3 class="eco-title">HackerPlus Labs</h3>
            <p class="eco-desc">The learning platform UI for accounts, lab orchestration, flag submission, XP progression, and guided hands-on security exercises connected to HPVuln.</p>
            <a href="https://hplabs.in" target="_blank" rel="noopener" class="btn btn-blue btn-sm">Visit hplabs.in &rarr;</a>
          </article>
        </div>
      </div>
    </section>

    <!-- CTA Banner -->
    <section class="cta-banner">
      <div class="container cta-inner">
        <div class="cta-copy reveal">
          <h2>Ready to integrate or inspect the target registry?</h2>
          <p>Explore service tiers, review API gateway and GraphQL endpoints, or contact the platform team for authorized range onboarding.</p>
        </div>
        <div class="cta-actions reveal">
          <a href="/services" class="btn btn-primary btn-lg">View Plans</a>
          <a href="/support" class="btn btn-ghost btn-lg">Contact Support</a>
        </div>
      </div>
    </section>
    """,
        host_ip=host_ip,
    )
    return render_portal_page(
        meta_title="HPVuln | Simulated Vulnerable Target Platform by HackerPlus",
        meta_desc="Authorized, isolated Docker-based vulnerable target infrastructure powering Web, API, Mobile, and Network security labs for HackerPlus Labs (hplabs.in).",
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
        <h1>Services &amp; <span class="gradient-text">Pricing</span></h1>
        <p>Choose a simulated cloud infrastructure tier inside the HPVuln environment. All billing flows shown here are simulated for authorized training and testing only.</p>
      </div>
    </section>

    <section class="vuln-section vuln-section-alt">
      <div class="container">
        <div class="pricing-grid">
          <article class="pricing-card why-card reveal">
            <div class="pricing-card-head">
              <h3>Cloud Basic</h3>
            </div>
            <p class="pricing-sub">Entry-level simulated workspace tier for solo testers.</p>
            <div class="pricing-amount">$49<span>/mo</span></div>
            <ul class="pricing-features">
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> 1TB Simulated Storage</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> 5 Team Members</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Basic Support Access</li>
            </ul>
            <button type="button" class="btn btn-ghost" disabled>Current Plan</button>
          </article>

          <article class="pricing-card featured why-card reveal">
            <div class="pricing-card-head">
              <h3>Cloud Pro</h3>
              <span class="pricing-badge">Recommended</span>
            </div>
            <p class="pricing-sub">Expanded API, team, and priority lab workflows.</p>
            <div class="pricing-amount">$199<span>/mo</span></div>
            <ul class="pricing-features">
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> 10TB Simulated Storage</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Unlimited Team Members</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Priority Support</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Advanced API Access</li>
            </ul>
            <button type="button" class="btn btn-red" onclick="openUpgradeModal('Cloud Pro', 199)">Upgrade to Pro</button>
          </article>

          <article class="pricing-card why-card reveal">
            <div class="pricing-card-head">
              <h3>Enterprise</h3>
            </div>
            <p class="pricing-sub">Custom isolated deployments for security teams.</p>
            <div class="pricing-amount">Custom</div>
            <ul class="pricing-features">
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Unlimited Storage</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Custom Integrations</li>
              <li><svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg> Dedicated Account Manager</li>
            </ul>
            <button type="button" class="btn btn-ghost" onclick="openUpgradeModal('Enterprise', 'Custom')">Contact Sales</button>
          </article>
        </div>

        <div class="auth-callout reveal" style="margin-top: 40px;">
          <div class="auth-callout-copy">
            <div class="auth-callout-icon">
              <svg class="hp-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
            </div>
            <div>
              <h3>Simulated Billing Notice</h3>
              <p>No real payment is charged on this page. This portal tier flow exists strictly as part of the authorized HPVuln simulated corporate environment.</p>
            </div>
          </div>
          <a href="https://www.hackerplus.in/services" target="_blank" rel="noopener" class="btn btn-primary">Enterprise VAPT Services</a>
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
          <p style="margin-top:0; color:#D8E2F0;">You are about to simulate an infrastructure plan upgrade inside HPVuln.</p>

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
            Simulated transaction processed via HPVuln Bank SSO.
          </div>

          <button type="button" id="confirmBtn" class="btn btn-red" style="width:100%;" onclick="processPayment()">Confirm Payment &amp; Upgrade</button>
          <div id="loadingState" class="hp-modal-status loading">Processing simulated transaction...</div>
          <div id="successState" class="hp-modal-status success">Upgrade simulated successfully.</div>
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
            alert('Successfully upgraded to ' + document.getElementById('planName').innerText + '! The simulated transaction has been recorded.');
          }, 1200);
        }, 1200);
      }
    </script>
    """
    return render_portal_page(
        meta_title="Services & Plans | HPVuln by HackerPlus",
        meta_desc="Simulated infrastructure tiers and pricing plans inside the HPVuln authorized cybersecurity testing environment.",
        page_path="/services",
        active_nav="services",
        page_content=content,
    )


@app.route('/developer')
def developer():
    host_ip = request.host.split(":")[0]
    content = render_template_string(
        """
    <section class="vuln-page-hero">
      <div class="hero-cmd-grid" aria-hidden="true"></div>
      <div class="container vuln-page-hero-inner">
        <span class="section-tag mono">01 &middot; API &amp; Registry Docs</span>
        <h1>Developer <span class="gradient-text">Portal</span></h1>
        <p>Inspect microservice routes, review active simulated credentials, and connect authorized HP Labs tooling to isolated HPVuln target containers.</p>
      </div>
    </section>

    <section class="vuln-section vuln-section-alt">
      <div class="container">
        <div class="dev-layout">
          <aside class="dev-sidebar" aria-label="Developer navigation">
            <a href="/developer" class="dev-nav-link active">
              <span>Overview</span>
              <span class="dev-nav-port">Hub</span>
            </a>
            <a href="http://{{ host_ip }}:8084" class="dev-nav-link">
              <span>REST API Gateway</span>
              <span class="dev-nav-port">:8084</span>
            </a>
            <a href="http://{{ host_ip }}:8085" class="dev-nav-link">
              <span>GraphQL Service</span>
              <span class="dev-nav-port">:8085</span>
            </a>
            <a href="http://{{ host_ip }}:8086" class="dev-nav-link">
              <span>Mobile Backend</span>
              <span class="dev-nav-port">:8086</span>
            </a>
            <a href="http://{{ host_ip }}:3100/health" class="dev-nav-link">
              <span>Registry Health</span>
              <span class="dev-nav-port">:3100</span>
            </a>
            <a href="/support" class="dev-nav-link">
              <span>Integration Support</span>
              <span class="dev-nav-port">Docs</span>
            </a>
          </aside>

          <div class="dev-panel" id="credentials">
            <div class="dev-panel-head">
              <div>
                <h2 style="font-size:1.45rem; color:#FFFFFF; margin-bottom:4px;">Active Credentials</h2>
                <p style="font-size:0.88rem; margin:0;">Masked simulated token preview. Production secrets are supplied solely via environment variables.</p>
              </div>
              <a href="/support" class="btn btn-red btn-sm">Request Lab Key</a>
            </div>

            <div class="cred-row">
              <div>
                <div style="font-weight:600; color:#FFFFFF;">Simulated Lab API Key</div>
                <div class="cred-key">pk_live_**********************</div>
              </div>
              <span class="status-pill-active">Active</span>
            </div>

            <div>
              <h3 style="font-size:1.12rem; color:#FFFFFF; margin-bottom:12px;">Registry Service Endpoints</h3>
              <div class="endpoint-table-wrap">
                <table class="endpoint-table">
                  <thead>
                    <tr>
                      <th>Method</th>
                      <th>Endpoint</th>
                      <th>Purpose</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td><span class="method-badge method-get">GET</span></td>
                      <td class="mono-code">/health</td>
                      <td>Service status and environment health verification</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-get">GET</span></td>
                      <td class="mono-code">/api/catalogue</td>
                      <td>List target entries across Web, API, Mobile, and Network</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-get">GET</span></td>
                      <td class="mono-code">/api/catalogue/summary</td>
                      <td>Aggregate readiness and domain coverage counts</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-post">POST</span></td>
                      <td class="mono-code">/api/labs/start</td>
                      <td>Provision an isolated Docker container with per-session flag</td>
                    </tr>
                    <tr>
                      <td><span class="method-badge method-post">POST</span></td>
                      <td class="mono-code">/api/flags/:labId/validate</td>
                      <td>Constant-time HMAC-SHA256 flag verification endpoint</td>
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
        host_ip=host_ip,
    )
    return render_portal_page(
        meta_title="Developer Portal & API Docs | HPVuln by HackerPlus",
        meta_desc="API documentation, registry endpoints, and simulated service links for integrating authorized lab tooling with HPVuln.",
        page_path="/developer",
        active_nav="developer",
        page_content=content,
    )


@app.route('/support')
def support():
    content = """
    <section class="vuln-page-hero">
      <div class="hero-cmd-grid" aria-hidden="true"></div>
      <div class="container vuln-page-hero-inner">
        <span class="section-tag mono">01 &middot; Platform Assistance</span>
        <h1>Support <span class="gradient-text">Center</span></h1>
        <p>Submit a ticket for lab provisioning issues, API integration inquiries, or authorized testing coordination within the HackerPlus ecosystem.</p>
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
                  <option value="security">Security &amp; Authorization</option>
                </select>
              </div>

              <div class="form-group">
                <label for="ticketMessage">Message</label>
                <textarea id="ticketMessage" rows="5" placeholder="Detailed explanation of your target environment or request..." required></textarea>
              </div>

              <div class="form-group">
                <label for="ticketFile">Attachments</label>
                <input id="ticketFile" type="file" />
              </div>

              <button type="submit" class="btn btn-red" style="align-self:flex-start;">Submit Ticket</button>
              <div id="ticketStatus" class="hp-modal-status success" role="status">
                Ticket recorded in this simulated support portal. For live inquiries, email security@hackerplus.in.
              </div>
            </form>
          </div>

          <aside class="support-aside">
            <div class="info-panel reveal">
              <h3>Authorized Scope</h3>
              <p>Keep all screenshots, payloads, and logs strictly confined to simulated HPVuln targets. Never attach real customer data or live credentials.</p>
              <ul class="info-list">
                <li>
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/><polyline points="22,6 12,13 2,6"/></svg>
                  <a href="mailto:security@hackerplus.in" class="prose-link">security@hackerplus.in</a>
                </li>
                <li>
                  <svg class="hp-svg hp-svg-sm" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                  <span>Isolated Docker lab targets only</span>
                </li>
              </ul>
            </div>

            <div class="info-panel reveal">
              <h3>HackerPlus Ecosystem</h3>
              <p>Need enterprise VAPT engagements or guided cyber-range courses? Visit our sister platforms directly.</p>
              <div style="display:flex; flex-direction:column; gap:10px; margin-top:16px;">
                <a href="https://www.hackerplus.in" target="_blank" rel="noopener" class="btn btn-ghost btn-sm" style="width:100%;">HackerPlus Main &rarr;</a>
                <a href="https://hplabs.in" target="_blank" rel="noopener" class="btn btn-blue btn-sm" style="width:100%;">HP Labs Range &rarr;</a>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </section>
    """
    return render_portal_page(
        meta_title="Support Center | HPVuln by HackerPlus",
        meta_desc="Support desk and ticket form for authorized HPVuln simulated target environments and HackerPlus Labs integration.",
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
        <h1>Resource Not Found</h1>
        <p>The requested resource does not exist on this HPVuln portal node. Return to the main hub or inspect active simulated targets.</p>
        <div style="display:flex; gap:12px; justify-content:center; flex-wrap:wrap;">
          <a href="/" class="btn btn-red">Return Home</a>
          <a href="/developer" class="btn btn-ghost">Developer Docs</a>
        </div>
      </div>
    </section>
    """
    return render_portal_page(
        meta_title="404 Not Found | HPVuln",
        meta_desc="The requested HPVuln portal resource could not be found.",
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
        <p>An unexpected error occurred while serving this portal route. Please retry or report the issue via the Support Center.</p>
        <div style="display:flex; gap:12px; justify-content:center; flex-wrap:wrap;">
          <a href="/" class="btn btn-red">Return Home</a>
          <a href="/support" class="btn btn-ghost">Support Center</a>
        </div>
      </div>
    </section>
    """
    return render_portal_page(
        meta_title="500 Internal Error | HPVuln",
        meta_desc="An internal error occurred on the HPVuln portal.",
        page_path="/500",
        active_nav="",
        page_content=content,
        robots_meta="noindex,follow",
        status_code=500,
        include_schema=False,
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', '80')))

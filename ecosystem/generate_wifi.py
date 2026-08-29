import os
import re
import json

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
registry_mappings = []

for line in lines:
    if "wifi.hpvuln.local" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 7:
            vuln_concept = parts[1]
            func = parts[6]
            safe_v = re.sub(r'[^a-zA-Z0-9]', '_', vuln_concept.lower())
            
            # Generate a mock lab_id for the registry integration
            lab_id = f"wifi-{safe_v[:10]}-001"
            vuln_id = "VULN-" + safe_v.upper()[:15]
            
            vulns.append((vuln_concept, func))
            registry_mappings.append((lab_id, vuln_id, "hpvuln-wifi"))

print(f"Found {len(vulns)} primary/variant vulnerabilities for Wireless.")

app_code = """
import os
import json
import base64
from flask import Flask, request, jsonify, make_response, redirect, render_template_string

app = Flask(__name__)
app.secret_key = 'HPVuln-wifi-secret'

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Wireless Controller</title>
<style>
    body { font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; margin: 0; background: #e0e6ed; color: #333; }
    .header { background: #2c3e50; color: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; }
    .header h1 { margin: 0; font-size: 1.5rem; }
    .nav { background: #ecf0f1; padding: 0.5rem 2rem; border-bottom: 1px solid #bdc3c7; }
    .nav a { color: #2980b9; text-decoration: none; margin-right: 1.5rem; font-weight: bold; }
    .content { padding: 2rem; max-width: 900px; margin: 0 auto; }
    .card { background: #fff; padding: 1.5rem; border-radius: 6px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); margin-bottom: 1.5rem; }
    pre { background: #f8f9fa; padding: 10px; border: 1px solid #ddd; border-radius: 4px; overflow-x: auto; }
</style>
</head>
<body>
    <div class="header">
        <h1>Wireless Access Controller</h1>
        <span>SSID: _Corp</span>
    </div>
    <div class="nav">
        <a href="/">Dashboard</a>
        <a href="/clients">Connected Clients</a>
        <a href="/config">WLAN Config</a>
        <a href="/diagnostics">Diagnostics</a>
    </div>
    <div class="content">
        <div class="card">
            {{ content|safe }}
        </div>
    </div>
</body>
</html>
'''

@app.route('/')
def index():
    content = "<h2>WLC Dashboard</h2><p>Corporate Wireless Controller.</p><p>Status: 3 APs Online.</p><p>Guest Network: Enabled</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""

for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/wlc/v1/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST'])
def wifi_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
"""
    if "WEP Cracking" in v:
        code += f"""
    # VULNERABLE WEP Cracking (Simulating an exposed packet capture or legacy config)
    result = "Legacy network backup packet capture containing IVs for WEP decryption downloaded."
"""
    elif "WPA2 Enterprise PEAP Bypass" in v:
        code += f"""
    # VULNERABLE WPA2 PEAP (Simulating an API endpoint handling captive portal / RADIUS proxy requests improperly)
    result = "RADIUS challenge bypassed. Access-Accept sent for unvalidated client certificate."
"""
    elif "WPS PIN" in v:
        code += f"""
    # VULNERABLE WPS PIN Brute Force (Simulating an exposed diagnostic tool allowing WPS pairing testing without rate limits)
    if data:
        if data == "12345670":
            result = "WPS PIN accepted. Provisioning credential returned."
        else:
            result = "WPS PIN incorrect."
    else:
        result = "Enter 8-digit WPS PIN to test pairing."
"""
    else:
        code += f"""
    if data:
        result = f"Processed Wireless API request: {{data}}"
    else:
        result = "Wireless API Endpoint Active."
"""

    code += f"""
    content = f"<h2>{func}</h2><h3>Diagnostic: {v}</h3><pre>{{result}}</pre>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""
    app_code += code

app_code += """
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
"""

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\wifi", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\wifi\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated wifi/app.py successfully.")

with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\wifi_registry_mappings.json", "w") as f:
    json.dump(registry_mappings, f, indent=2)

print("Saved wifi_registry_mappings.json")


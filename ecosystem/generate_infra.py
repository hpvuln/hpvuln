import os
import re

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
for line in lines:
    if "internal.hpvuln.local" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 6:
            vuln_name = parts[1]
            func = parts[6]
            vulns.append((vuln_name, func))

print(f"Found {len(vulns)} primary/variant vulnerabilities for Infrastructure.")

app_code = """
import os
import sqlite3
import subprocess
import pickle
import base64
import json
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)
app.secret_key = 'HPVuln-infra-secret'

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Intranet & Ops</title>
<style>
    body { font-family: monospace; margin: 0; background: #000; color: #0f0; }
    .header { background: #111; border-bottom: 2px solid #0f0; padding: 1rem; }
    .nav { display: flex; gap: 1rem; padding: 1rem; background: #0a0a0a; border-bottom: 1px solid #333; }
    .nav a { color: #0f0; text-decoration: none; }
    .nav a:hover { text-decoration: underline; background: #222; }
    .content { padding: 2rem; }
    .card { background: #111; padding: 1rem; margin-bottom: 1rem; border: 1px solid #0f0; }
</style>
</head>
<body>
    <div class="header"><h1>[ INTERNAL ] Infrastructure Operations</h1></div>
    <div class="nav">
        <a href="/">System Status</a>
        <a href="/network">Network Diagnostics</a>
        <a href="/config">Device Configurations</a>
        <a href="/monitoring">Monitoring Dashboard</a>
    </div>
    <div class="content">
        {{ content|safe }}
    </div>
</body>
</html>
'''

@app.route('/')
def index():
    content = "<h2>System Overview</h2><p>ALL SYSTEMS NOMINAL.</p><p>Authorized internal personnel only.</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""

for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/infra/v1/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST'])
def infra_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "[WARNING] Execute diagnostic with ?data="
    
"""
    if "Command Injection" in v or "RCE" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE CMD INJECTION (simulating network ping/traceroute/dig)
            output = subprocess.check_output(f"echo {{data}}", shell=True, text=True)
            result = f"<pre>{{output.strip()}}</pre>"
        except Exception as e:
            result = f"<pre class='error'>{{str(e)}}</pre>"
"""
    elif "SSRF" in v:
        code += f"""
    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF (simulating webhook tests or internal proxy checks)
            output = urllib.request.urlopen(data).read().decode('utf-8')
            result = f"<div>Webhook response length: {{len(output)}} bytes.</div>"
        except Exception as e:
            result = f"<div style='color:red;'>Connection failed.</div>"
"""
    elif "SQL Injection" in v or "SQLi" in v:
        code += f"""
    if data:
        try:
            conn = sqlite3.connect(':memory:')
            conn.execute("CREATE TABLE config (id INT, item TEXT)")
            conn.execute("INSERT INTO config VALUES (1, 'firewall_rules_secret')")
            # VULNERABLE SQLi
            res = conn.execute(f"SELECT * FROM config WHERE item = '{{data}}'").fetchall()
            result = f"<pre>{{res}}</pre>"
        except Exception as e:
            result = f"<pre class='error'>{{str(e)}}</pre>"
"""
    elif "Directory Traversal" in v or "Path Traversal" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE Path Traversal (simulating reading log files)
            with open(f"/tmp/{{data}}", 'r') as f:
                content = f.read()
            result = f"<pre>{{content}}</pre>"
        except Exception as e:
            result = f"Error reading log file."
"""
    elif "Deserialization" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE Deserialization (simulating reading serialized internal IPC objects)
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = "Invalid IPC token."
"""
    elif "XXE" in v:
        code += f"""
    if data:
        from lxml import etree
        try:
            # VULNERABLE XXE (simulating parsing legacy XML config files)
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = "XML Parsing error."
"""
    else:
        code += f"""
    if data:
        result = f"<pre>Processed Intranet Request: {{data}}</pre>"
"""

    code += f"""
    content = f"<h2>{func} Module</h2><h3>Diagnostic: {v}</h3><p>{{result}}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""
    app_code += code

app_code += """
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
"""

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\infra", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\infra\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated infra/app.py successfully.")


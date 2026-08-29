import os
import re

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
for line in lines:
    if "Connect" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 6:
            vuln_name = parts[1]
            func = parts[6]
            vulns.append((vuln_name, func))

print(f"Found {len(vulns)} primary vulnerabilities.")

# Let's generate a Flask blueprint/app for this
app_code = """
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

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Connect</title>
<style>
    body { font-family: Arial; margin: 0; background: #f4f4f9; }
    .header { background: #1e293b; color: white; padding: 1rem; }
    .nav { display: flex; gap: 1rem; padding: 1rem; background: #e2e8f0; }
    .content { padding: 2rem; }
    .card { background: white; padding: 1rem; margin-bottom: 1rem; border-radius: 5px; }
</style>
</head>
<body>
    <div class="header"><h1>Connect (Enterprise Portal)</h1></div>
    <div class="nav">
        <a href="/">Dashboard</a>
        <a href="/profile">User Profile</a>
        <a href="/search">Search</a>
        <a href="/report">Reporting</a>
        <a href="/admin">Admin Dashboard</a>
        <a href="/settings">Account Settings</a>
        <a href="/api">API</a>
    </div>
    <div class="content">
        {{ content|safe }}
    </div>
</body>
</html>
'''

@app.route('/')
def index():
    content = "<h2>Welcome to the Enterprise Portal</h2><p>Select a module from the navigation above.</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""

route_map = {}
for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST'])
def vuln_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '')
    result = "Execute functionality via ?data="
    
"""
    if "SQL" in v:
        code += f"""
    try:
        conn = sqlite3.connect(':memory:')
        conn.execute("CREATE TABLE users (id INT, name TEXT)")
        conn.execute("INSERT INTO users VALUES (1, 'admin')")
        # VULNERABLE SQLi
        res = conn.execute(f"SELECT * FROM users WHERE name = '{{data}}'").fetchall()
        result = str(res)
    except Exception as e:
        result = str(e)
"""
    elif "Command Injection" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE CMD INJECTION
            result = subprocess.check_output(f"echo {{data}}", shell=True, text=True)
        except Exception as e:
            result = str(e)
"""
    elif "XSS" in v:
        code += f"""
    # VULNERABLE XSS
    result = f"Search results for: {{data}}"
"""
    elif "XXE" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE XXE
            parser = etree.XMLParser(resolve_entities=True)
            tree = etree.fromstring(data.encode(), parser)
            result = tree.text
        except Exception as e:
            result = str(e)
"""
    elif "Deserialization" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE DESERIALIZATION
            obj = pickle.loads(base64.b64decode(data))
            result = str(obj)
        except Exception as e:
            result = str(e)
"""
    elif "SSRF" in v:
        code += f"""
    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            result = urllib.request.urlopen(data).read().decode('utf-8')
        except Exception as e:
            result = str(e)
"""
    else:
        code += f"""
    # Generic reflective endpoint representing {v}
    result = f"Processed {v}: {{data}}"
"""

    code += f"""
    content = f"<h2>{func} Module</h2><h3>Feature: {v}</h3><p>{{result}}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""
    app_code += code

app_code += """
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
"""

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\portal", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\portal\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated portal/app.py successfully.")


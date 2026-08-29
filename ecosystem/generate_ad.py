import os
import re
import json

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
registry_mappings = []

for line in lines:
    if "corp.hpvuln.local" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 7:
            vuln_concept = parts[1]
            func = parts[6]
            safe_v = re.sub(r'[^a-zA-Z0-9]', '_', vuln_concept.lower())
            
            # Generate a mock lab_id for the registry integration
            lab_id = f"ad-{safe_v[:10]}-001"
            vuln_id = "VULN-" + safe_v.upper()[:15]
            
            vulns.append((vuln_concept, func))
            registry_mappings.append((lab_id, vuln_id, "hpvuln-ad"))

print(f"Found {len(vulns)} primary/variant vulnerabilities for AD.")

app_code = """
import os
import json
import base64
from flask import Flask, request, jsonify, make_response, redirect, render_template_string

app = Flask(__name__)
app.secret_key = 'HPVuln-ad-secret'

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

@app.route('/')
def index():
    content = "<h2>Active Directory Dashboard</h2><p>Welcome to the web-based Active Directory administration portal.</p><p>Status: All Domain Controllers Online.</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""

for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/ad/v1/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST'])
def ad_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
"""
    if "Kerberoasting" in v:
        code += f"""
    # VULNERABLE Kerberoasting (Simulating exposing SPNs / TGS tickets in an API)
    result = "Service Principal Name found: HTTP/corp.hpvuln.local. Ticket Granting Service ticket (TGS) extracted for offline cracking."
"""
    elif "AS-REP" in v:
        code += f"""
    # VULNERABLE AS-REP Roasting (Simulating exposing AS-REP responses for accounts without pre-auth)
    result = "Account 'svc_backup' does not require Kerberos pre-authentication. AS-REP hash dumped."
"""
    elif "DCSync" in v:
        code += f"""
    # VULNERABLE DCSync (Simulating a dashboard endpoint that improperly invokes replication privileges)
    result = "Directory Replication Service (DRS) Remote Protocol initiated. Replicating NTDS.dit hashes."
"""
    elif "Pass-the-Hash" in v:
        code += f"""
    # VULNERABLE Pass-the-Hash (Simulating an auth gateway that accepts raw NTLM hashes instead of passwords)
    if data:
        result = f"Authentication successful for hash {{data}}. Session granted."
    else:
        result = "Please provide NTLM hash for authentication gateway."
"""
    elif "Golden Ticket" in v:
        code += f"""
    # VULNERABLE Golden Ticket (Simulating a profile endpoint that trusts any supplied forged PAC/TGT)
    if data:
        result = f"KRBTGT validation bypassed. Forged Ticket Granting Ticket accepted. Domain Admin privileges granted for {{data}}."
    else:
        result = "Provide ticket data."
"""
    elif "XSS" in v:
        code += f"""
    # VULNERABLE XSS in File Upload Name
    if data:
        result = f"File uploaded successfully: <b>{{data}}</b>" # Vulnerable to XSS
    else:
        result = "Upload a file to see its name reflected."
"""
    elif "Open Redirect" in v:
        code += f"""
    # VULNERABLE Open Redirect in Ad Tracker / Search
    if data:
        return redirect(data) # Vulnerable Open Redirect
    else:
        result = "Provide 'data' URL parameter to redirect."
"""
    else:
        code += f"""
    if data:
        result = f"Processed AD request: {{data}}"
    else:
        result = "AD Endpoint Active."
"""

    if "Open Redirect" not in v:
        code += f"""
    content = f"<h2>{func}</h2><h3>Diagnostic: {v}</h3><p>{{result}}</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""
    app_code += code

app_code += """
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
"""

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\ad", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\ad\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated ad/app.py successfully.")

with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\ad_registry_mappings.json", "w") as f:
    json.dump(registry_mappings, f, indent=2)

print("Saved ad_registry_mappings.json")


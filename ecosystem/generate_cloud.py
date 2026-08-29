import os
import re
import json

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
for line in lines:
    if "cloud.hpvuln.in" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 6:
            lab_id = parts[0]
            vuln_name = parts[1]
            func = parts[6]
            vulns.append((lab_id, vuln_name, func))

print(f"Found {len(vulns)} primary/variant vulnerabilities for Cloud.")

app_code = """
import os
import sqlite3
import subprocess
import pickle
import base64
import json
from flask import Flask, request, jsonify, make_response

app = Flask(__name__)
app.secret_key = 'HPVuln-cloud-secret'

@app.route('/')
def index():
    return jsonify({
        "status": "online",
        "service": "Cloud Management API",
        "version": "cloud-v3.0.1",
        "region": "us-east-1"
    })
"""

registry_mappings = []

for i, (lab_id, v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/cloud/v1/{func.lower().replace(' ', '_')}/{safe_v}"
    
    # Store mapping for the registry
    vuln_id = "VULN-" + safe_v.upper()[:10]
    registry_mappings.append((lab_id, vuln_id))
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST', 'PUT', 'DELETE'])
def cloud_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
    result = {{"message": "Cloud API Endpoint reached", "expected_input": "?data="}}
    
"""
    if "SSRF" in v:
        code += f"""
    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF (simulating metadata service proxy or external resource fetch)
            req = urllib.request.Request(data, headers={{'Metadata-Flavor': 'Google'}})
            output = urllib.request.urlopen(req, timeout=3).read().decode('utf-8')
            result = {{"proxy_response": output[:200], "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    elif "IDOR" in v or "BOLA" in v:
        code += f"""
    if data:
        # VULNERABLE IDOR / BOLA in Cloud Context
        result = {{"cloud_resource_data": f"Sensitive cloud config for tenant/resource ID {{data}}", "status": "success"}}
"""
    elif "IAM" in v or "Privilege" in v or "BFLA" in v:
        code += f"""
    # VULNERABLE BFLA / IAM Misconfiguration
    result = {{"action_performed": f"Cloud IAM Admin action executed successfully", "status": "success"}}
"""
    elif "Mass Assignment" in v:
        code += f"""
    if request.is_json:
        # VULNERABLE MASS ASSIGNMENT (e.g. updating a cloud resource policy)
        result = {{"cloud_policy_updated": request.json, "status": "success"}}
"""
    elif "Injection" in v and "SQL" in v:
        code += f"""
    if data:
        try:
            conn = sqlite3.connect(':memory:')
            conn.execute("CREATE TABLE resources (id INT, tenant TEXT)")
            conn.execute("INSERT INTO resources VALUES (1, 'secret_tenant_token')")
            # VULNERABLE SQLi
            res = conn.execute(f"SELECT * FROM resources WHERE tenant = '{{data}}'").fetchall()
            result = {{"resource_query": res, "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    elif "Command Injection" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE CMD INJECTION (simulating e.g. a cloud shell diagnostic)
            output = subprocess.check_output(f"echo {{data}}", shell=True, text=True)
            result = {{"diagnostic_output": output.strip(), "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    elif "Security Misconfiguration" in v or "Exposed" in v or "S3" in v:
        code += f"""
    # Simulating exposed bucket or verbose error
    result = {{"bucket_contents": ["secret_backup.zip", "db_dump.sql"], "acl": "public-read", "status": "success"}}
"""
    else:
        code += f"""
    if data:
        result = {{"cloud_processed": data, "status": "success"}}
"""

    code += f"""
    return jsonify(result)
"""
    app_code += code

app_code += """
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
"""

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\cloud", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\cloud\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated cloud/app.py successfully.")

# Also generate a JSON file containing the registry mappings so we can easily inject them into registry/app.py
with open("cloud_registry_mappings.json", "w") as f:
    json.dump(registry_mappings, f, indent=2)



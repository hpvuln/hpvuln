import os
import re

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
for line in lines:
    if "m-api.hpvuln.in" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 6:
            vuln_name = parts[1]
            func = parts[6]
            vulns.append((vuln_name, func))

print(f"Found {len(vulns)} primary/variant vulnerabilities for Mobile Backend.")

app_code = """
import os
import sqlite3
import subprocess
import pickle
import base64
import json
import jwt
from flask import Flask, request, jsonify, make_response

app = Flask(__name__)
app.secret_key = 'HPVuln-mobile-secret'

@app.route('/')
def index():
    return jsonify({
        "status": "online",
        "service": "Mobile Backend API",
        "version": "m-api-v2.1.0",
        "device_registration": True
    })
"""

for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/m-api/v1/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST', 'PUT', 'DELETE'])
def mapi_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
    result = {{"message": "Mobile API Endpoint reached", "expected_input": "?data="}}
    
"""
    if "IDOR" in v or "BOLA" in v:
        code += f"""
    if data:
        # VULNERABLE IDOR / BOLA in Mobile Context
        result = {{"device_data": f"Sensitive mobile device config for device ID {{data}}", "status": "success"}}
"""
    elif "Broken Function Level Authorization" in v or "BFLA" in v:
        code += f"""
    # VULNERABLE BFLA
    result = {{"action_performed": f"MDM Admin action executed successfully", "status": "success"}}
"""
    elif "Mass Assignment" in v:
        code += f"""
    if request.is_json:
        # VULNERABLE MASS ASSIGNMENT
        result = {{"mobile_profile_updated": request.json, "status": "success"}}
"""
    elif "Injection" in v and "SQL" in v:
        code += f"""
    if data:
        try:
            conn = sqlite3.connect(':memory:')
            conn.execute("CREATE TABLE devices (id INT, uuid TEXT)")
            conn.execute("INSERT INTO devices VALUES (1, 'secret_device_token')")
            # VULNERABLE SQLi
            res = conn.execute(f"SELECT * FROM devices WHERE uuid = '{{data}}'").fetchall()
            result = {{"device_sync": res, "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    elif "Command Injection" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE CMD INJECTION (simulating e.g. a diagnostic ping or shell tool)
            output = subprocess.check_output(f"echo {{data}}", shell=True, text=True)
            result = {{"diagnostic_output": output.strip(), "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    elif "Improper Asset Management" in v or "Deprecated" in v:
        code += f"""
    result = {{"warning": "Using deprecated v1 mobile endpoint.", "data": data, "status": "success"}}
"""
    elif "Security Misconfiguration" in v:
        code += f"""
    # Simulating verbose error or exposed debug route
    result = {{"debug_info": {{"ENV": "production", "DB_URI": "sqlite:///:memory:"}}, "status": "success"}}
"""
    elif "Lack of Resources & Rate Limiting" in v or "Rate Limit" in v:
        code += f"""
    # No rate limiting implemented here intentionally
    result = {{"otp_sent": True, "target": data, "status": "success"}}
"""
    else:
        code += f"""
    if data:
        result = {{"mobile_processed": data, "status": "success"}}
"""

    code += f"""
    return jsonify(result)
"""
    app_code += code

app_code += """
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
"""

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\mobile_api", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\mobile_api\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated mobile_api/app.py successfully.")


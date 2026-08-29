import os
import re

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
for line in lines:
    if "api.hpvuln.in" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 6:
            vuln_name = parts[1]
            func = parts[6]
            vulns.append((vuln_name, func))

print(f"Found {len(vulns)} primary/variant vulnerabilities for API.")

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
app.secret_key = 'HPVuln-api-secret'

@app.route('/')
def index():
    return jsonify({
        "status": "online",
        "service": "API Gateway",
        "version": "v1.4.2",
        "endpoints_active": True
    })
"""

for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/api/v1/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST', 'PUT', 'DELETE'])
def api_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
    result = {{"message": "Endpoint reached", "expected_input": "?data="}}
    
"""
    if "BOLA" in v or "IDOR" in v:
        code += f"""
    if data:
        # VULNERABLE BOLA/IDOR
        result = {{"user_data": f"Sensitive data for user ID {{data}}", "status": "success"}}
"""
    elif "BFLA" in v:
        code += f"""
    # VULNERABLE BFLA
    result = {{"action_performed": f"Admin action executed successfully", "status": "success"}}
"""
    elif "Mass Assignment" in v:
        code += f"""
    if request.is_json:
        # VULNERABLE MASS ASSIGNMENT
        result = {{"user_updated": request.json, "status": "success"}}
"""
    elif "JWT" in v:
        code += f"""
    auth_header = request.headers.get('Authorization')
    if auth_header and auth_header.startswith('Bearer '):
        token = auth_header.split(' ')[1]
        try:
            # VULNERABLE JWT (e.g. alg=none, weak secret, etc. simulated by accepting anything decoded without verify)
            decoded = jwt.decode(token, options={{"verify_signature": False}})
            result = {{"authenticated_as": decoded, "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
    else:
        result = {{"error": "Missing or invalid token", "status": "failed"}}
"""
    elif "SQL" in v:
        code += f"""
    if data:
        try:
            conn = sqlite3.connect(':memory:')
            conn.execute("CREATE TABLE records (id INT, value TEXT)")
            conn.execute("INSERT INTO records VALUES (1, 'secret_api_key')")
            # VULNERABLE SQLi
            res = conn.execute(f"SELECT * FROM records WHERE value = '{{data}}'").fetchall()
            result = {{"data": res, "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    elif "Command Injection" in v:
        code += f"""
    if data:
        try:
            # VULNERABLE CMD INJECTION
            output = subprocess.check_output(f"echo {{data}}", shell=True, text=True)
            result = {{"output": output.strip(), "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    elif "SSRF" in v:
        code += f"""
    if data:
        import urllib.request
        try:
            # VULNERABLE SSRF
            output = urllib.request.urlopen(data).read().decode('utf-8')
            result = {{"fetch_result": output, "status": "success"}}
        except Exception as e:
            result = {{"error": str(e), "status": "failed"}}
"""
    else:
        code += f"""
    if data:
        result = {{"processed": data, "status": "success"}}
"""

    code += f"""
    return jsonify(result)
"""
    app_code += code

app_code += """
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
"""

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\api", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\api\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated api/app.py successfully.")


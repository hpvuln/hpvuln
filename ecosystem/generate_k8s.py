import os
import re
import json

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
registry_mappings = []

for line in lines:
    if "k8s.hpvuln.local" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 7:
            vuln_concept = parts[1]
            func = parts[6]
            safe_v = re.sub(r'[^a-zA-Z0-9]', '_', vuln_concept.lower())
            
            # Generate a mock lab_id for the registry integration
            lab_id = f"k8s-{safe_v[:10]}-001"
            vuln_id = "VULN-" + safe_v.upper()[:15]
            
            vulns.append((vuln_concept, func))
            registry_mappings.append((lab_id, vuln_id, "hpvuln-k8s"))

print(f"Found {len(vulns)} primary/variant vulnerabilities for K8s.")

app_code = """
import os
import json
import base64
from flask import Flask, request, jsonify, make_response, redirect, render_template_string

app = Flask(__name__)
app.secret_key = 'HPVuln-k8s-secret'

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Cluster UI</title>
<style>
    body { font-family: 'Consolas', monospace; margin: 0; background: #1e1e1e; color: #d4d4d4; }
    .header { background: #3279cb; color: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; }
    .header h1 { margin: 0; font-size: 1.5rem; }
    .nav { background: #252526; padding: 0.5rem 2rem; border-bottom: 1px solid #3e3e42; }
    .nav a { color: #4fc1ff; text-decoration: none; margin-right: 1rem; font-weight: bold; }
    .content { padding: 2rem; max-width: 1000px; margin: 0 auto; }
    .card { background: #2d2d30; padding: 1.5rem; border-radius: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.5); margin-bottom: 1.5rem; border-left: 4px solid #3279cb; }
    pre { background: #1e1e1e; padding: 10px; border: 1px solid #3e3e42; overflow-x: auto; }
</style>
</head>
<body>
    <div class="header">
        <h1>K8s Cluster Management</h1>
        <span>Cluster: k8s.hpvuln.local</span>
    </div>
    <div class="nav">
        <a href="/">Overview</a>
        <a href="/namespaces">Namespaces</a>
        <a href="/pods">Pods</a>
        <a href="/secrets">Secrets (Admin)</a>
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
    content = "<h2>Cluster Overview</h2><p>Kubernetes Control Plane.</p><p>Status: Healthy.</p><pre>Nodes: 3\\nPods: 42\\nServices: 18</pre>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""

for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/api/v1/namespaces/default/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST'])
def k8s_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
"""
    if "Pod Escape" in v:
        code += f"""
    # VULNERABLE Pod Escape (Simulating a privileged pod execution context)
    result = "Executing command in privileged pod context... Host filesystem mounted at /host. Capability SYS_ADMIN granted."
"""
    elif "Secrets Exposure" in v:
        code += f"""
    # VULNERABLE K8s Secrets Exposure (Simulating an API endpoint returning base64 secrets)
    result = '{{"apiVersion": "v1", "kind": "Secret", "data": {{"token": "aHB2dWxue2s4c19zZWNyZXRfOWFmOH0="}}}}'
"""
    elif "Tiller Exposure" in v:
        code += f"""
    # VULNERABLE Tiller Exposure (Simulating exposed Helm Tiller gRPC API)
    result = "Tiller gRPC endpoint responding on 44134 without mutual TLS. Ready to deploy Helm charts."
"""
    elif "Dashboard Unauthenticated" in v:
        code += f"""
    # VULNERABLE K8s Dashboard (Simulating unauthenticated access to the dashboard)
    result = "Dashboard access granted. No ServiceAccount bearer token required. Cluster-admin rights assumed."
"""
    elif "Docker Socket Exposure" in v:
        code += f"""
    # VULNERABLE Docker Socket Exposure (Simulating /var/run/docker.sock mounted in the container)
    result = "Docker daemon socket available at /var/run/docker.sock. Ready to spawn sibling containers."
"""
    else:
        code += f"""
    if data:
        result = f"Processed K8s API request: {{data}}"
    else:
        result = "K8s API Endpoint Active."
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

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\k8s", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\k8s\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated k8s/app.py successfully.")

with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\k8s_registry_mappings.json", "w") as f:
    json.dump(registry_mappings, f, indent=2)

print("Saved k8s_registry_mappings.json")


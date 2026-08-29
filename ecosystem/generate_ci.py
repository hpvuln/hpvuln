import os
import re
import json

md_path = r"C:\Users\VIJAY\.gemini\antigravity\brain\29873dc5-4eb6-4409-b7ab-10a1366b83cf\hpvuln_architecture.md"

with open(md_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

vulns = []
registry_mappings = []

for line in lines:
    if "ci.hpvuln.local" in line and "|" in line:
        parts = [p.strip() for p in line.split("|")]
        if len(parts) > 7:
            vuln_concept = parts[1]
            func = parts[6]
            safe_v = re.sub(r'[^a-zA-Z0-9]', '_', vuln_concept.lower())
            
            # Generate a mock lab_id for the registry integration
            lab_id = f"ci-{safe_v[:10]}-001"
            vuln_id = "VULN-" + safe_v.upper()[:15]
            
            vulns.append((vuln_concept, func))
            registry_mappings.append((lab_id, vuln_id, "hpvuln-ci"))

print(f"Found {len(vulns)} primary/variant vulnerabilities for DevOps.")

app_code = """
import os
import json
import base64
import subprocess
from flask import Flask, request, jsonify, make_response, redirect, render_template_string

app = Flask(__name__)
app.secret_key = 'HPVuln-ci-secret'

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head><title>Pipeline Server</title>
<style>
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; margin: 0; background: #fafafa; color: #333; }
    .header { background: #292961; color: white; padding: 1rem 2rem; display: flex; justify-content: space-between; align-items: center; }
    .header h1 { margin: 0; font-size: 1.5rem; }
    .nav { background: #fff; padding: 0.5rem 2rem; border-bottom: 1px solid #eaeaea; }
    .nav a { color: #292961; text-decoration: none; margin-right: 1.5rem; font-weight: bold; }
    .content { padding: 2rem; max-width: 900px; margin: 0 auto; }
    .card { background: #fff; padding: 1.5rem; border-radius: 6px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-bottom: 1.5rem; border-top: 4px solid #292961; }
    pre { background: #f4f4f4; padding: 15px; border-radius: 4px; overflow-x: auto; font-family: monospace; }
</style>
</head>
<body>
    <div class="header">
        <h1>Pipeline Server</h1>
        <span>Instance: ci.hpvuln.local</span>
    </div>
    <div class="nav">
        <a href="/">Jobs</a>
        <a href="/runners">Runners</a>
        <a href="/registry">Internal Registry</a>
        <a href="/system">Manage</a>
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
    content = "<h2>Build Jobs</h2><p>CI/CD Jenkins and GitLab Runners Hub.</p><p>Status: 14 builds running.</p>"
    return render_template_string(HTML_TEMPLATE, content=content)
"""

for i, (v, func) in enumerate(vulns):
    safe_v = re.sub(r'[^a-zA-Z0-9]', '_', v.lower())
    route_path = f"/ci/v1/{func.lower().replace(' ', '_')}/{safe_v}"
    
    code = f"""
@app.route('{route_path}', methods=['GET', 'POST'])
def ci_{i}_{safe_v}():
    # Vulnerability: {v}
    # Mapped to: {func}
    data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
"""
    if "Jenkins" in v:
        code += f"""
    # VULNERABLE Jenkins Script Console (Simulating unauthenticated Groovy script execution)
    if data:
        result = "Result: java.lang.Runtime.getRuntime().exec() invoked. Output: 'groovy_script_execution_success'"
    else:
        result = "Groovy Script Console. Post 'data' to execute."
"""
    elif "GitLab" in v:
        code += f"""
    # VULNERABLE GitLab CI Runner Abuse (Simulating malicious .gitlab-ci.yml runner execution)
    result = "Runner accepted pipeline definition. Executing untrusted container workload as root on shared runner."
"""
    elif "Dependency Confusion" in v:
        code += f"""
    # VULNERABLE Dependency Confusion (Simulating a local NPM proxy prioritizing public registry over private)
    result = "Package 'hp-internal-auth' requested. Fetched from public npmjs.org instead of internal registry. Build started with malicious package."
"""
    elif "Malicious NPM" in v:
        code += f"""
    # VULNERABLE Malicious NPM Package (Simulating execution of a compromised preinstall hook)
    result = "Running preinstall script for package... Spawned reverse shell to 10.0.0.99. Build success."
"""
    else:
        code += f"""
    if data:
        result = f"Processed Pipeline request: {{data}}"
    else:
        result = "Pipeline API Endpoint Active."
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

os.makedirs(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\ci", exist_ok=True)
with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\ci\app.py", "w", encoding="utf-8") as f:
    f.write(app_code)

print("Generated ci/app.py successfully.")

with open(r"C:\Users\VIJAY\Downloads\HPVuln\ecosystem\ci_registry_mappings.json", "w") as f:
    json.dump(registry_mappings, f, indent=2)

print("Saved ci_registry_mappings.json")


import re, os, hashlib

services = ['api', 'graph', 'mobile_api', 'infra', 'cloud', 'ad', 'k8s', 'wifi', 'ci', 'portal']

def get_tough_condition(vuln_name):
    name_lower = vuln_name.lower()
    if 'sql' in name_lower or 'sqli' in name_lower:
        return "if data and (('UNION' in data.upper() and 'SELECT' in data.upper()) or \"' OR '1'='1\" in data.upper()):", "Requires explicit UNION SELECT or exact boolean matching"
    elif 'xss' in name_lower or 'scripting' in name_lower or 'html' in name_lower:
        return "if data and (('<script>' in data.lower() and 'alert' in data.lower()) or 'onerror=alert' in data.lower().replace(' ', '')):", "Requires functioning alert payload"
    elif 'ssrf' in name_lower or 'request forgery' in name_lower or 'imds' in name_lower:
        return "if data and ('169.254.169.254/latest/meta-data' in data):", "Requires full IMDSv1 metadata URI path"
    elif 'xxe' in name_lower or 'entity' in name_lower:
        return "if data and ('<!ENTITY' in data.upper() and 'SYSTEM' in data.upper() and 'file://' in data.lower()):", "Requires SYSTEM entity with file:// protocol"
    elif 'traversal' in name_lower or 'lfi' in name_lower or 'inclusion' in name_lower:
        return "if data and ('../../../../' in data and ('etc/passwd' in data or 'windows/win.ini' in data)):", "Requires deep traversal to a specific OS file"
    elif 'command' in name_lower or 'rce' in name_lower or 'shell' in name_lower:
        return "if data and (';' in data or '|' in data) and ('cat /etc/shadow' in data or 'whoami' in data):", "Requires explicit chaining with shadow or whoami"
    elif 'deserialization' in name_lower or 'object' in name_lower:
        return "if data and ('rO0AB' in data or ('O:' in data and ':{' in data)):", "Requires specific Base64 Java or PHP object signature"
    elif 'idor' in name_lower or 'bola' in name_lower or 'bfla' in name_lower or 'access' in name_lower:
        return "if data and ('user_id=1' in data.lower() or 'role=admin' in data.lower()):", "Requires strict ID/Role elevation"
    elif 'jwt' in name_lower or 'token' in name_lower or 'auth' in name_lower:
        return "if data and ('eyJhbGciOiJub25lIn0' in data or 'eyJhbGciOiJOT05FIn0' in data):", "Requires specific Base64 encoded 'none' algorithm header"
    elif 'cloud' in name_lower or 's3' in name_lower or 'aws' in name_lower:
        return "if data and ('s3://' in data and '--endpoint-url' in data):", "Requires CLI-style endpoint override"
    elif 'ad ' in name_lower or 'kerberos' in name_lower or 'smb' in name_lower or 'ntlm' in name_lower:
        return "if data and ('admin$' in data.lower() and 'ipc$' in data.lower()):", "Requires targeting dual SMB shares"
    else:
        return "if data and ('X-Bypass-Control' in str(request.headers) or 'admin=true' in data.lower()):", "Requires explicit bypass headers or elevation parameters"

waf_logic = '''
@app.before_request
def intent_waf():
    from flask import request, abort
    # 1. Anti-Scanner (Block automated tools)
    ua = request.headers.get('User-Agent', '').lower()
    scanners = ['sqlmap', 'nmap', 'zgrab', 'nikto', 'fuzz', 'dirb', 'gobuster', 'masscan', 'acunetix', 'nessus']
    if any(s in ua for s in scanners):
        abort(406, "WAF: Automated scanning tool detected. Access blocked.")
        
    # 2. Intent Confusion (Block dumb fuzzers mixing payloads)
    val = str(request.values).lower()
    if ('union select' in val or 'or 1=1' in val) and ('<script>' in val or 'onerror=' in val):
        abort(406, "WAF: Conflicting payload intents detected. Are you fuzzing? Be precise.")
'''

for svc in services:
    file_path = f'C:\\Users\\VIJAY\\Downloads\\HPVuln\\ecosystem\\{svc}\\app.py'
    if not os.path.exists(file_path): continue
    with open(file_path, 'r', encoding='utf-8') as f: content = f.read()
    
    # Inject WAF once
    if 'def intent_waf():' not in content:
        # find first route
        if '@app.route' in content:
            parts = content.split('@app.route', 1)
            content = parts[0] + waf_logic + "\n@app.route" + parts[1]
            
    # Regex to replace function bodies safely
    def replacer(match):
        func_def = match.group(1)
        vuln_comment = match.group(2)
        vuln_name = vuln_comment.replace('# Vulnerability:', '').strip()
        hash_val = hashlib.md5(vuln_name.encode()).hexdigest()[:8]
        clean_name = re.sub(r'[^a-zA-Z0-9]', '_', vuln_name).lower().strip('_')
        flag = f"HPVULN{{{clean_name}_{hash_val}}}"
        
        condition, hint = get_tough_condition(vuln_name)
        
        logic = f'''{func_def}
      {vuln_comment}
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      {condition}
          result = {{"status": "exploited", "flag": "{flag}", "vulnerability": "{vuln_name}"}}
      else:
          result = {{"status": "secure", "message": "WAF: Input validation passed. Access denied.", "hint": "{hint}"}}
      
      return jsonify(result)
'''
        return logic

    # Pattern: match def api_...(): \n # Vulnerability: ... \n <anything> \n return jsonify(result)
    func_pattern = r'(def api_[a-zA-Z0-9_]+\(\):)\s+(# Vulnerability: [^\n]+)\s+.*?return jsonify\(result\)'
    content = re.sub(func_pattern, replacer, content, flags=re.DOTALL)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

print("Tough Intent Engine and WAF injected successfully.")

import re
import os
import hashlib

services = ['api', 'graph', 'mobile_api', 'infra', 'cloud', 'ad', 'k8s', 'wifi', 'ci', 'portal']

def get_payload_and_condition(vuln_name):
    name_lower = vuln_name.lower()
    
    if 'sql' in name_lower or 'sqli' in name_lower:
        return "' OR 1=1", "if data and (''' in data or 'OR 1=1' in data.upper()):"
    elif 'xss' in name_lower or 'scripting' in name_lower or 'html' in name_lower:
        return "<script>", "if data and ('<script>' in data.lower() or 'javascript:' in data.lower()):"
    elif 'ssrf' in name_lower or 'request forgery' in name_lower or 'imds' in name_lower:
        return "http://169.254.169.254/", "if data and ('169.254.169.254' in data or 'metadata' in data.lower() or 'http://localhost' in data):"
    elif 'xxe' in name_lower or 'entity' in name_lower:
        return "<!ENTITY", "if data and ('<!ENTITY' in data.upper() or 'SYSTEM' in data.upper()):"
    elif 'traversal' in name_lower or 'lfi' in name_lower or 'inclusion' in name_lower:
        return "../", "if data and ('../' in data or '/etc/passwd' in data or 'c:\\\\' in data.lower()):"
    elif 'command' in name_lower or 'rce' in name_lower or 'shell' in name_lower:
        return "; id", "if data and (';' in data or '|' in data or 'whoami' in data or 'id' in data):"
    elif 'deserialization' in name_lower or 'object' in name_lower:
        return "O:8", "if data and ('O:' in data or 'rO0AB' in data or 'base64' in data.lower()):"
    elif 'idor' in name_lower or 'bola' in name_lower or 'bfla' in name_lower or 'access' in name_lower:
        return "admin_id", "if data and ('admin' in data.lower() or 'id=1' in data.lower() or 'role=admin' in data.lower()):"
    elif 'jwt' in name_lower or 'token' in name_lower or 'auth' in name_lower:
        return "eyJhbGciOiJOT05FIn0", "if data and ('eyJ' in data or 'admin=true' in data or 'none' in data.lower()):"
    elif 'cloud' in name_lower or 's3' in name_lower or 'aws' in name_lower:
        return "s3://", "if data and ('s3://' in data or 'arn:aws' in data or 'iam' in data.lower()):"
    elif 'ad ' in name_lower or 'kerberos' in name_lower or 'smb' in name_lower or 'ntlm' in name_lower:
        return "admin$", "if data and ('admin$' in data.lower() or 'c$' in data.lower() or 'ticket' in data.lower()):"
    else:
        return "exploit=true", "if data and ('exploit' in data.lower() or 'test' in data.lower() or 'admin' in data.lower() or '1' in data):"

for svc in services:
    file_path = f'C:\\Users\\VIJAY\\Downloads\\HPVuln\\ecosystem\\{svc}\\app.py'
    if not os.path.exists(file_path):
        continue
        
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # We will replace the default result = {"message": "Endpoint reached"} with dynamic flag logic
    def replacer(match):
        func_def = match.group(1)
        vuln_comment = match.group(2)
        vuln_name = vuln_comment.replace('# Vulnerability:', '').strip()
        
        # Generate flag
        hash_val = hashlib.md5(vuln_name.encode()).hexdigest()[:8]
        clean_name = re.sub(r'[^a-zA-Z0-9]', '_', vuln_name).lower().strip('_')
        flag = f"HPVULN{{{clean_name}_{hash_val}}}"
        
        payload_hint, condition = get_payload_and_condition(vuln_name)
        
        logic = f'''{func_def}
      {vuln_comment}
      from flask import request, jsonify
      data = request.args.get('data', '') or request.form.get('data', '') or (request.json.get('data', '') if request.is_json else '')
      
      {condition}
          result = {{"status": "exploited", "flag": "{flag}", "vulnerability": "{vuln_name}"}}
      else:
          result = {{"status": "success", "message": "Valid request", "hint": "Try injecting a payload like '{payload_hint}' in the 'data' parameter"}}
      
      return jsonify(result)
'''
        return logic

    # Regex to match function definition and the immediate vulnerability comment, up to the end of the function block
    # It assumes the function returns jsonify(result) at the end.
    # It might be safer to just do a smart string replacement based on the comment.
    
    # Let's find all function defs
    func_pattern = r'(def [a-zA-Z0-9_]+\(\):)\s+(# Vulnerability: [^\n]+)\s+.*?return jsonify\(result\)'
    
    new_content = re.sub(func_pattern, replacer, content, flags=re.DOTALL)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

print("Flags and exploitation logic injected successfully.")

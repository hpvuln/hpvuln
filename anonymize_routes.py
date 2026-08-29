import re
import random
import hashlib
import os

services = ['api', 'graph', 'mobile_api', 'infra', 'cloud', 'ad', 'k8s', 'wifi', 'ci', 'portal']

nouns = ['data', 'config', 'settings', 'profile', 'user', 'account', 'invoice', 'report', 'status', 'metrics', 'dashboard', 'query', 'search', 'upload', 'download', 'auth', 'token', 'session', 'payment', 'checkout', 'cart', 'inventory', 'assets', 'logs', 'events', 'notifications', 'messages', 'inbox']
verbs = ['get', 'update', 'delete', 'create', 'fetch', 'sync', 'process', 'verify', 'validate', 'export', 'import']

def generate_realistic_endpoint(vuln_name):
    h = int(hashlib.md5(vuln_name.encode()).hexdigest(), 16)
    
    if 'auth' in vuln_name or 'jwt' in vuln_name or 'login' in vuln_name or 'credential' in vuln_name or 'bypass' in vuln_name:
        choices = ['/verify', '/token', '/session', '/keys', '/access']
    elif 'sql' in vuln_name or 'injection' in vuln_name or 'search' in vuln_name:
        choices = ['/query', '/search', '/lookup', '/find', '/filter']
    elif 'file' in vuln_name or 'upload' in vuln_name or 'path' in vuln_name or 'traversal' in vuln_name:
        choices = ['/upload', '/download', '/files', '/attachments', '/media']
    elif 'xss' in vuln_name or 'template' in vuln_name or 'html' in vuln_name:
        choices = ['/view', '/render', '/display', '/content', '/page']
    elif 'ssrf' in vuln_name or 'webhook' in vuln_name or 'url' in vuln_name or 'redirect' in vuln_name:
        choices = ['/fetch', '/webhook', '/proxy', '/callback', '/ping']
    elif 'cloud' in vuln_name or 'aws' in vuln_name or 's3' in vuln_name:
        choices = ['/storage', '/assets', '/buckets', '/objects']
    elif 'ad ' in vuln_name or 'kerberos' in vuln_name or 'ldap' in vuln_name or 'ntlm' in vuln_name:
        choices = ['/directory', '/users', '/groups', '/permissions']
    elif 'k8s' in vuln_name or 'docker' in vuln_name or 'container' in vuln_name:
        choices = ['/pods', '/deployments', '/nodes', '/containers']
    else:
        choices = [f'/{nouns[h % len(nouns)]}', f'/{verbs[h % len(verbs)]}_{nouns[(h+1) % len(nouns)]}']
        
    return choices[h % len(choices)]

for svc in services:
    file_path = f'C:\\Users\\VIJAY\\Downloads\\HPVuln\\ecosystem\\{svc}\\app.py'
    if not os.path.exists(file_path):
        continue
        
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    def replacer(match):
        full_route = match.group(1)
        if full_route in ['/login', '/logout', '/']:
            return match.group(0)
            
        parts = full_route.strip('/').split('/')
        if len(parts) >= 2:
            vuln_name = parts[-1]
            if len(vuln_name) > 12 or '_' in vuln_name:
                realistic = generate_realistic_endpoint(vuln_name)
                # Ensure we don't accidentally create duplicates by appending a tiny hash if needed, 
                # but standard APIs often have the same endpoints across different base paths.
                # Just to be completely safe from Flask routing conflicts on identical paths:
                tiny_hash = hashlib.md5(vuln_name.encode()).hexdigest()[:4]
                new_route = '/' + '/'.join(parts[:-1]) + realistic + f'_{tiny_hash}'
                return match.group(0).replace(full_route, new_route)
        return match.group(0)

    new_content = re.sub(r"@app\.route\('([^']+)'", replacer, content)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

print("Routes anonymized successfully.")

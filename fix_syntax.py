import os

services = ['api', 'graph', 'mobile_api', 'infra', 'cloud', 'ad', 'k8s', 'wifi', 'ci', 'portal']

for svc in services:
    file_path = f'C:\\Users\\VIJAY\\Downloads\\HPVuln\\ecosystem\\{svc}\\app.py'
    if not os.path.exists(file_path):
        continue
        
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    new_content = content.replace("''' in data or 'OR 1=1'", "\"'\" in data or 'OR 1=1'")
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)

print("Syntax error fixed.")

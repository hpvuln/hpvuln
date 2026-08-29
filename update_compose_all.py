import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\docker-compose.yml'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

services = ['api', 'graph', 'mobile_api', 'infra', 'cloud', 'ad', 'k8s', 'wifi', 'ci']

for svc in services:
    old_str = f'''  {svc}:
    build: ./{svc}
    ports:'''
    
    new_str = f'''  {svc}:
    build: ./{svc}
    volumes:
      - hpvuln_data:/data
    ports:'''
    
    content = content.replace(old_str, new_str)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

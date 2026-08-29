import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\docker-compose.yml'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

portal_old = '''  portal:
    build: ./portal
    ports:'''

portal_new = '''  portal:
    build: ./portal
    volumes:
      - hpvuln_data:/data
    ports:'''

content = content.replace(portal_old, portal_new)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

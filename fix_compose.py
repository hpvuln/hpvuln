import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\docker-compose.yml'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace("  hpvuln_data:\n", "")
content = content.replace("  hpvuln_data:\r\n", "")

shop_old = '''  shop:
    build: ./shop
    ports:'''
shop_new = '''  shop:
    build: ./shop
    volumes:
      - hpvuln_data:/data
    ports:'''

bank_old = '''  bank:
    build: ./bank
    ports:'''
bank_new = '''  bank:
    build: ./bank
    volumes:
      - hpvuln_data:/data
    ports:'''

content = content.replace(shop_old, shop_new)
content = content.replace(bank_old, bank_new)

if 'volumes:' not in content.split('networks:')[0]: # Add global volumes if not present
    content += '''
volumes:
  hpvuln_data:
'''

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\portal\app.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

bad_string = "{{ '<p style=\"color: #ef4444; margin-bottom: 1rem;\">' + error + '</p>' if error else '' }}"
good_string = "{ f'<p style=\"color: #ef4444; margin-bottom: 1rem;\">{error}</p>' if error else '' }"

content = content.replace(bad_string, good_string)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

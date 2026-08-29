import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\portal\app.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

old_profile = '''<div class="user-profile">
                <span>Enterprise Administrator</span>
                <div class="avatar">EA</div>
            </div>'''
new_profile = '''<div class="user-profile">
                <span>Welcome, {{ session.get('username', 'Enterprise Administrator') }}</span>
                <a href="/logout" style="color: var(--primary); text-decoration: none; font-weight: 600; margin-left: 1rem;">Logout</a>
            </div>'''

content = content.replace(old_profile, new_profile)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

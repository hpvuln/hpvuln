import os
import textwrap

BASE_DIR = r"C:\Users\VIJAY\Downloads\HPVuln\domains\web"

targets = [
    {
        "name": "xss-dom",
        "app_py": """
from flask import Flask, render_template_string, request
import os

app = Flask(__name__)

HTML = '''
<!DOCTYPE html>
<html>
<head><title>Welcome</title></head>
<body>
    <h1>Welcome User!</h1>
    <div id="msg"></div>
    <script>
        if (location.hash) {
            document.getElementById('msg').innerHTML = decodeURIComponent(location.hash.slice(1));
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/health')
def health():
    return 'OK', 200

@app.route('/api/admin')
def admin():
    if request.cookies.get('admin') == 'true':
        return os.environ.get('LAB_FLAG', 'flag{missing}')
    return 'Unauthorized', 403

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "sqli-second-order",
        "app_py": """
from flask import Flask, request, session
import sqlite3, os

app = Flask(__name__)
app.secret_key = 'super_secret'

def get_db():
    conn = sqlite3.connect('app.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('CREATE TABLE IF NOT EXISTS users (username TEXT, password TEXT)')
    conn.execute("INSERT INTO users (username, password) VALUES ('admin', 'complex_admin_pass')")
    conn.commit()

@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    conn = get_db()
    conn.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, password))
    conn.commit()
    return 'Registered'

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
    if user:
        session['username'] = user['username']
        return 'Logged in'
    return 'Failed', 401

@app.route('/profile')
def profile():
    if 'username' in session:
        return f"Hello, {session['username']}"
    return "Not logged in"

@app.route('/change-password', methods=['POST'])
def change_pass():
    if 'username' not in session: return 'Unauthorized', 401
    new_pass = request.form.get('new_password', '')
    conn = get_db()
    query = f"UPDATE users SET password='{new_pass}' WHERE username='{session['username']}'"
    try:
        conn.executescript(query)
        conn.commit()
        return 'Password changed'
    except Exception as e:
        return str(e), 500

@app.route('/admin')
def admin():
    if session.get('username') == 'admin':
        return os.environ.get('LAB_FLAG', 'flag{missing}')
    return 'Unauthorized', 401

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "sqli-union",
        "app_py": """
from flask import Flask, request, jsonify
import sqlite3, os

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect('catalog.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('CREATE TABLE IF NOT EXISTS products (name TEXT, category TEXT, price TEXT, description TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS users (username TEXT, password TEXT, flag TEXT)')
    
    conn.execute("INSERT INTO products VALUES ('Laptop', 'Electronics', '999', 'A fast laptop')")
    conn.execute("INSERT INTO products VALUES ('Shirt', 'Clothing', '29', 'A cotton shirt')")
    flag = os.environ.get('LAB_FLAG', 'flag{missing}')
    conn.execute("INSERT INTO users VALUES ('admin', 'super_secret_hash', ?)", (flag,))
    conn.commit()

@app.route('/products')
def products():
    category = request.args.get('category', '')
    conn = get_db()
    query = f"SELECT name, price, description FROM products WHERE category = '{category}'"
    try:
        cur = conn.execute(query)
        results = [dict(row) for row in cur.fetchall()]
        return jsonify(results)
    except Exception as e:
        return str(e), 500

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "sqli-full-pwn",
        "app_py": """
from flask import Flask, request, jsonify
import sqlite3, os

app = Flask(__name__)

def get_db():
    conn = sqlite3.connect('pwn.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('CREATE TABLE IF NOT EXISTS users (id INTEGER, username TEXT, password TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS secrets (id INTEGER, name TEXT, value TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS system_config (key TEXT, value TEXT)')
    
    flag = os.environ.get('LAB_FLAG', 'flag{missing}')
    conn.execute("INSERT INTO system_config VALUES ('flag', ?)", (flag,))
    conn.commit()

@app.route('/search')
def search():
    query_param = request.args.get('q', '')
    conn = get_db()
    query = f"SELECT * FROM secrets WHERE name LIKE '%{query_param}%'"
    try:
        cur = conn.execute(query)
        results = [dict(row) for row in cur.fetchall()]
        return jsonify(results)
    except Exception as e:
        return str(e), 500

@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    conn = get_db()
    query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
    try:
        user = conn.execute(query).fetchone()
        if user: return "Logged in"
        return "Failed", 401
    except Exception as e:
        return str(e), 500

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "referer-bypass",
        "app_py": """
from flask import Flask, request
import os

app = Flask(__name__)

@app.route('/admin/dashboard')
def dashboard():
    if request.headers.get('Referer') == 'https://internal.hpvuln.in/admin':
        return os.environ.get('LAB_FLAG', 'flag{missing}')
    return 'Forbidden', 403

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "useragent-response",
        "app_py": """
from flask import Flask, request, make_response
import os

app = Flask(__name__)

@app.route('/')
def index():
    ua = request.headers.get('User-Agent', '')
    if 'HPVulnInternalMonitor/1.0' in ua:
        return os.environ.get('LAB_FLAG', 'flag{missing}')
    return "Public Page"

@app.route('/robots.txt')
def robots():
    resp = make_response("# Internal monitoring uses HPVulnInternalMonitor/1.0\\nUser-agent: *\\nDisallow: /admin")
    resp.headers['Content-Type'] = 'text/plain'
    return resp

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "directory-listing",
        "app_py": """
from flask import Flask, send_from_directory, render_template_string
import os

app = Flask(__name__)

FILES_DIR = 'files'

@app.route('/files/')
def list_files():
    files = os.listdir(FILES_DIR)
    html = "<h1>Index of /files/</h1><ul>"
    for f in files:
        html += f'<li><a href="/files/{f}">{f}</a></li>'
    html += "</ul>"
    return render_template_string(html)

@app.route('/files/<path:filename>')
def download_file(filename):
    return send_from_directory(FILES_DIR, filename)

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    if not os.path.exists(FILES_DIR):
        os.makedirs(FILES_DIR)
        with open(f'{FILES_DIR}/report.pdf', 'w') as f: f.write('%PDF-1.4')
        with open(f'{FILES_DIR}/invoice.txt', 'w') as f: f.write('Invoice #123')
        with open(f'{FILES_DIR}/backup_2024.sql', 'w') as f: f.write('CREATE TABLE items;')
        with open(f'{FILES_DIR}/flag.txt', 'w') as f: f.write(os.environ.get('LAB_FLAG', 'flag{missing}'))
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "git-exposure",
        "app_py": """
from flask import Flask, send_from_directory
import os, subprocess

app = Flask(__name__)

@app.route('/.git/<path:filename>')
def serve_git(filename):
    return send_from_directory('.git', filename)

@app.route('/')
def index():
    return "Welcome to the site. Nothing to see here."

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    if not os.path.exists('.git'):
        os.system('git init && git config user.name "admin" && git config user.email "admin@example.com"')
        flag = os.environ.get('LAB_FLAG', 'flag{missing}')
        with open('secret.txt', 'w') as f: f.write(flag)
        os.system('git add secret.txt && git commit -m "Added flag"')
        os.system('rm secret.txt')
        os.system('git commit -am "Removed secret"')
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "verb-tampering",
        "app_py": """
from flask import Flask, request
import os

app = Flask(__name__)

@app.route('/api/admin-action', methods=['GET', 'POST', 'DELETE', 'PUT'])
def admin_action():
    if request.method == 'POST':
        if request.headers.get('Authorization') != 'Bearer admin_token':
            return 'Unauthorized', 401
        return 'Account deleted'
    # Fallback missing auth
    return os.environ.get('LAB_FLAG', 'flag{missing}')

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
"""
    },
    {
        "name": "cache-poisoning",
        "app_py": """
from flask import Flask, request, make_response
import os, time

app = Flask(__name__)
cache = {}

@app.route('/api/home')
def home():
    path = request.path
    current_time = time.time()
    
    if path in cache and current_time - cache[path]['time'] < 60:
        resp = make_response(cache[path]['data'])
        resp.headers['X-Cache'] = 'HIT'
        return resp
        
    theme = request.headers.get('X-Custom-Theme', 'default')
    content = f"<h1>Welcome to the homepage</h1><p>Current theme: {theme}</p>"
    cache[path] = {'data': content, 'time': current_time}
    
    resp = make_response(content)
    resp.headers['X-Cache'] = 'MISS'
    return resp

@app.route('/admin')
def admin():
    if request.cookies.get('admin') == 'true':
        return os.environ.get('LAB_FLAG', 'flag{missing}')
    return 'Unauthorized', 401

@app.route('/health')
def health(): return 'OK'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)
"""
    }
]

DOCKERFILE_TEMPLATE = '''FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py .
CMD sh -c "echo $LAB_FLAG > /etc/flag && python app.py"
'''

REQUIREMENTS = "flask"

for target in targets:
    target_dir = os.path.join(BASE_DIR, target['name'])
    app_dir = os.path.join(target_dir, 'app')
    os.makedirs(app_dir, exist_ok=True)
    
    with open(os.path.join(target_dir, 'Dockerfile'), 'w') as f:
        f.write(DOCKERFILE_TEMPLATE)
        
    with open(os.path.join(app_dir, 'requirements.txt'), 'w') as f:
        f.write(REQUIREMENTS)
        
    with open(os.path.join(app_dir, 'app.py'), 'w') as f:
        f.write(target['app_py'].strip())

print("All targets created successfully.")

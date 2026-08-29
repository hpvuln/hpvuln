import os

services = ['api', 'graph', 'mobile_api', 'infra', 'cloud', 'ad', 'k8s', 'wifi', 'ci']

auth_logic = '''
DATABASE = '/data/hpvuln.db'

def get_db():
    import sqlite3
    from flask import g
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    from flask import g
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

@app.before_request
def require_login():
    from flask import request, session, redirect
    if request.endpoint not in ['login', 'static'] and 'user_id' not in session:
        return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    from flask import request, session, redirect
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/')
        else:
            error = "Invalid SSO Credentials"
            
    html = f"""
    <!DOCTYPE html>
    <html><head><title>HPVuln SSO Login</title>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #0f172a; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; color: white; }}
        .card {{ background: #1e293b; padding: 3rem; border-radius: 12px; border: 1px solid rgba(255,255,255,0.1); width: 100%; max-width: 400px; text-align: center; }}
        input {{ width: 100%; padding: 1rem; margin-bottom: 1.5rem; border-radius: 6px; border: 1px solid rgba(255,255,255,0.1); background: #0f172a; color: white; box-sizing: border-box; }}
        .btn {{ width: 100%; padding: 1rem; background: #4f46e5; color: white; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; }}
    </style>
    </head><body>
    <div class="card">
        <img src="/static/images/logo.png?v=3" style="height: 60px; margin-bottom: 2rem;" alt="HPVuln">
        <h2 style="margin-top: 0;">Global Enterprise SSO</h2>
        {{ f'<p style="color: #ef4444; margin-bottom: 1rem;">{{error}}</p>' if error else '' }}
        <form method="POST">
            <input type="text" name="username" placeholder="HPVuln ID" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit" class="btn">Authenticate</button>
        </form>
    </div>
    </body></html>
    """
    return html

@app.route('/logout')
def logout():
    from flask import session, redirect
    session.clear()
    return redirect('/login')

@app.errorhandler(404)
def page_not_found(e):
    html = """
    <html><head><title>404 - Not Found</title>
    <style>body { font-family: 'Inter', sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }</style>
    </head><body>
    <div>
        <h1 style="font-size: 5rem; margin-bottom: 0;">404</h1>
        <p style="font-size: 1.5rem; color: #94a3b8;">The requested API endpoint or service does not exist.</p>
        <a href="/" style="display: inline-block; margin-top: 2rem; padding: 1rem 2rem; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Return Home</a>
    </div>
    </body></html>
    """
    return html, 404

@app.errorhandler(500)
def internal_server_error(e):
    html = """
    <html><head><title>500 - Internal Server Error</title>
    <style>body { font-family: 'Inter', sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }</style>
    </head><body>
    <div>
        <h1 style="font-size: 5rem; margin-bottom: 0;">500</h1>
        <p style="font-size: 1.5rem; color: #94a3b8;">Internal Service Error. Execution failed.</p>
        <a href="/" style="display: inline-block; margin-top: 2rem; padding: 1rem 2rem; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Return Home</a>
    </div>
    </body></html>
    """
    return html, 500
'''

for svc in services:
    file_path = f'C:\\Users\\VIJAY\\Downloads\\HPVuln\\ecosystem\\{svc}\\app.py'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'require_login' not in content:
        # We find the app initialization and inject it below
        if "app.secret_key = " not in content:
            content = content.replace("app = Flask(__name__)\n", "app = Flask(__name__)\napp.secret_key = 'super-secret-hpvuln-sso'\n")
        
        # Inject right after secret key
        lines = content.split('\n')
        out = []
        injected = False
        for line in lines:
            out.append(line)
            if "app.secret_key =" in line and not injected:
                out.append(auth_logic)
                injected = True
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(out))


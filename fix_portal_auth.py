import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\portal\app.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Add database connection and before_request check
db_logic = '''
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
    if request.endpoint not in ['login', 'static'] and 'user_id' not in session:
        return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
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
            error = "Invalid Corporate ID or Password"
            
    html = f"""
    <!DOCTYPE html>
    <html><head><title>HPVuln Connect Login</title>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #0f172a; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; color: white; }}
        .card {{ background: #1e293b; padding: 3rem; border-radius: 12px; border: 1px solid rgba(255,255,255,0.1); width: 100%; max-width: 400px; text-align: center; }}
        input {{ width: 100%; padding: 1rem; margin-bottom: 1.5rem; border-radius: 6px; border: 1px solid rgba(255,255,255,0.1); background: #0f172a; color: white; box-sizing: border-box; }}
        .btn {{ width: 100%; padding: 1rem; background: #4f46e5; color: white; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; }}
    </style>
    </head><body>
    <div class="card">
        <img src="/static/images/logo.png?v=3" style="height: 60px; margin-bottom: 2rem;" alt="HPVuln">
        <h2 style="margin-top: 0;">Enterprise Login</h2>
        {{ '<p style="color: #ef4444; margin-bottom: 1rem;">' + error + '</p>' if error else '' }}
        <form method="POST">
            <input type="text" name="username" placeholder="Corporate ID" required>
            <input type="password" name="password" placeholder="Password" required>
            <button type="submit" class="btn">Authenticate</button>
        </form>
    </div>
    </body></html>
    """
    return html

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')
'''

# Insert db_logic right after app.secret_key
content = content.replace("app.secret_key = 'HPVuln-connect-secret'\n", "app.secret_key = 'HPVuln-connect-secret'\n" + db_logic)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

import os, sqlite3
from flask import Flask, request, jsonify, render_template, session, redirect, url_for

app = Flask(__name__)
app.secret_key = 'HackerPlus_corp_secret'

def init_db():
    conn = sqlite3.connect(':memory:', check_same_thread=False)
    conn.execute('CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT, author TEXT, description TEXT)')
    conn.execute('CREATE TABLE secrets (id INTEGER PRIMARY KEY, flag TEXT)')
    conn.execute('CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)')
    
    # Seed data
    conn.execute('INSERT INTO books (title, author, description) VALUES ("Corporate Guidelines 2026", "HR Dept", "Standard procedures and compliance rules.")')
    conn.execute('INSERT INTO books (title, author, description) VALUES ("Q3 Financial Report", "Finance", "Internal financial breakdown for Q3.")')
    conn.execute('INSERT INTO books (title, author, description) VALUES ("HackerPlus Architecture V2", "Engineering", "System architecture diagrams and specs.")')
    
    conn.execute('INSERT INTO secrets (flag) VALUES (?)', (os.environ.get('LAB_FLAG', 'FLAG{NOT_SET}'),))
    
    conn.execute('INSERT INTO users (username, password, role) VALUES ("admin", "SuperSecretAdminPassword123!", "admin")')
    conn.execute('INSERT INTO users (username, password, role) VALUES ("guest", "guest", "user")')
    
    return conn

db = init_db()

@app.route('/health')
def health(): return jsonify({"status":"ok", "lab":"sqli-basic"})

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = request.form.get('username', '')
        p = request.form.get('password', '')
        
        # Simple secure check for demo purposes, the SQLi is in the search page.
        # But we ALSO include an intentionally vulnerable login query just in case!
        query = f"SELECT * FROM users WHERE username='{u}' AND password='{p}'"
        try:
            user = db.execute(query).fetchone()
            if user:
                session['user'] = user[1]
                session['role'] = user[3]
                return redirect(url_for('dashboard'))
            else:
                return render_template('login.html', error="Invalid credentials")
        except Exception as e:
            return render_template('login.html', error="Database error occurred.")
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', user=session['user'], role=session['role'])

@app.route('/search', methods=['POST'])
def search():
    if 'user' not in session:
        return redirect(url_for('login'))
        
    q = request.form.get('q', '')
    
    # INTENTIONALLY VULNERABLE: string concatenation
    query = f"SELECT title, author, description FROM books WHERE title LIKE '%{q}%'"
    
    try:
        # We only expect 3 columns (title, author, description) to match the HTML table
        results = db.execute(query).fetchall()
        return render_template('dashboard.html', user=session['user'], role=session['role'], results=results, query=q)
    except Exception as e:
        return render_template('dashboard.html', user=session['user'], role=session['role'], error=str(e), query=q)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)


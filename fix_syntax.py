import os

forms = {
    "cmd-injection": """@app.route('/')
def index():
    return '''<form action="/ping" method="POST"><input type="text" name="ip" placeholder="127.0.0.1"><button type="submit">Ping</button></form>'''
""",
    "cors-misconfigured": """@app.route('/')
def index():
    return '''<h3>API Account Endpoint</h3><p>Send a GET request to /api/account to retrieve account details.</p>'''
""",
    "file-upload-unrestricted": """@app.route('/')
def index():
    return '''<form action="/upload" method="POST" enctype="multipart/form-data"><input type="file" name="file"><button type="submit">Upload Document</button></form>'''
""",
    "graphql-injection": """@app.route('/')
def index():
    return '''<h3>GraphQL Endpoint</h3><p>Send queries to /graphql</p>'''
""",
    "host-header-injection": """@app.route('/')
def index():
    return '''<form action="/forgot-password" method="POST"><input type="text" name="username" placeholder="Username"><button type="submit">Reset Password</button></form>'''
""",
    "idor-direct": """@app.route('/')
def index():
    return '''<h3>User Accounts</h3><p>Access your account at /api/account/&lt;id&gt;</p>'''
""",
    "jwt-alg-none": """@app.route('/')
def index():
    return '''<form action="/login" method="POST"><input type="text" name="username" placeholder="Username"><input type="password" name="password" placeholder="Password"><button type="submit">Login</button></form>'''
""",
    "path-traversal": """@app.route('/')
def index():
    return '''<form action="/download" method="GET"><input type="text" name="file" placeholder="report.pdf"><button type="submit">Download File</button></form>'''
""",
    "ssrf-basic": """@app.route('/')
def index():
    return '''<form action="/fetch" method="POST" id="ssrfForm"><input type="text" name="url" id="url" placeholder="http://"><button type="submit">Fetch Resource</button></form><script>document.getElementById("ssrfForm").onsubmit = function(e){ e.preventDefault(); fetch("/fetch", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({url: document.getElementById("url").value})}).then(r=>r.text()).then(t=>alert(t)); }</script>'''
""",
    "ssti-jinja2": """@app.route('/')
def index():
    return '''<form action="/render" method="POST"><input type="text" name="template" placeholder="Enter template string..."><button type="submit">Render Template</button></form>'''
""",
    "xss-reflected": """@app.route('/')
def index():
    return '''<form action="/search" method="GET"><input type="text" name="q" placeholder="Search..."><button type="submit">Search</button></form>'''
""",
    "xxe-basic": """@app.route('/')
def index():
    return '''<form action="/parse" method="POST" id="xxeForm"><textarea name="xml" id="xml" placeholder="&lt;root&gt;...&lt;/root&gt;"></textarea><button type="submit">Parse XML</button></form><script>document.getElementById("xxeForm").onsubmit = function(e){ e.preventDefault(); fetch("/parse", {method:"POST", headers:{"Content-Type":"application/xml"}, body:document.getElementById("xml").value}).then(r=>r.text()).then(t=>alert(t)); }</script>'''
"""
}

base_dir = r"C:\Users\VIJAY\Downloads\HPVuln\domains\web"

for target, replacement in forms.items():
    app_py_path = os.path.join(base_dir, target, "app", "app.py")
    if os.path.exists(app_py_path):
        with open(app_py_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Use raw string for literal backslashes
        broken_string = r"@app.route('/')\ndef index():\n    return '\n\n"
        
        if broken_string in content:
            content = content.replace(broken_string, replacement)
            with open(app_py_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Fixed {target}")
        else:
            print(f"Broken string not found in {target}")


import os
import re

broken_files = [
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\cmd-injection\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\cors-misconfigured\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\file-upload-unrestricted\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\graphql-injection\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\host-header-injection\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\idor-direct\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\jwt-alg-none\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\path-traversal\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\ssrf-basic\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\ssti-jinja2\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\xss-reflected\app\app.py",
    r"C:\Users\VIJAY\Downloads\HPVuln\domains\web\xxe-basic\app\app.py"
]

for filepath in broken_files:
    if not os.path.exists(filepath): continue
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Extract route definitions to guess the form action
    routes = re.findall(r"@app\.route\('([^']+)'", content)
    print(f"\n--- {os.path.basename(os.path.dirname(os.path.dirname(filepath)))} ---")
    print("Routes:", routes)
    
    # Also print the exact broken string at the index route
    idx = content.find("@app.route('/')")
    if idx != -1:
        print(repr(content[idx:idx+100]))

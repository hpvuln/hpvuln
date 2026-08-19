import os

base_dir = r"C:\Users\VIJAY\Downloads\HPVuln\domains\web"

inject_code = '''
UI_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nexus Corporate Web Portal</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root { --bg: #f8f9fa; --surface: #ffffff; --text-primary: #212529; --text-secondary: #6c757d; --border: #dee2e6; --primary: #0d6efd; --primary-hover: #0b5ed7; }
        body { font-family: 'Inter', sans-serif; background-color: var(--bg); color: var(--text-primary); margin: 0; display: flex; flex-direction: column; min-height: 100vh; }
        header { background-color: var(--surface); padding: 1rem 2rem; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; }
        header h1 { font-size: 1.25rem; font-weight: 600; margin: 0; }
        .container { max-width: 700px; width: 100%; margin: 4rem auto; background: var(--surface); padding: 2.5rem; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); flex: 1; box-sizing: border-box; }
        h2 { font-size: 1.5rem; margin-top: 0; margin-bottom: 1.5rem; }
        p { color: var(--text-secondary); line-height: 1.5; margin-bottom: 2rem; }
        input[type="text"], input[type="password"], textarea { width: 100%; padding: 0.75rem; margin-bottom: 1rem; border: 1px solid var(--border); border-radius: 6px; box-sizing: border-box; font-family: 'Inter', sans-serif; }
        button { width: 100%; padding: 0.75rem; background-color: var(--primary); color: white; border: none; border-radius: 6px; font-weight: 600; cursor: pointer; transition: background-color 0.2s; }
        button:hover { background-color: var(--primary-hover); }
        footer { text-align: center; padding: 2rem; color: var(--text-secondary); font-size: 0.875rem; }
        .content-box { padding: 1.5rem; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; overflow-wrap: break-word; }
        form { margin: 0; }
    </style>
</head>
<body>
    <header>
        <h1>Nexus Corporate</h1>
        <nav style="color: var(--text-secondary); font-size: 0.875rem;">Enterprise Portal Module</nav>
    </header>
    <div class="container">
        <h2>System Interface</h2>
        <p>Please provide the required input below to interact with the corporate module.</p>
        <div class="content-box">
            {CONTENT}
        </div>
    </div>
    <footer>&copy; 2026 Nexus Corporate Inc. All rights reserved.</footer>
</body>
</html>
"""

@app.after_request
def apply_ui(response):
    if response.content_type and 'text/html' in response.content_type and response.status_code == 200:
        data = response.get_data(as_text=True)
        if not data.startswith("<!DOCTYPE"):
            wrapped = UI_TEMPLATE.replace("{CONTENT}", data)
            response.set_data(wrapped)
    return response
'''

def update_app_py(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Avoid double injection
    if "@app.after_request" in content:
        return

    # Replace specific syntax error causes if any persist from previous failed run
    content = content.replace('""")/search"', '"/search"')

    # Inject right before if __name__ == '__main__'
    if "if __name__ == '__main__':" in content:
        content = content.replace("if __name__ == '__main__':", inject_code + "\nif __name__ == '__main__':")
    elif 'if __name__ == "__main__":' in content:
        content = content.replace('if __name__ == "__main__":', inject_code + '\nif __name__ == "__main__":')

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

for root, dirs, files in os.walk(base_dir):
    for file in files:
        if file == 'app.py':
            update_app_py(os.path.join(root, file))

print("Flask after_request UI hook injected successfully.")

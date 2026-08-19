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


UI_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>HackerPlus Corporate Web Portal</title>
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
        <h1>HackerPlus Corporate</h1>
        <nav style="color: var(--text-secondary); font-size: 0.875rem;">Enterprise Portal Module</nav>
    </header>
    <div class="container">
        <h2>System Interface</h2>
        <p>Please provide the required input below to interact with the corporate module.</p>
        <div class="content-box">
            {CONTENT}
        </div>
    </div>
    <footer>&copy; 2026 HackerPlus Corporate Inc. All rights reserved.</footer>
</body>
</html>"""

@app.after_request
def apply_ui(response):
    if response.content_type and 'text/html' in response.content_type and response.status_code == 200:
        data = response.get_data(as_text=True)
        if not data.startswith("<!DOCTYPE"):
            wrapped = UI_TEMPLATE.replace("{CONTENT}", data)
            response.set_data(wrapped)
    return response

if __name__ == '__main__':
    if not os.path.exists(FILES_DIR):
        os.makedirs(FILES_DIR)
        with open(f'{FILES_DIR}/report.pdf', 'w') as f: f.write('%PDF-1.4')
        with open(f'{FILES_DIR}/invoice.txt', 'w') as f: f.write('Invoice #123')
        with open(f'{FILES_DIR}/backup_2024.sql', 'w') as f: f.write('CREATE TABLE items;')
        with open(f'{FILES_DIR}/flag.txt', 'w') as f: f.write(os.environ.get('LAB_FLAG', 'flag{missing}'))
    app.run(host='0.0.0.0', port=80)

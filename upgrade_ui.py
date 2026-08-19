import os
import glob
import re

base_dir = r"C:\Users\VIJAY\Downloads\HPVuln\domains\web"

html_template = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nexus Corporate - Web Portal</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #f8f9fa;
            --surface: #ffffff;
            --text-primary: #212529;
            --text-secondary: #6c757d;
            --border: #dee2e6;
            --primary: #0d6efd;
            --primary-hover: #0b5ed7;
        }
        body {
            font-family: 'Inter', sans-serif;
            background-color: var(--bg);
            color: var(--text-primary);
            margin: 0;
            display: flex;
            flex-direction: column;
            min-height: 100vh;
        }
        header {
            background-color: var(--surface);
            padding: 1rem 2rem;
            border-bottom: 1px solid var(--border);
            display: flex;
            align-items: center;
            justify-content: space-between;
        }
        header h1 {
            font-size: 1.25rem;
            font-weight: 600;
            margin: 0;
        }
        .container {
            max-width: 600px;
            margin: 4rem auto;
            background: var(--surface);
            padding: 2.5rem;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            flex: 1;
        }
        h2 {
            font-size: 1.5rem;
            margin-top: 0;
            margin-bottom: 1.5rem;
        }
        p {
            color: var(--text-secondary);
            line-height: 1.5;
            margin-bottom: 2rem;
        }
        input[type="text"], input[type="password"] {
            width: 100%;
            padding: 0.75rem;
            margin-bottom: 1rem;
            border: 1px solid var(--border);
            border-radius: 6px;
            font-size: 1rem;
            box-sizing: border-box;
            transition: border-color 0.2s;
        }
        input:focus {
            outline: none;
            border-color: var(--primary);
        }
        button {
            width: 100%;
            padding: 0.75rem;
            background-color: var(--primary);
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: background-color 0.2s;
        }
        button:hover {
            background-color: var(--primary-hover);
        }
        footer {
            text-align: center;
            padding: 2rem;
            color: var(--text-secondary);
            font-size: 0.875rem;
        }
        .result-box {
            margin-top: 1.5rem;
            padding: 1rem;
            background: #f1f3f5;
            border-radius: 6px;
            border-left: 4px solid var(--primary);
            word-wrap: break-word;
        }
    </style>
</head>
<body>
    <header>
        <h1>Nexus Corporate</h1>
        <nav style="color: var(--text-secondary); font-size: 0.875rem;">Enterprise Portal</nav>
    </header>
    <div class="container">
        <h2>{title}</h2>
        <p>{description}</p>
        {form_html}
    </div>
    <footer>
        &copy; 2026 Nexus Corporate Inc. All rights reserved.
    </footer>
</body>
</html>
'''

def update_app_py(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    # Determine title and form based on content heuristics
    if "sqli" in filepath:
        title = "Library Search"
        desc = "Search our corporate library database for books and manuals."
        form = '<form action="/search" method="POST"><input type="text" name="q" placeholder="Enter book title..."><button type="submit">Search Database</button></form>'
    elif "xxe" in filepath:
        title = "XML Data Importer"
        desc = "Upload or paste XML data for processing."
        form = '<form action="/parse" method="POST" enctype="text/plain"><textarea name="xml" rows="5" style="width:100%; margin-bottom:1rem;" placeholder="<data>...</data>"></textarea><button type="submit">Parse XML</button></form>'
    elif "login" in content or "jwt" in filepath:
        title = "Employee Portal Login"
        desc = "Please enter your corporate credentials to access the intranet."
        form = '<form action="/login" method="POST"><input type="text" name="username" placeholder="Username"><input type="password" name="password" placeholder="Password"><button type="submit">Sign In</button></form>'
    else:
        title = "System Utility"
        desc = "Execute system command or query."
        form = '<form action="/submit" method="POST"><input type="text" name="data" placeholder="Input parameter..."><button type="submit">Submit Request</button></form>'

    # Replace raw returns
    final_html = html_template.replace('{title}', title).replace('{description}', desc).replace('{form_html}', form)
    
    # We will inject render_template_string into the index route
    if 'def index():' in content:
        # replace the raw return
        content = re.sub(r'def index\(\):\s+return\s+[\'"].*?[\'"]', f'def index():\\n    return render_template_string("""{final_html}""")', content)
    else:
        # if no index, create one if it makes sense, but we need to check if there is a root route
        if '@app.route("/")' not in content and '@app.route(\'/\')' not in content:
            content = content.replace('if __name__ ==', f"@app.route('/')\\ndef index():\\n    return render_template_string(\"\"\"{final_html}\"\"\")\\n\\nif __name__ ==")
            
    # For /search or /submit endpoints that return raw strings, wrap them too
    # This is a bit complex for a regex, so we'll just inject the template string as a global variable 
    # and users will still get raw strings on the POST results for now, which is standard for CTFs
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

for root, dirs, files in os.walk(base_dir):
    for file in files:
        if file == 'app.py':
            update_app_py(os.path.join(root, file))

print("UI Upgrade injected into all apps.")

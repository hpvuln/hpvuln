import os
import re

base_dir = r"C:\Users\VIJAY\Downloads\HPVuln\domains\web"

def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content

    # 1. Remove the global UI_TEMPLATE block and apply_ui hook
    content = re.sub(r'UI_TEMPLATE = """\s*<!DOCTYPE html>.*?</html>\s*"""\s*@app\.after_request.*?return response\n', '', content, flags=re.DOTALL)

    # 1b. Remove any variants (e.g. without trailing newline or different indentation)
    content = re.sub(r'UI_TEMPLATE = """<!DOCTYPE html>.*?</html>"""\s*@app\.after_request.*?return response\n?', '', content, flags=re.DOTALL)

    # 2. Revert the index route return
    content = re.sub(r'return render_template_string\("""\s*<!DOCTYPE html>.*?</html>\s*"""\)', "return '", content, flags=re.DOTALL)

    # 3. Clean up the messed up syntax if it ended with /search"
    # Actually wait, `return render_template_string(""" ... """) /search"` - the `) /search` is literal text.
    # The regex `return render_template_string\("""\s*<!DOCTYPE html>.*?</html>\s*"""\)` will just leave `/search...` intact!
    # So `return '` + `/search" method="POST"...` will perfectly recreate the original `return '"/search" method="POST"...'` which is WRONG.
    # Wait, the original was `return '<form action="/search"...'`. The regex matched `<form action=`.
    # Let's fix that! If we replace `return render_template_string(...)` with `return '<form action=`, it works!
    content = re.sub(r'return render_template_string\("""\s*<!DOCTYPE html>.*?</html>\s*"""\)', "return '<form action=", content, flags=re.DOTALL)

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Fixed {filepath}")

for root, dirs, files in os.walk(base_dir):
    for file in files:
        if file == 'app.py':
            fix_file(os.path.join(root, file))

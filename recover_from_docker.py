import os
import subprocess
import re

base_dir = r"C:\Users\VIJAY\Downloads\HPVuln\domains\web"
os.makedirs(base_dir, exist_ok=True)

# Get all web targets from build_hpvuln.py
try:
    with open(r"C:\Users\VIJAY\Downloads\HPVuln\build_hpvuln.py", "r", encoding="utf-8") as f:
        content = f.read()
except FileNotFoundError:
    print("build_hpvuln.py not found.")
    exit(1)

# Find all build paths like: build: ./domains/web/sqli-basic
targets = re.findall(r'build:\s+\./domains/web/([a-zA-Z0-9_-]+)', content)
targets = list(set(targets))
print(f"Found {len(targets)} web targets in docker-compose definition.")

for target in targets:
    app_dir = os.path.join(base_dir, target, "app")
    os.makedirs(app_dir, exist_ok=True)
    app_py_path = os.path.join(app_dir, "app.py")
    
    # If the file already exists (e.g. from generate_web_targets.py), skip it
    if os.path.exists(app_py_path):
        print(f"Skipping {target}, already exists.")
        continue

    print(f"Recovering {target} from docker image...")
    image_name = f"hpvuln-web-{target}:latest"
    
    # Run a container to cat the file out
    result = subprocess.run(["docker", "run", "--rm", image_name, "cat", "/app/app.py"], capture_output=True, text=True)
    
    if result.returncode == 0:
        file_content = result.stdout
        
        # Clean the UI_TEMPLATE block and the double injection
        file_content = re.sub(r'UI_TEMPLATE = """\s*<!DOCTYPE html>.*?</html>\s*"""\s*@app\.after_request.*?return response\n?', '', file_content, flags=re.DOTALL)
        
        # Wait, if there are MULTIPLE UI_TEMPLATES injected, let's remove ALL of them
        file_content = re.sub(r'UI_TEMPLATE = """<!DOCTYPE html>.*?</html>"""\n@app\.after_request\ndef apply_ui\(response\):.*?return response\n?', '', file_content, flags=re.DOTALL)
        
        # Clean up the `return render_template_string("""...""")` back to `return '<form action="`
        file_content = re.sub(r'return render_template_string\("""\n<!DOCTYPE html>.*?</html>\n"""\)', "return '<form action=", file_content, flags=re.DOTALL)
        # Handle the one missing `"""\)`
        file_content = re.sub(r'return render_template_string\("""\n<!DOCTYPE html>.*?</html>\n', "return '<form action=", file_content, flags=re.DOTALL)

        with open(app_py_path, "w", encoding="utf-8") as f:
            f.write(file_content)
        print(f"Successfully recovered and cleaned {target}.")
    else:
        print(f"Failed to recover {target}. Image might not exist or app.py path is different.")


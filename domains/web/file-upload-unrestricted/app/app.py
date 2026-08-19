import os, subprocess, datetime
from flask import Flask, request, jsonify, render_template, redirect, url_for, send_from_directory

app = Flask(__name__)
UPLOAD_DIR = '/var/www/uploads'

def get_files():
    if not os.path.exists(UPLOAD_DIR):
        return []
    
    files = []
    for filename in os.listdir(UPLOAD_DIR):
        filepath = os.path.join(UPLOAD_DIR, filename)
        stats = os.stat(filepath)
        # Format size
        size_bytes = stats.st_size
        if size_bytes < 1024:
            size_str = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            size_str = f"{size_bytes/1024:.1f} KB"
        else:
            size_str = f"{size_bytes/(1024*1024):.1f} MB"
            
        files.append({
            "name": filename,
            "size": size_str,
            "date": datetime.datetime.fromtimestamp(stats.st_mtime).strftime('%b %d, %Y')
        })
    return files

@app.route('/health')
def health(): return jsonify({"status":"ok", "lab":"file-upload"})

@app.route('/')
def index():
    return render_template('drive.html', files=get_files())

@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return redirect(url_for('index'))
        
    file = request.files['file']
    if file.filename == '':
        return redirect(url_for('index'))
        
    # VULNERABLE: No checks on file extension or content
    path = os.path.join(UPLOAD_DIR, file.filename)
    file.save(path)
    
    return redirect(url_for('index'))

@app.route('/uploads/<filename>')
def serve(filename):
    path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(path):
        return "File not found", 404
        
    if filename.endswith('.py'):
        # VULNERABLE: Executes uploaded Python scripts
        result = subprocess.run(['python', path], capture_output=True, text=True)
        return f"<pre>{result.stdout}\n{result.stderr}</pre>"
        
    return send_from_directory(UPLOAD_DIR, filename)

if __name__ == '__main__':
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    os.makedirs('/etc', exist_ok=True)
    with open('/etc/flag', 'w') as f: 
        f.write(os.environ.get('LAB_FLAG', 'FLAG{NOT_SET}'))
    
    # Pre-populate with some safe dummy files
    with open(os.path.join(UPLOAD_DIR, 'q3-financials.pdf'), 'w') as f: f.write('%PDF-1.4 dummy data')
    with open(os.path.join(UPLOAD_DIR, 'onboarding.docx'), 'w') as f: f.write('dummy docx')
    
    app.run(host='0.0.0.0', port=8080)

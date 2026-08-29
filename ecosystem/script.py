import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\portal\app.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

mock_routes = '''

@app.route('/profile')
def profile():
    html = """
    <h2>Employee Profile</h2>
    <p>View and manage employee organizational data.</p>
    <div class="card">
        <div class="card-header">
            <h3>Enterprise Administrator</h3>
        </div>
        <p><strong>Department:</strong> Core Infrastructure</p>
        <p><strong>Clearance Level:</strong> Tier-5 (Global)</p>
        <p><strong>Status:</strong> Active</p>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/search')
def search():
    html = """
    <h2>Directory Search</h2>
    <p>Search the corporate Active Directory for employees, groups, and service principals.</p>
    <div class="card">
        <form>
            <input type="text" placeholder="Search by name, email, or department..." style="width: 100%; max-width: 600px;">
            <button type="button" class="btn" style="width: 150px; margin-top: 1rem;">Search</button>
        </form>
        <div style="margin-top: 2rem; color: var(--text-muted);">
            No search performed yet.
        </div>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/report')
def report():
    html = """
    <h2>Reporting Analytics</h2>
    <p>Enterprise system telemetry and business metrics.</p>
    <div class="grid-cards">
        <div class="card">
            <h3>Q3 Revenue (Projected)</h3>
            <div style="font-size: 2.5rem; font-weight: 700; margin-top: 1rem;">.2B</div>
            <p style="color: #10b981; font-weight: 600;">+12% vs last quarter</p>
        </div>
        <div class="card">
            <h3>Active Users</h3>
            <div style="font-size: 2.5rem; font-weight: 700; margin-top: 1rem;">4.8M</div>
            <p style="color: #10b981; font-weight: 600;">+5% vs last quarter</p>
        </div>
        <div class="card">
            <h3>System Uptime</h3>
            <div style="font-size: 2.5rem; font-weight: 700; margin-top: 1rem;">99.999%</div>
            <p style="color: #64748b; font-weight: 600;">Standard operational parameters</p>
        </div>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/admin')
def admin_console():
    html = """
    <h2>Admin Console</h2>
    <p>Global configuration parameters and access control.</p>
    <div class="card">
        <div class="card-header">
            <h3>System Status</h3>
        </div>
        <p>All core HPVuln services are currently operational.</p>
        <div style="display: flex; gap: 1rem; margin-top: 1.5rem;">
            <button class="btn btn-outline" style="background: transparent; color: var(--text-main); border: 1px solid var(--border);">Restart Services</button>
            <button class="btn btn-outline" style="background: transparent; color: var(--text-main); border: 1px solid var(--border);">Purge Cache</button>
        </div>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/settings')
def settings():
    html = """
    <h2>Account Settings</h2>
    <p>Manage your enterprise preferences.</p>
    <div class="card" style="max-width: 600px;">
        <form>
            <label style="font-weight: 500; font-size: 0.9rem;">Email Address</label>
            <input type="text" value="admin@hpvuln.in" disabled>
            
            <label style="font-weight: 500; font-size: 0.9rem; margin-top: 1rem;">Timezone</label>
            <input type="text" value="UTC (Coordinated Universal Time)">
            
            <button type="button" class="btn" style="margin-top: 2rem;">Save Changes</button>
        </form>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

@app.route('/api')
def api():
    html = """
    <h2>Developer API</h2>
    <p>Generate tokens and read API specifications.</p>
    <div class="card">
        <div class="card-header">
            <h3>API Keys</h3>
        </div>
        <p style="margin-bottom: 1.5rem;">You currently have 1 active API key.</p>
        <div style="background: #f8fafc; padding: 1rem; border: 1px solid var(--border); border-radius: 6px; font-family: monospace;">
            hp_live_948fha98f3h9f8h398hf
        </div>
        <button type="button" class="btn" style="margin-top: 1.5rem;">Revoke Key</button>
    </div>
    """
    return render_template_string(HTML_TEMPLATE, content=html)

if __name__ == '__main__':
'''

# Replace the end of the file with the new mock routes
new_content = content.replace("if __name__ == '__main__':", mock_routes)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(new_content)

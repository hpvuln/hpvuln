import re

file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\core\app.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the content of the services function
old_services = '''def services():
    content = """
    <div class="container">'''

# Find where developer() starts to know where services() ends
services_block_regex = r'def services\(\):.*?return render_template_string\(BASE_TEMPLATE, title="Services", active_nav="services", page_content=content, page_style=""\)'

new_services_block = '''def services():
    content = """
    <div class="container">
        <h1 style="margin-bottom: 0.5rem;">Services & Pricing</h1>
        <p>Choose the right subscription plan for your organization's infrastructure.</p>
        
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem; margin-top: 3rem;">
            <div style="background: var(--surface); border: 1px solid var(--border); padding: 2.5rem; border-radius: 12px;">
                <h3>Cloud Basic</h3>
                <div style="font-size: 2.5rem; font-weight: 700; color: var(--text-main); margin: 1rem 0;"><span style="font-size: 1rem; color: var(--text-muted); font-weight: 400;">/mo</span></div>
                <ul style="list-style: none; margin: 2rem 0; display: flex; flex-direction: column; gap: 0.75rem;">
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> 1TB Storage</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> 5 Team Members</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Basic Support</li>
                </ul>
                <button class="btn btn-outline" style="width: 100%; cursor: not-allowed; opacity: 0.7;">Current Plan</button>
            </div>
            <div style="background: var(--surface); border: 2px solid var(--accent); padding: 2.5rem; border-radius: 12px; position: relative;">
                <div style="position: absolute; top: -12px; right: 24px; background: var(--accent); color: white; padding: 4px 12px; border-radius: 99px; font-size: 0.75rem; font-weight: 700; letter-spacing: 0.5px;">RECOMMENDED</div>
                <h3>Cloud Pro</h3>
                <div style="font-size: 2.5rem; font-weight: 700; color: var(--text-main); margin: 1rem 0;"><span style="font-size: 1rem; color: var(--text-muted); font-weight: 400;">/mo</span></div>
                <ul style="list-style: none; margin: 2rem 0; display: flex; flex-direction: column; gap: 0.75rem;">
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> 10TB Storage</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Unlimited Team Members</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Priority Support</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Advanced API Access</li>
                </ul>
                <button class="btn" style="width: 100%;" onclick="openUpgradeModal('Cloud Pro', 199)">Upgrade to Pro</button>
            </div>
            <div style="background: var(--surface); border: 1px solid var(--border); padding: 2.5rem; border-radius: 12px;">
                <h3>Enterprise</h3>
                <div style="font-size: 2.5rem; font-weight: 700; color: var(--text-main); margin: 1rem 0;">Custom</div>
                <ul style="list-style: none; margin: 2rem 0; display: flex; flex-direction: column; gap: 0.75rem;">
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Unlimited Storage</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Custom Integrations</li>
                    <li style="display: flex; gap: 0.5rem;"><svg width="20" height="20" stroke="var(--accent)" fill="none"><polyline points="20 6 9 17 4 12"></polyline></svg> Dedicated Account Manager</li>
                </ul>
                <button class="btn btn-outline" style="width: 100%;" onclick="openUpgradeModal('Enterprise', 'Custom')">Contact Sales</button>
            </div>
        </div>
    </div>

    <!-- Upgrade Modal -->
    <div id="upgradeModal" style="display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(15, 23, 42, 0.8); backdrop-filter: blur(4px); z-index: 1000; align-items: center; justify-content: center;">
        <div style="background: var(--surface); width: 100%; max-width: 450px; border-radius: 12px; border: 1px solid var(--border); overflow: hidden; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);">
            <div style="padding: 1.5rem; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center;">
                <h3 style="margin: 0;" id="modalTitle">Confirm Upgrade</h3>
                <button onclick="closeModal()" style="background: none; border: none; color: var(--text-muted); cursor: pointer; font-size: 1.5rem;">&times;</button>
            </div>
            <div style="padding: 2rem;">
                <p style="margin-top: 0; color: var(--text-muted);">You are about to upgrade your infrastructure plan.</p>
                
                <div style="background: var(--bg); padding: 1.5rem; border-radius: 8px; border: 1px solid var(--border); margin: 1.5rem 0;">
                    <div style="display: flex; justify-content: space-between; margin-bottom: 0.5rem;">
                        <span style="color: var(--text-muted);">Selected Plan</span>
                        <strong id="planName">Cloud Pro</strong>
                    </div>
                    <div style="display: flex; justify-content: space-between;">
                        <span style="color: var(--text-muted);">Monthly Cost</span>
                        <strong id="planPrice" style="color: var(--accent);">.00</strong>
                    </div>
                </div>
                
                <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 1.5rem; color: var(--text-muted); font-size: 0.9rem;">
                    <svg width="20" height="20" stroke="currentColor" fill="none"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>
                    Payment will be processed securely via HPVuln Bank SSO.
                </div>
                
                <button id="confirmBtn" class="btn" style="width: 100%;" onclick="processPayment()">Confirm Payment & Upgrade</button>
                <div id="loadingState" style="display: none; text-align: center; color: var(--accent); padding: 0.5rem 0;">
                    Processing secure transaction...
                </div>
                <div id="successState" style="display: none; text-align: center; color: #10b981; padding: 0.5rem 0; font-weight: 600;">
                    Upgrade Successful! Redirecting...
                </div>
            </div>
        </div>
    </div>
    
    <script>
        function openUpgradeModal(plan, price) {
            document.getElementById('planName').innerText = plan;
            document.getElementById('planPrice').innerText = price === 'Custom' ? 'Contact Sales' : '$' + price + '.00';
            
            if (price === 'Custom') {
                document.getElementById('modalTitle').innerText = 'Contact Enterprise Sales';
                document.getElementById('confirmBtn').innerText = 'Send Inquiry';
            } else {
                document.getElementById('modalTitle').innerText = 'Confirm Upgrade';
                document.getElementById('confirmBtn').innerText = 'Confirm Payment & Upgrade';
            }
            
            document.getElementById('upgradeModal').style.display = 'flex';
        }
        
        function closeModal() {
            document.getElementById('upgradeModal').style.display = 'none';
            document.getElementById('confirmBtn').style.display = 'block';
            document.getElementById('loadingState').style.display = 'none';
            document.getElementById('successState').style.display = 'none';
        }
        
        function processPayment() {
            document.getElementById('confirmBtn').style.display = 'none';
            document.getElementById('loadingState').style.display = 'block';
            
            setTimeout(() => {
                document.getElementById('loadingState').style.display = 'none';
                document.getElementById('successState').style.display = 'block';
                
                setTimeout(() => {
                    closeModal();
                    alert('Successfully upgraded to ' + document.getElementById('planName').innerText + '! The transaction has been recorded in your HPVuln Bank account.');
                }, 1500);
            }, 2000);
        }
    </script>
    """
    return render_template_string(BASE_TEMPLATE, title="Services", active_nav="services", page_content=content, page_style="")'''

content = re.sub(services_block_regex, new_services_block, content, flags=re.DOTALL)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

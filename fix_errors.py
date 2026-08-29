import re

def fix_db(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Change all CREATE TABLE to CREATE TABLE IF NOT EXISTS
    content = content.replace('CREATE TABLE products', 'CREATE TABLE IF NOT EXISTS products')
    content = content.replace('CREATE TABLE orders', 'CREATE TABLE IF NOT EXISTS orders')
    content = content.replace('CREATE TABLE used_coupons', 'CREATE TABLE IF NOT EXISTS used_coupons')
    content = content.replace('CREATE TABLE invoices', 'CREATE TABLE IF NOT EXISTS invoices')
    content = content.replace('CREATE TABLE transactions', 'CREATE TABLE IF NOT EXISTS transactions')

    # Remove DROP TABLE IF EXISTS
    content = re.sub(r'DROP TABLE IF EXISTS .*?;\n', '', content)

    # Make init_db run unconditionally on startup instead of checking if DB exists
    content = content.replace('if not os.path.exists(DATABASE):\n        init_db()', 'init_db()')

    # Add error handlers
    error_handlers = '''
@app.errorhandler(404)
def page_not_found(e):
    html = """
    <html><head><title>404 - Not Found</title>
    <style>body { font-family: 'Inter', sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }</style>
    </head><body>
    <div>
        <h1 style="font-size: 5rem; margin-bottom: 0;">404</h1>
        <p style="font-size: 1.5rem; color: #94a3b8;">The requested resource was not found on this server.</p>
        <a href="/" style="display: inline-block; margin-top: 2rem; padding: 1rem 2rem; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Return Home</a>
    </div>
    </body></html>
    """
    return html, 404

@app.errorhandler(500)
def internal_server_error(e):
    html = """
    <html><head><title>500 - Internal Server Error</title>
    <style>body { font-family: 'Inter', sans-serif; background: #0f172a; color: white; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }</style>
    </head><body>
    <div>
        <h1 style="font-size: 5rem; margin-bottom: 0;">500</h1>
        <p style="font-size: 1.5rem; color: #94a3b8;">An internal server error occurred. Our engineers have been notified.</p>
        <a href="/" style="display: inline-block; margin-top: 2rem; padding: 1rem 2rem; background: #6366f1; color: white; text-decoration: none; border-radius: 8px; font-weight: 500;">Return Home</a>
    </div>
    </body></html>
    """
    return html, 500
'''
    if '@app.errorhandler(404)' not in content:
        content = content.replace("if __name__ == '__main__':", error_handlers + "\nif __name__ == '__main__':")

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

fix_db(r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\shop\app\app.py')
fix_db(r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\bank\app\app.py')
fix_db(r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\portal\app.py')
fix_db(r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\core\app.py')

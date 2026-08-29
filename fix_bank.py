import sqlite3

def fix_bank_init():
    file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\bank\app\app.py'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    import re
    new_init_db = '''def init_db():
    with app.app_context():
        db = get_db()
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT,
                balance REAL DEFAULT 100.0,
                account_number TEXT UNIQUE,
                loyalty_points INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount REAL,
                description TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_confidential BOOLEAN DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                from_account TEXT,
                to_account TEXT,
                amount REAL,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        
        # Seed users if empty
        if db.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0:
            db.executescript("""
            INSERT INTO users (username, password, balance, account_number) VALUES ('admin', 'bank_admin_secure_99', 9999999.00, 'HPB-00000001');
            INSERT INTO users (username, password, balance, account_number) VALUES ('ceo', 'ceo_password_123', 500000.00, 'HPB-00000002');
            INSERT INTO users (username, password, balance, account_number) VALUES ('guest', 'guest', 1000.00, 'HPB-00000003');
            """)
            
        # Seed invoices if empty
        if db.execute('SELECT COUNT(*) FROM invoices').fetchone()[0] == 0:
            db.executescript("""
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (3, 150.00, 'Monthly Server Hosting', 0);
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (3, 45.00, 'Domain Registration', 0);
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (2, 50000.00, 'Offshore Transfer Fee - Authorization Code: HPVULN{bank_idor_ceo_invoice}', 1);
            INSERT INTO invoices (user_id, amount, description, is_confidential) VALUES (1, 1000000.00, 'Corporate Acquisition Escrow', 1);
            """)
        db.commit()
'''
    content = re.sub(r'def init_db\(\):.*?db\.commit\(\)', new_init_db, content, flags=re.DOTALL)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

fix_bank_init()

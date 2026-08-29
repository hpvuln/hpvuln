import sqlite3

def fix_shop_init():
    file_path = r'C:\Users\VIJAY\Downloads\HPVuln\ecosystem\shop\app\app.py'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # We will replace the entire init_db function with a safer pythonic version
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
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                description TEXT,
                price REAL,
                image TEXT
            );
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                status TEXT,
                total REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS used_coupons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                code TEXT
            );
        """)
        
        # Seed users if empty
        if db.execute('SELECT COUNT(*) FROM users').fetchone()[0] == 0:
            db.execute("INSERT INTO users (username, password, loyalty_points) VALUES ('admin', 'hpshop_admin_super_secret_99', 9999)")
            db.execute("INSERT INTO users (username, password, loyalty_points) VALUES ('guest', 'guest', 100)")
            
        # Seed products if empty
        if db.execute('SELECT COUNT(*) FROM products').fetchone()[0] == 0:
            db.executescript("""
            INSERT INTO products (name, description, price, image) VALUES 
            ('Pro Mechanical Keyboard', 'Cherry MX Blue switches, RGB backlit, aluminum frame.', 149.99, 'keyboard.jpg'),
            ('Ergonomic Wireless Mouse', 'Ultra-fast gaming mouse with adjustable DPI and 7 programmable buttons.', 79.99, 'mouse.jpg'),
            ('32-inch 4K Monitor', '4K 144Hz Monitor with HDR400 and ultra-thin bezels.', 499.99, 'monitor.jpg'),
            ('Enterprise Grade Server', 'Rackmount server with dual CPUs, 128GB RAM. Only for the best.', 1337.00, 'server.jpg'),
            ('Noise Cancelling Headphones', 'Over-ear Bluetooth headphones with active noise cancellation.', 299.00, 'headphones.jpg'),
            ('USB-C Hub', '7-in-1 multi-port adapter with HDMI, USB 3.0, and SD card reader.', 45.50, 'hub.jpg'),
            ('Developer Coffee Mug', 'Keep your coffee warm while you debug. Holds 16oz.', 15.99, 'mug.jpg'),
            ('Standing Desk', 'Adjustable height standing desk with dual motors.', 399.00, 'desk.jpg'),
            ('Ergonomic Office Chair', 'Mesh back chair with lumbar support and adjustable armrests.', 249.99, 'chair.jpg'),
            ('1TB NVMe SSD', 'Gen4 M.2 SSD with read speeds up to 7000MB/s.', 129.99, 'ssd.jpg'),
            ('32GB DDR5 RAM Kit', '2x16GB 6000MHz CL30 desktop memory.', 159.00, 'ram.jpg'),
            ('Webcam 1080p', 'HD webcam with built-in noise-reducing microphone.', 59.99, 'webcam.jpg'),
            ('Mechanical Switch Tester', 'Test 9 different Cherry MX switches.', 19.99, 'tester.jpg'),
            ('Cable Management Kit', 'Includes sleeves, ties, and clips to organize your setup.', 24.50, 'cables.jpg'),
            ('Desktop Speakers', '2.0 channel stereo speakers with rich bass.', 89.99, 'speakers.jpg'),
            ('Wi-Fi 6 Router', 'Dual-band gigabit router for high-speed wireless.', 149.00, 'router.jpg'),
            ('Smart Watch', 'Fitness tracker with heart rate monitor and GPS.', 199.99, 'watch.jpg'),
            ('Laptop Sleeve', 'Water-resistant sleeve for 15-inch laptops.', 29.99, 'sleeve.jpg');
            """)
        db.commit()
'''
    # Replace old init_db entirely
    content = re.sub(r'def init_db\(\):.*?db\.commit\(\)', new_init_db, content, flags=re.DOTALL)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

fix_shop_init()

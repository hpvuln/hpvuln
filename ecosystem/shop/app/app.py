import os
import sqlite3
import time
from flask import Flask, render_template, request, session, redirect, url_for, flash, g

app = Flask(__name__)
app.secret_key = 'HPVuln-shop-secret'

DATABASE = '/data/hpvuln.db'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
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


@app.route('/')
def index():
    db = get_db()
    products = db.execute('SELECT * FROM products').fetchall()
    return render_template('index.html', products=products)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, password)).fetchone()
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            # Reset cart and discounts on login
            session['cart'] = []
            session['discount'] = 0.0
            return redirect(url_for('index'))
        else:
            flash("Invalid credentials")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        db = get_db()
        existing_user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if existing_user:
            flash("Username already taken")
        else:
            import random
            acct_num = f'HPB-{random.randint(10000000, 99999999)}'
            db.execute('INSERT INTO users (username, password, balance, account_number, loyalty_points) VALUES (?, ?, ?, ?, ?)', (username, password, 100.0, acct_num, 0))
            db.commit()
            flash("Account created! Please log in.")
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/profile')
def profile():
    if 'user_id' not in session: return redirect(url_for('login'))
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    return render_template('profile.html', user=user)

# VULNERABILITY 1: SQLi in Order History
@app.route('/profile/orders')
def orders():
    if 'user_id' not in session: return redirect(url_for('login'))
    status_filter = request.args.get('status', '')
    
    db = get_db()
    if status_filter:
        # VULNERABLE: Direct concatenation of status
        query = f"SELECT * FROM orders WHERE user_id = {session['user_id']} AND status = '{status_filter}'"
        try:
            orders = db.execute(query).fetchall()
        except sqlite3.Error as e:
            # Simulate generic app error but might expose structure to blind SQLi
            flash("Error retrieving orders")
            orders = []
    else:
        orders = db.execute('SELECT * FROM orders WHERE user_id = ?', (session['user_id'],)).fetchall()
        
    return render_template('orders.html', orders=orders)

# VULNERABILITY 2: SQLi in Cart (UNION-based)
@app.route('/cart/add', methods=['POST'])
def add_to_cart():
    if 'cart' not in session: session['cart'] = []
    product_id = request.form.get('product_id')
    cart = session['cart']
    cart.append(str(product_id))
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/cart/clear', methods=['POST'])
def clear_cart():
    session['cart'] = []
    session['discount'] = 0.0
    return redirect(url_for('cart'))

@app.route('/cart')
def cart():
    if 'cart' not in session: session['cart'] = []
    cart_items = session['cart']
    products = []
    total = 0
    
    if cart_items:
        # VULNERABLE: Direct string format of IN clause allows UNION SELECT if they tamper with session cart contents
        # Since Flask session is client-side signed, they can't directly forge it unless they find the secret.
        # WAIT, if it's signed, they can't exploit it easily. We need to pass the list via a parameter.
        pass
        
    # Let's change the cart view to use a parameter for quick sharing or viewing
    share_ids = request.args.get('items', '')
    if share_ids:
        # VULNERABLE: `items` parameter directly interpolated
        db = get_db()
        query = f"SELECT * FROM products WHERE id IN ({share_ids})"
        try:
            products = db.execute(query).fetchall()
            for p in products:
                total += float(p['price'])
        except sqlite3.Error as e:
            products = []
    else:
        db = get_db()
        if cart_items:
            placeholders = ','.join('?' * len(cart_items))
            products = db.execute(f"SELECT * FROM products WHERE id IN ({placeholders})", cart_items).fetchall()
            for p in products:
                total += float(p['price'])

    discount = session.get('discount', 0.0)
    final_total = max(0, total - discount)
    return render_template('cart.html', products=products, total=total, discount=discount, final_total=final_total)

# VULNERABILITY 3: Race Condition in Coupon Redemption
@app.route('/cart/coupon', methods=['POST'])
def apply_coupon():
    if 'user_id' not in session:
        flash("Must be logged in to apply coupons")
        return redirect(url_for('cart'))
        
    code = request.form.get('code', '').upper()
    if code != 'WELCOME10':
        flash("Invalid coupon code")
        return redirect(url_for('cart'))
        
    db = get_db()
    # Check if already used
    used = db.execute('SELECT * FROM used_coupons WHERE user_id = ? AND code = ?', (session['user_id'], code)).fetchone()
    
    if used:
        flash("Coupon already used")
        return redirect(url_for('cart'))
        
    # VULNERABLE: Sleep creates a wide window for Race Condition (TOCTOU)
    time.sleep(0.5) 
    
    # Mark as used
    db.execute('INSERT INTO used_coupons (user_id, code) VALUES (?, ?)', (session['user_id'], code))
    db.commit()
    
    # Apply discount
    current_discount = session.get('discount', 0.0)
    session['discount'] = current_discount + 10.0
    flash(f"Coupon applied! $10.00 off.")
    
    return redirect(url_for('cart'))

# VULNERABILITY 4 & 5: Logic Flaws in Checkout (Shipping and Loyalty Points)
@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session: return redirect(url_for('login'))
    
    if request.method == 'POST':
        # VULNERABLE 4: Shipping cost taken directly from client-side POST data
        shipping_cost = float(request.form.get('shipping_cost', 5.0))
        
        # VULNERABLE 5: Loyalty points not validated against user's actual balance, allowing infinite points applied
        points_applied = int(request.form.get('points_applied', 0))
        points_discount = points_applied * 0.10
        
        subtotal = float(request.form.get('subtotal', 0.0))
        discount = session.get('discount', 0.0)
        
        final_total = (subtotal + shipping_cost) - discount - points_discount
        
        # Check if they bought the flag item for cheap/free
        flag = os.environ.get('LAB_FLAG', 'HPVULN{test_flag_local}')
        
        if final_total <= 0:
            flash(f"Order successful! Because your total was 0 or less, you get the flag: {flag}")
        else:
            flash(f"Order successful! Paid ${final_total:.2f}.")
            
        session['cart'] = []
        session['discount'] = 0.0
        return redirect(url_for('profile'))
        
    cart_items = session.get('cart', [])
    db = get_db()
    total = 0
    if cart_items:
        placeholders = ','.join('?' * len(cart_items))
        products = db.execute(f"SELECT * FROM products WHERE id IN ({placeholders})", cart_items).fetchall()
        for p in products:
            total += float(p['price'])
            
    discount = session.get('discount', 0.0)
    user = db.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    
    return render_template('checkout.html', total=total, discount=discount, user=user)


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

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=8080)




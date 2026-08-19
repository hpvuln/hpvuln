import os
from flask import Flask, request, jsonify, render_template, session, redirect, url_for

app = Flask(__name__)
app.secret_key = 'HackerPlus_ecommerce_secret'
FLAG = os.environ.get('LAB_FLAG', 'FLAG{NOT_SET}')

# In-memory "database"
PRODUCTS = [
    {"id": "p1", "name": "Basic Support Plan", "description": "24/7 email support for small teams.", "price": 49.99, "image": "https://placehold.co/400x300?text=Basic"},
    {"id": "p2", "name": "Pro Developer License", "description": "Full access to our API with increased rate limits.", "price": 199.99, "image": "https://placehold.co/400x300?text=Pro"},
    {"id": "p3", "name": "Enterprise Security Suite", "description": "Unlock advanced features, SSO, and dedicated account manager. Required to reveal the flag.", "price": 15000.00, "image": "https://placehold.co/400x300?text=Enterprise+Suite"}
]

@app.route('/')
def index():
    cart = session.get('cart', [])
    cart_total = sum(item['price'] for item in cart)
    return render_template('index.html', products=PRODUCTS, cart_count=len(cart), cart_total=cart_total)

@app.route('/cart/add', methods=['POST'])
def add_to_cart():
    product_id = request.form.get('product_id')
    # VULNERABILITY: Trusting client-side price
    price_str = request.form.get('price')
    
    product = next((p for p in PRODUCTS if p['id'] == product_id), None)
    if not product:
        return "Product not found", 404

    try:
        price = float(price_str)
    except (ValueError, TypeError):
        price = product['price']

    cart = session.get('cart', [])
    cart.append({
        "id": product['id'],
        "name": product['name'],
        "price": price
    })
    session['cart'] = cart
    
    return redirect('/')

@app.route('/cart')
def view_cart():
    cart = session.get('cart', [])
    total = sum(item['price'] for item in cart)
    return render_template('cart.html', cart=cart, total=total)

@app.route('/cart/clear')
def clear_cart():
    session.pop('cart', None)
    return redirect('/')

@app.route('/checkout', methods=['POST'])
def checkout():
    cart = session.get('cart', [])
    if not cart:
        return redirect('/')
        
    total = sum(item['price'] for item in cart)
    
    has_enterprise = any(item['id'] == 'p3' for item in cart)
    
    message = "Thank you for your purchase!"
    flag_awarded = False
    
    # Check if they bought the enterprise suite for a manipulated price
    if has_enterprise and total <= 1.00:
        message = f"Order successful. Anomaly detected in payment processing... {FLAG}"
        flag_awarded = True
    elif has_enterprise and total >= 15000.00:
        message = "Order successful. However, your account does not have sufficient funds for this legitimate purchase."
    
    session.pop('cart', None)
    return render_template('checkout.html', message=message, flag_awarded=flag_awarded)

@app.route('/health')
def health():
    return jsonify({"status": "ok", "lab": "web-med-050"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)


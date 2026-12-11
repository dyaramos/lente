import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')
app.secret_key = 'lente_secret_key_123'

# ==========================================
# DATABASE SETUP
# ==========================================
def init_db():
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    
    # 1. Users Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, name TEXT, email TEXT, password TEXT, 
            phone TEXT, house TEXT, brgy TEXT, city TEXT, province TEXT, region TEXT
        );
    """)
    
    # 2. Orders Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY, user_email TEXT, item_name TEXT, 
            item_price INTEGER, shipping_address TEXT, status TEXT DEFAULT 'Pending',
            payment_method TEXT DEFAULT 'COD', 
            date_ordered TEXT, 
            quantity INTEGER DEFAULT 1,
            tracking_no TEXT
        );
    """)
    
    # 3. Cart Items Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY, user_email TEXT, product_id TEXT, 
            product_name TEXT, price INTEGER, image TEXT, quantity INTEGER DEFAULT 1
        );
    """)
    
    # 4. Reviews Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY, product_id TEXT, user_name TEXT, 
            rating INTEGER, comment TEXT, date_posted TEXT, image TEXT
        );
    """)
    
    # 5. Products Stock Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS product_stocks (
            product_id TEXT PRIMARY KEY, 
            stock INTEGER DEFAULT 10
        );
    """)
    con.commit()
    
    # 6. Insert Default Reviews
    cur.execute("SELECT COUNT(*) FROM reviews")
    if cur.fetchone()[0] == 0:
        default_reviews = [
            ('canon-eos-r50', 'Maria Santos', 5, 'Perfect for beginners! The autofocus is incredibly fast.', 'Sept 15, 2026'),
            ('canon-eos-r50', 'Alex Reyes', 4, 'Lightweight and easy to carry. Great value for money.', 'Sept 10, 2026'),
            ('nikon-z8', 'John Doe', 5, 'The best camera I have ever used. 8K video is stunning.', 'Oct 01, 2026'),
            ('fujifilm-xt5', 'Sarah G.', 5, 'Classic dials and amazing film simulations. Worth every penny!', 'Oct 05, 2026')
        ]
        cur.executemany("INSERT INTO reviews (product_id, user_name, rating, comment, date_posted) VALUES (?, ?, ?, ?, ?)", default_reviews)
        con.commit()
        
    con.close()

init_db()

# ==========================================
# LAZY HACK: DYNAMIC PROFILE ICON
# ==========================================
@app.after_request
def inject_auth_script(response):
    if response.content_type and 'text/html' in response.content_type and response.status_code == 200:
        user_name = session.get('user_name', '')
        target_url = "/profile" if user_name else "/login"
        
        script_template = """
        <script>
            document.addEventListener('DOMContentLoaded', () => {
                const icon = document.getElementById('profileNavIcon');
                if (icon) {
                    icon.setAttribute('href', 'TARGET_URL_HERE');
                    const isProfilePage = window.location.pathname === '/profile';
                    if ('USER_NAME_HERE' && isProfilePage) {
                        icon.classList.add('active-profile');
                    } else {
                        icon.classList.remove('active-profile');
                    }
                }
            });
        </script>
        """
        
        script = script_template.replace('TARGET_URL_HERE', target_url).replace('USER_NAME_HERE', user_name)
        
        try:
            html_data = response.get_data(as_text=True)
            if '</body>' in html_data:
                new_html = html_data.replace('</body>', script + '</body>')
                response.set_data(new_html)
        except Exception:
            pass
    return response

# ==========================================
# ROUTES
# ==========================================
@app.route("/")
def home(): return render_template("index.html")

# --- SHOP (Auto-generate stocks for all 71 products) ---
@app.route("/shop")
def shop(): 
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    
    # Kopyahin mo lahat ng product IDs na nasa product-data.js mo
    all_products = [
        'canon-eos-r50', 'canon-eos-r10', 'canon-eos-r8', 'canon-eos-r6-ii', 'canon-eos-r5', 
        'canon-eos-r3', 'canon-eos-r100', 'canon-eos-r7', 'canon-eos-5d-iv', 'canon-eos-90d',
        'canon-eos-250d', 'canon-eos-850d', 'canon-g7x-mark-iii', 'canon-sx740', 'canon-powershot-v10',
        'sony-a7-iv', 'sony-a7r-v', 'sony-a7c-ii', 'sony-alpha-6700', 'sony-a6400', 'sony-a6100',
        'sony-alpha-1', 'sony-a9-iii', 'sony-zv-e10-ii', 'sony-zv-1-ii', 'sony-zv-e1', 'sony-zv-1f',
        'sony-rx100-vii', 'sony-rx10-iv', 'sony-rx100-v',
        'nikon-z8', 'nikon-z9', 'nikon-z6-iii', 'nikon-z7-ii', 'nikon-z5-ii', 'nikon-z50',
        'nikon-z30', 'nikon-zfc', 'nikon-zf', 'nikon-d850', 'nikon-d780', 'nikon-d7500',
        'nikon-d5600', 'nikon-p1000', 'nikon-p950',
        'fujifilm-x100vi', 'fujifilm-xt5', 'fujifilm-xh2s', 'fujifilm-xh2', 'fujifilm-xt30-ii',
        'fujifilm-xt50', 'fujifilm-xs20', 'fujifilm-xe4', 'fujifilm-xpro3', 'fujifilm-gfx100-ii',
        'fujifilm-gfx50s-ii', 'fujifilm-x100v', 'fujifilm-xf10', 'fujifilm-instax-mini-12', 'fujifilm-instax-wide-400',
        'kodak-pixpro-fz55', 'kodak-pixpro-fz45', 'kodak-pixpro-az405', 'kodak-pixpro-az255',
        'kodak-pixpro-wpz2', 'kodak-pixpro-fz55-blue', 'kodak-pixpro-fz55-red', 'kodak-pixpro-c1',
        'kodak-ektar-h35', 'kodak-ektar-h35n', 'kodak-m35', 'kodak-m38', 'kodak-ultramax-400',
        'kodak-gold-200', 'kodak-colorplus-200',
        'gopro-hero13-black', 'gopro-hero12-black', 'gopro-hero11-black', 'gopro-hero11-mini',
        'gopro-hero10-black', 'gopro-hero9-black', 'gopro-hero8-black', 'gopro-hero13-creator',
        'gopro-max-2', 'gopro-max-2024', 'gopro-volta', 'gopro-media-mod', 'gopro-enduro',
        'gopro-dual-charger', 'gopro-adventure-kit',
        'dji-osmo-action-5-pro', 'dji-osmo-action-4', 'dji-osmo-action', 'dji-osmo-pocket-3',
        'dji-osmo-pocket-3-creator', 'dji-mini-4-pro', 'dji-mini-4-pro-fly-more', 'dji-air-3s',
        'dji-mavic-3-pro', 'dji-avata-2', 'dji-rs-4-pro', 'dji-rs-4', 'dji-mic-2',
        'dji-osmo-mobile-6', 'dji-osmo-mobile-se',
        'samsung-nx30', 'samsung-nx3000', 'samsung-nx2000', 'samsung-nx1000', 'samsung-nx20',
        'samsung-wb350f', 'samsung-wb1100f', 'samsung-dv150f', 'samsung-st150f'
    ]
    
    # 1. I-insert ang lahat ng products na wala pa sa product_stocks
    for pid in all_products:
        cur.execute("INSERT OR IGNORE INTO product_stocks (product_id, stock) VALUES (?, 10)", (pid,))
    
    con.commit()
    con.close()
    
    return render_template("shop.html")

# --- PRODUCT DETAIL ---
@app.route("/product_detail")
def product_detail():
    item_id = request.args.get('item', 'canon-eos-r50') 
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    
    cur.execute("SELECT * FROM reviews WHERE product_id=?", (item_id,))
    reviews = cur.fetchall()
    
    cur.execute("SELECT stock FROM product_stocks WHERE product_id=?", (item_id,))
    stock_row = cur.fetchone()
    stock = stock_row['stock'] if stock_row else 10
    
    has_ordered = False
    if 'user_email' in session:
        cur.execute("SELECT * FROM orders WHERE user_email=?", (session['user_email'],))
        user_orders = cur.fetchall()
        search_name = item_id.replace('-', ' ').lower()
        for order in user_orders:
            order_item = order['item_name'].lower()
            if search_name in order_item or item_id.lower() in order_item:
                has_ordered = True
                break
    con.close()
    return render_template("product_detail.html", reviews=reviews, has_ordered=has_ordered, item_id=item_id, stock=stock)

# --- SUBMIT REVIEW ---
@app.route("/submit_review", methods=["POST"])
def submit_review():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
        
    product_id = request.form.get("product_id")
    rating = request.form.get("rating")
    comment = request.form.get("comment")
    user_name = session.get('user_name')
    date_posted = datetime.now().strftime("%b %d, %Y")
    
    image_filename = None
    file = request.files.get("review_photo")
    
    if file and file.filename != '':
        ext = file.filename.rsplit('.', 1)[-1].lower()
        image_filename = f"review_{datetime.now().strftime('%Y%m%d%H%M%S')}.{ext}"
        os.makedirs('review_uploads', exist_ok=True)
        file.save(os.path.join('review_uploads', image_filename))
        
    if product_id and rating and comment:
        con = sqlite3.connect("lente.db")
        cur = con.cursor()
        cur.execute("""
            INSERT INTO reviews (product_id, user_name, rating, comment, date_posted, image) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, (product_id, user_name, rating, comment, date_posted, image_filename))
        con.commit()
        con.close()
        
    return redirect(url_for('product_detail', item=product_id))

@app.route("/cart")
def cart():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM cart_items WHERE user_email=?", (session['user_email'],))
    cart_items = cur.fetchall()
    con.close()
    return render_template("cart.html", cart_items=cart_items)

@app.route("/add_to_cart", methods=["POST"])
def add_to_cart():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
        
    product_id = request.form.get("product_id")
    product_name = request.form.get("product_name")
    price = int(request.form.get("price", 0))
    image = request.form.get("image")
    quantity = int(request.form.get("quantity", 1))
    
    if product_id and product_name:
        total_price = price * quantity
        
        con = sqlite3.connect("lente.db")
        cur = con.cursor()
        
        # Siguraduhing may stock row muna
        cur.execute("INSERT OR IGNORE INTO product_stocks (product_id, stock) VALUES (?, 10)", (product_id,))
        
        # I-save sa cart
        cur.execute("""
            INSERT INTO cart_items (user_email, product_id, product_name, price, image, quantity) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, (session['user_email'], product_id, product_name, total_price, image, quantity))
        
        con.commit()
        con.close()
    return redirect(url_for('cart'))

@app.route("/remove_from_cart/<int:item_id>")
def remove_from_cart(item_id):
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    cur.execute("DELETE FROM cart_items WHERE id=? AND user_email=?", (item_id, session['user_email']))
    con.commit()
    con.close()
    return redirect(url_for('cart'))

@app.route("/login", methods=["GET"])
def login_page(): return render_template("login.html")

@app.route("/login", methods=["POST"])
def login_submit():
    email = request.form["email"]
    password = request.form["password"]
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
    user = cur.fetchone()
    con.close()
    if user:
        session['user_email'] = email 
        session['user_name'] = user[1]
        return redirect(url_for('profile'))
    else:
        return render_template("login.html", error="Incorrect email or password. Please try again.")

@app.route("/signup", methods=["POST"])
def signup_submit():
    name = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    cur.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)", (name, email, password))
    con.commit()
    con.close()
    session['user_email'] = email
    session['user_name'] = name
    return redirect(url_for('home'))

@app.route("/profile")
def profile():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE email=?", (session['user_email'],))
    user = cur.fetchone()
    con.close()
    if not user:
        session.clear() 
        return redirect(url_for('login_page'))
    return render_template("profile.html", user=user)

@app.route("/update_profile", methods=["POST"])
def update_profile():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
    first_name = request.form.get("firstName")
    last_name = request.form.get("lastName")
    new_email = request.form.get("profEmail")
    new_phone = request.form.get("profPhone")
    house = request.form.get("house", "")
    brgy = request.form.get("brgy", "")
    city = request.form.get("city", "")
    province = request.form.get("province", "")
    region = request.form.get("region", "")
    
    full_name = f"{first_name} {last_name}".strip()
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    cur.execute("""
        UPDATE users 
        SET name=?, email=?, phone=?, house=?, brgy=?, city=?, province=?, region=?
        WHERE email=?
    """, (full_name, new_email, new_phone, house, brgy, city, province, region, session['user_email']))
    con.commit()
    con.close()
    session['user_name'] = full_name
    session['user_email'] = new_email
    return redirect(url_for('profile'))

@app.route("/checkout", methods=["POST"])
def checkout():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
        
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    
    cur.execute("SELECT * FROM cart_items WHERE user_email=?", (session['user_email'],))
    cart_items = cur.fetchall()
    if not cart_items:
        con.close()
        return "Walang laman ang cart mo. <a href='/shop'>Bumalik sa Shop</a>"
        
    cur.execute("SELECT * FROM users WHERE email=?", (session['user_email'],))
    user = cur.fetchone()
    if not user:
        con.close()
        session.clear()
        return redirect(url_for('login_page'))
    if not user['house'] or not user['city']:
        con.close()
        return render_template("cart.html", cart_items=cart_items, error="Please complete your shipping address in your Account before checking out.")
        
    item_names = ", ".join([item['product_name'] for item in cart_items])
    total_price = sum([item['price'] for item in cart_items])
    user_name = user['name']
    address = f"{user['house']}, {user['brgy']}, {user['city']}, {user['province']}, {user['region']}".strip(", ")
    
    quantity = sum([item['quantity'] for item in cart_items])
    payment_method = request.form.get("payment_method", "COD")
    date_ordered = datetime.now().strftime("%b %d, %Y - %I:%M %p")
    
    cur.execute("""
        INSERT INTO orders (user_email, item_name, item_price, shipping_address, status, payment_method, date_ordered, quantity) 
        VALUES (?, ?, ?, ?, 'Pending', ?, ?, ?)
    """, (session['user_email'], item_names, total_price, address, payment_method, date_ordered, quantity))
    
    order_id = cur.lastrowid
    
    # DITO NABABAWASAN ANG STOCK (Pagka-checkout)
    for item in cart_items:
        cur.execute("UPDATE product_stocks SET stock = stock - ? WHERE product_id=?", (item['quantity'], item['product_id']))
    
    cur.execute("DELETE FROM cart_items WHERE user_email=?", (session['user_email'],))
    con.commit()
    con.close()
    
    return render_template("order_confirmation.html", order_id=order_id, item=item_names, user_name=user_name, address=address)

@app.route("/logout")
def logout():
    session.clear() 
    return redirect(url_for('home'))

@app.route("/admin")
def admin():
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM users")
    users = cur.fetchall()
    cur.execute("SELECT * FROM orders ORDER BY id DESC")
    orders = cur.fetchall()
    con.close()
    
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Admin Dashboard — Lente</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f4f6f9; color: #333; margin: 0; padding: 20px; }
            h1 { color: #1a0033; }
            h2 { margin-top: 40px; color: #444; border-bottom: 2px solid #ddd; padding-bottom: 10px; }
            table { width: 100%; border-collapse: collapse; background: #fff; box-shadow: 0 4px 15px rgba(0,0,0,0.05); border-radius: 8px; overflow: hidden; margin-top: 10px; }
            th, td { padding: 12px 15px; text-align: left; border-bottom: 1px solid #eee; font-size: 14px; }
            th { background: #1a0033; color: #fff; font-weight: 600; text-transform: uppercase; font-size: 12px; letter-spacing: 0.5px; }
            tr:hover { background: #f9f9f9; }
            .badge { padding: 5px 10px; border-radius: 20px; font-size: 11px; font-weight: 700; }
            .badge-pending { background: #fef3c7; color: #d97706; }
            .badge-shipped { background: #dbeafe; color: #2563eb; }
            .badge-completed { background: #d1fae5; color: #059669; }
            .payment-method { font-weight: bold; color: #4f46e5; }
            .container { max-width: 1400px; margin: 0 auto; }
        </style>
    </head>
    <body>
    <div class="container">
        <h1>Admin Dashboard</h1>
    """
    
    html += "<h2>Users</h2><table><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Address</th></tr>"
    for u in users:
        addr = f"{u['house']}, {u['brgy']}, {u['city']}, {u['province']}, {u['region']}".strip(", ")
        if not addr: addr = "<span style='color:#aaa;'>(Not set)</span>"
        html += f"<tr><td>{u['id']}</td><td>{u['name']}</td><td>{u['email']}</td><td>{u['phone'] or '-'}</td><td>{addr}</td></tr>"
    html += "</table>"
    
    html += "<h2>Orders</h2><table><tr><th>ID</th><th>Date Ordered</th><th>Customer</th><th>Item</th><th>Qty</th><th>Total Price</th><th>Payment</th><th>Address</th><th>Status</th></tr>"
    for o in orders:
        status = o['status']
        if status == 'Pending': badge_class = 'badge-pending'
        elif status == 'Shipped': badge_class = 'badge-shipped'
        elif status == 'Completed': badge_class = 'badge-completed'
        else: badge_class = 'badge-pending'
        
        html += f"""
        <tr>
            <td><strong>#{o['id']}</strong></td>
            <td>{o['date_ordered'] or '-'}</td>
            <td>{o['user_email']}</td>
            <td>{o['item_name']}</td>
            <td><strong>{o['quantity']}</strong></td>
            <td>₱{o['item_price']:,}</td>
            <td class="payment-method">{o['payment_method'] or 'COD'}</td>
            <td style="font-size:12px; color:#666;">{o['shipping_address']}</td>
            <td><span class="badge {badge_class}">{status}</span></td>
        </tr>
        """
    html += "</table>"
    
    html += """
    </div>
    </body>
    </html>
    """
    return html

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
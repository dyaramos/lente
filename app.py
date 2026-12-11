import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')
app.secret_key = 'lente_secret_key_123'

# ==========================================
# PRODUCTS (for seeding default reviews)
# Mirrors the keys in product-data.js
# ==========================================
PRODUCT_NAMES = {
    'canon-eos-r50': 'Canon EOS R50',
    'canon-eos-r5': 'Canon EOS R5',
    'canon-eos-90d': 'Canon EOS 90D',
    'sony-zv-e10': 'Sony ZV-E10',
    'sony-a7-iv': 'Sony A7 IV',
    'sony-a6400': 'Sony A6400',
    'nikon-z8': 'Nikon Z8',
    'nikon-z50': 'Nikon Z50',
    'nikon-d850': 'Nikon D850',
    'fujifilm-xt5': 'Fujifilm X-T5',
    'fujifilm-x100v': 'Fujifilm X100V',
    'fujifilm-xt30': 'Fujifilm X-T30',
    'kodak-pixpro-az528': 'Kodak PIXPRO AZ528',
    'kodak-funsaver': 'Kodak FunSaver',
    'gopro-hero12': 'GoPro HERO12 Black',
    'gopro-max': 'GoPro MAX',
    'dji-osmo-action-4': 'DJI Osmo Action 4',
    'dji-pocket-3': 'DJI Pocket 3',
    'samsung-nx1': 'Samsung NX1',
    'samsung-galaxy-camera': 'Samsung Galaxy Camera',
}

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
            item_price INTEGER, shipping_address TEXT, status TEXT DEFAULT 'Pending'
        );
    """)
    # 3. Cart Items Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY, user_email TEXT, product_id TEXT, 
            product_name TEXT, price INTEGER, image TEXT
        );
    """)
    # 4. Reviews Table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY, product_id TEXT, user_name TEXT, 
            rating INTEGER, comment TEXT, date_posted TEXT
        );
    """)
    con.commit()
    
    # 5. Seed Default Reviews for EVERY product (only if that product has none)
    seed_default_reviews(cur)
    con.commit()
        
    con.close()

def seed_default_reviews(cur):
    """
    For each product in PRODUCT_NAMES, if it has 0 reviews, insert 2-3
    generic-but-plausible default reviews so the product page isn't empty.
    """
    # Pool of review templates. We rotate through them so not every
    # product has identical text.
    review_templates = [
        (5, 'Maria Santos',    'Excellent quality! Worth every peso. The autofocus is snappy and the build feels premium.'),
        (4, 'Alex Reyes',      'Lightweight and easy to carry around. Great value for money, highly recommended.'),
        (5, 'John Doe',        'The best camera I have used so far. Image quality is stunning, even in low light.'),
        (5, 'Sarah G.',        'Classic design and amazing performance. I bring this everywhere I go!'),
        (4, 'Mark Villanueva', 'Solid camera for beginners and pros alike. Battery life could be better.'),
        (4, 'Liza Cruz',       'Very happy with my purchase. Shipped fast and well-packaged.'),
        (3, 'Ramon Bautista',  'Good camera overall, but the menu system takes some getting used to.'),
        (5, 'Anna Lim',        'Absolutely love it! The colors come out perfect straight out of the camera.'),
    ]
    dates = ['Sept 15, 2026', 'Sept 22, 2026', 'Oct 01, 2026', 'Oct 08, 2026',
             'Oct 15, 2026', 'Oct 22, 2026', 'Nov 01, 2026', 'Nov 10, 2026']

    for i, (pid, pname) in enumerate(PRODUCT_NAMES.items()):
        cur.execute("SELECT COUNT(*) FROM reviews WHERE product_id=?", (pid,))
        count = cur.fetchone()[0]
        if count > 0:
            continue  # already seeded or user-added — skip

        # Pick 3 reviews per product, rotating through the pool
        picks = [
            review_templates[i % len(review_templates)],
            review_templates[(i + 3) % len(review_templates)],
            review_templates[(i + 5) % len(review_templates)],
        ]
        for j, (rating, reviewer, comment) in enumerate(picks):
            cur.execute("""
                INSERT INTO reviews (product_id, user_name, rating, comment, date_posted)
                VALUES (?, ?, ?, ?, ?)
            """, (pid, reviewer, rating, comment, dates[(i + j) % len(dates)]))

init_db()

# ==========================================
# LAZY HACK: DYNAMIC PROFILE ICON
# ==========================================
@app.after_request
def inject_auth_script(response):
    if response.content_type and 'text/html' in response.content_type and response.status_code == 200:
        user_name = session.get('user_name')
        target_url = "/profile" if user_name else "/login"
        
        script = f"""
        <script>
            document.addEventListener('DOMContentLoaded', () => {{
                const icon = document.getElementById('profileNavIcon');
                if (icon) {{
                    icon.setAttribute('href', '{target_url}');
                    const isProfilePage = window.location.pathname === '/profile';
                    if ('{user_name}' && isProfilePage) {{
                        icon.classList.add('active-profile');
                    }} else {{
                        icon.classList.remove('active-profile');
                    }}
                }}
            }});
        </script>
        """
        try:
            html_data = response.get_data(as_text=True)
            if '</body>' in html_data:
                new_html = html_data.replace('</body>', script + '</body>')
                response.set_data(new_html)
        except Exception as e:
            pass
    return response

# ==========================================
# ROUTES
# ==========================================
@app.route("/")
def home(): return render_template("index.html")

@app.route("/shop")
def shop(): return render_template("shop.html")

# --- PRODUCT DETAIL (Dynamic) ---
@app.route("/product_detail")
def product_detail():
    item_id = request.args.get('item', 'canon-eos-r50') 
    
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    
    # Kunin ang reviews para sa product na 'to
    cur.execute("SELECT * FROM reviews WHERE product_id=?", (item_id,))
    reviews = cur.fetchall()
    
    # Check kung may order yung user para sa product na 'to
    has_ordered = False
    if 'user_email' in session:
        cur.execute("SELECT * FROM orders WHERE user_email=?", (session['user_email'],))
        user_orders = cur.fetchall()
        
        # Palitan natin yung '-' ng space para mag-match sa order name (e.g. "fujifilm-xt5" -> "fujifilm xt5")
        search_name = item_id.replace('-', ' ').lower()
        
        for order in user_orders:
            order_item = order['item_name'].lower()
            # Kung yung order name ay kamukha ng search name, hayaan siyang mag-review
            if search_name in order_item or item_id.lower() in order_item:
                has_ordered = True
                break
            
    con.close()
    
    # Ipapasa natin sa product_detail.html
    return render_template("product_detail.html", reviews=reviews, has_ordered=has_ordered, item_id=item_id)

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
    
    if product_id and rating and comment:
        con = sqlite3.connect("lente.db")
        cur = con.cursor()
        cur.execute("""
            INSERT INTO reviews (product_id, user_name, rating, comment, date_posted) 
            VALUES (?, ?, ?, ?, ?)
        """, (product_id, user_name, rating, comment, date_posted))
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
    price = request.form.get("price")
    image = request.form.get("image")
    
    if product_id and product_name:
        con = sqlite3.connect("lente.db")
        cur = con.cursor()
        cur.execute("INSERT INTO cart_items (user_email, product_id, product_name, price, image) VALUES (?, ?, ?, ?, ?)", 
                    (session['user_email'], product_id, product_name, price, image))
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
    
    cur.execute("""
        INSERT INTO orders (user_email, item_name, item_price, shipping_address, status) 
        VALUES (?, ?, ?, ?, 'Pending')
    """, (session['user_email'], item_names, total_price, address))
    order_id = cur.lastrowid
    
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
    cur.execute("SELECT * FROM orders")
    orders = cur.fetchall()
    con.close()
    
    html = "<h1>Admin View</h1>"
    html += "<h2>Users</h2><table border='1'><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Address</th></tr>"
    for u in users:
        addr = f"{u['house']}, {u['brgy']}, {u['city']}, {u['province']}, {u['region']}".strip(", ")
        if not addr: addr = "None"
        html += f"<tr><td>{u['id']}</td><td>{u['name']}</td><td>{u['email']}</td><td>{u['phone']}</td><td>{addr}</td></tr>"
    html += "</table>"
    
    html += "<h2>Orders</h2><table border='1'><tr><th>ID</th><th>User Email</th><th>Item</th><th>Price</th><th>Address</th><th>Status</th></tr>"
    for o in orders:
        html += f"<tr><td>{o['id']}</td><td>{o['user_email']}</td><td>{o['item_name']}</td><td>₱{o['item_price']}</td><td>{o['shipping_address']}</td><td>{o['status']}</td></tr>"
    html += "</table>"
    
    return html

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
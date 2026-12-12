import os
import re
import json
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')
app.secret_key = 'lente_secret_key_123'

# ==========================================
# SESSION SECURITY FIX (Para hindi malogout sa mobile)
# ==========================================
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = 3600

# ==========================================
# ALL PRODUCT IDS
# ==========================================
ALL_PRODUCT_IDS = [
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

DEFAULT_STOCK = 10

def seed_stocks(con):
    cur = con.cursor()
    for pid in ALL_PRODUCT_IDS:
        cur.execute("INSERT OR IGNORE INTO product_stocks (product_id, stock) VALUES (?, ?)", (pid, DEFAULT_STOCK))
    con.commit()

# ==========================================
# DATABASE SETUP
# ==========================================
def init_db():
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, name TEXT, email TEXT, password TEXT, 
            phone TEXT, house TEXT, brgy TEXT, city TEXT, province TEXT, region TEXT
        );
    """)
    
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
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY, user_email TEXT, product_id TEXT, 
            product_name TEXT, price INTEGER, image TEXT, quantity INTEGER DEFAULT 1
        );
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY, product_id TEXT, user_name TEXT, 
            rating INTEGER, comment TEXT, date_posted TEXT, image TEXT
        );
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS product_stocks (
            product_id TEXT PRIMARY KEY, 
            stock INTEGER DEFAULT 10
        );
    """)
    con.commit()
    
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

    seed_stocks(con)
    con.close()

init_db()

# ==========================================
# LAZY HACK: DYNAMIC PROFILE ICON (SAFE)
# ==========================================
@app.after_request
def inject_auth_script(response):
    if response.status_code != 200:
        return response
        
    if response.content_type and 'text/html' in response.content_type:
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

@app.route("/shop")
def shop(): 
    con = sqlite3.connect("lente.db")
    seed_stocks(con)
    con.close()
    return render_template("shop.html")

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
    
    cur.execute("SELECT * FROM orders WHERE user_email=? ORDER BY id DESC", (session['user_email'],))
    user_orders = cur.fetchall()
    
    con.close()
    return render_template("cart.html", cart_items=cart_items, user_orders=user_orders)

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
        cur.execute("INSERT OR IGNORE INTO product_stocks (product_id, stock) VALUES (?, 10)", (product_id,))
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
        session.permanent = True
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
    session.permanent = True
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
    
    cur.execute("SELECT * FROM orders WHERE user_email=? ORDER BY id DESC", (session['user_email'],))
    user_orders = cur.fetchall()
    
    con.close()
    
    if not user:
        session.clear() 
        return redirect(url_for('login_page'))
        
    return render_template("profile.html", user=user, user_orders=user_orders)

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
        return render_template("cart.html", cart_items=cart_items, user_orders=[], error="Please complete your shipping address in your Account before checking out.")
        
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
    
    for item in cart_items:
        cur.execute("INSERT OR IGNORE INTO product_stocks (product_id, stock) VALUES (?, ?)", (item['product_id'], DEFAULT_STOCK))
        cur.execute("UPDATE product_stocks SET stock = stock - ? WHERE product_id=?", (item['quantity'], item['product_id']))
    
    cur.execute("DELETE FROM cart_items WHERE user_email=?", (session['user_email'],))
    con.commit()
    con.close()
    
    return render_template("order_confirmation.html", order_id=order_id, item=item_names, user_name=user_name, address=address)

@app.route("/logout")
def logout():
    session.clear() 
    return redirect(url_for('home'))

# ==========================================
# ADMIN: UPDATE ROUTES (SESSION TAB FIX)
# ==========================================
@app.route("/admin/update_stock", methods=["POST"])
def update_stock():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
    
    product_id = request.form.get("product_id")
    new_stock = request.form.get("stock")
    
    if product_id and new_stock is not None:
        try:
            con = sqlite3.connect("lente.db")
            cur = con.cursor()
            cur.execute("UPDATE product_stocks SET stock = ? WHERE product_id = ?", (new_stock, product_id))
            con.commit()
            con.close()
        except Exception as e:
            print(f"Error updating stock: {e}")
        
    session['admin_tab'] = 'inventory'
    return redirect(url_for('admin'))

@app.route("/admin/update_order_status", methods=["POST"])
def update_order_status():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
        
    order_id = request.form.get("order_id")
    new_status = request.form.get("status")
    
    if order_id and new_status:
        try:
            con = sqlite3.connect("lente.db")
            cur = con.cursor()
            cur.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
            con.commit()
            con.close()
        except Exception as e:
            print(f"Error updating order: {e}")
        
    session['admin_tab'] = 'orders'
    return redirect(url_for('admin'))

def load_product_names():
    names = {}
    try:
        with open("product-data.js", encoding="utf-8") as f:
            text = f.read()
        pattern = r"'([a-z0-9\-]+)':\s*\{\s*brand:[^\n]*?name:\s*'((?:[^'\\]|\\.)*)'"
        for pid, name in re.findall(pattern, text):
            names[pid] = name.replace("\\'", "'")
    except Exception:
        pass
    return names

# ==========================================
# ADMIN DASHBOARD
# ==========================================
@app.route("/admin")
def admin():
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    
    cur.execute("SELECT * FROM users")
    users = cur.fetchall()
    
    cur.execute("SELECT * FROM orders ORDER BY id DESC")
    orders = cur.fetchall()
    
    cur.execute("""
        SELECT p.product_id, p.stock
        FROM product_stocks p
        ORDER BY p.stock ASC
    """)
    raw_stocks = cur.fetchall()
    
    product_names = load_product_names()
    
    total_revenue = sum([o['item_price'] for o in orders]) if orders else 0
    total_orders = len(orders)
    total_users = len(users)
    
    product_sales = {}
    for o in orders:
        product_sales[o['item_name']] = product_sales.get(o['item_name'], 0) + o['item_price']
    
    top_products = sorted(product_sales.items(), key=lambda x: x[1], reverse=True)[:5]
    chart_labels = [p[0] for p in top_products]
    chart_data = [p[1] for p in top_products]
    
    # Kunin kung anong tab ang babalikan
    saved_tab = session.get('admin_tab', '')
    if saved_tab:
        session.pop('admin_tab', None) # Clear pagkatapos basahin
    
    con.close()
    
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Admin Dashboard — Lente</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            :root {
                --bg: #f5f6fa;
                --surface: #ffffff;
                --surface-soft: #fafbfd;
                --border: #e7e9f1;
                --text: #11142b;
                --text-soft: #4b5068;
                --text-muted: #7b819b;
                --accent: #6c4cf5;
                --accent-soft: #efebff;
                --sidebar: #0d0a1f;
                --sidebar-text: #9a96b8;
                --success: #0f9d6b;
                --success-soft: #dcf6ea;
                --warning: #b86e00;
                --warning-soft: #fff1d6;
                --info: #2563eb;
                --info-soft: #e1ebff;
                --danger: #d92d4a;
                --danger-soft: #ffe3e8;
                --shadow: 0 1px 2px rgba(17, 20, 43, 0.04), 0 8px 24px rgba(17, 20, 43, 0.05);
            }

            * { margin: 0; padding: 0; box-sizing: border-box; }

            body {
                display: flex;
                height: 100vh;
                background: var(--bg);
                color: var(--text);
                font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, Roboto, Helvetica, Arial, sans-serif;
                font-size: 14px;
                line-height: 1.5;
                -webkit-font-smoothing: antialiased;
                overflow: hidden;
            }

            .sidebar { width: 248px; flex-shrink: 0; display: flex; flex-direction: column; padding: 22px 14px; background: var(--sidebar); color: #ffffff; }
            .brand { display: flex; align-items: center; gap: 12px; padding: 4px 10px 22px; }
            .brand-mark { width: 34px; height: 34px; display: flex; align-items: center; justify-content: center; border-radius: 10px; background: linear-gradient(135deg, #7c5cff, #22c7e0); color: #ffffff; font-size: 16px; font-weight: 800; }
            .brand-text strong { display: block; font-size: 15px; font-weight: 800; letter-spacing: 0.3px; }
            .brand-text span { font-size: 11px; color: var(--sidebar-text); }
            .nav-label { padding: 14px 12px 8px; font-size: 10.5px; font-weight: 700; letter-spacing: 1.2px; text-transform: uppercase; color: #5f5b80; }
            .nav-item { display: flex; align-items: center; gap: 12px; padding: 10px 12px; margin-bottom: 2px; border-radius: 10px; color: var(--sidebar-text); font-size: 13.5px; font-weight: 600; cursor: pointer; transition: background 0.2s ease, color 0.2s ease; }
            .nav-item svg { width: 18px; height: 18px; flex-shrink: 0; stroke: currentColor; fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
            .nav-item:hover { background: rgba(255, 255, 255, 0.06); color: #ffffff; }
            .nav-item.active { background: linear-gradient(135deg, rgba(124, 92, 255, 0.28), rgba(34, 199, 224, 0.14)); color: #ffffff; box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.08); }

            .main-content { flex: 1; min-width: 0; padding: 32px 40px 40px; overflow-y: auto; }
            .page-header { margin-bottom: 26px; }
            .page-title { font-size: 26px; font-weight: 800; letter-spacing: -0.5px; color: var(--text); }
            .page-subtitle { margin-top: 2px; font-size: 13.5px; color: var(--text-muted); }
            .tab-pane { animation: tabIn 0.25s ease; }
            @keyframes tabIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: translateY(0); } }

            .stats-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; margin-bottom: 22px; }
            .stat-card { display: flex; align-items: center; gap: 16px; padding: 22px; background: var(--surface); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow); }
            .stat-icon { width: 46px; height: 46px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; border-radius: 12px; background: var(--accent-soft); color: var(--accent); }
            .stat-icon.green { background: var(--success-soft); color: var(--success); }
            .stat-icon.blue  { background: var(--info-soft); color: var(--info); }
            .stat-icon svg { width: 22px; height: 22px; stroke: currentColor; fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
            .stat-title { font-size: 12px; font-weight: 600; color: var(--text-muted); margin-bottom: 2px; }
            .stat-value { font-size: 26px; font-weight: 800; letter-spacing: -0.6px; color: var(--text); line-height: 1.15; }

            .chart-container { padding: 24px; background: var(--surface); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow); margin-bottom: 30px; }
            .chart-header { font-size: 15px; font-weight: 700; color: var(--text); }
            .chart-sub { font-size: 12.5px; color: var(--text-muted); margin-bottom: 18px; }
            .chart-box { position: relative; height: 300px; }

            .table-container { display: none; background: var(--surface); border: 1px solid var(--border); border-radius: 16px; box-shadow: var(--shadow); overflow-x: auto; margin-bottom: 30px; }
            .table-container.active { display: block; animation: tabIn 0.25s ease; }

            table { width: 100%; border-collapse: collapse; }
            th, td { padding: 14px 20px; text-align: left; font-size: 13px; white-space: nowrap; }
            th { background: var(--surface-soft); border-bottom: 1px solid var(--border); font-size: 11px; font-weight: 700; letter-spacing: 0.7px; text-transform: uppercase; color: var(--text-muted); }
            td { border-bottom: 1px solid var(--border); color: var(--text-soft); }
            td strong { color: var(--text); font-weight: 700; }
            tbody tr { transition: background 0.15s ease; }
            tbody tr:hover { background: var(--surface-soft); }
            tbody tr:last-child td { border-bottom: none; }

            .cell-wrap { white-space: normal; min-width: 220px; }
            .cell-sub { display: block; margin-top: 2px; font-size: 11px; color: var(--text-muted); }
            .muted { color: var(--text-muted); }

            .badge { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }
            .badge::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
            .badge-pending   { background: var(--warning-soft); color: var(--warning); }
            .badge-shipped   { background: var(--info-soft); color: var(--info); }
            .badge-completed { background: var(--success-soft); color: var(--success); }
            .badge-instock   { background: var(--success-soft); color: var(--success); }
            .badge-low       { background: var(--danger-soft); color: var(--danger); }

            .pay-chip { display: inline-block; padding: 3px 9px; border-radius: 6px; background: var(--accent-soft); color: var(--accent); font-size: 11.5px; font-weight: 700; }

            .stock-cell { display: flex; align-items: center; gap: 12px; }
            .stock-bar { width: 120px; height: 6px; border-radius: 999px; background: #e9ebf3; overflow: hidden; }
            .stock-fill { height: 100%; border-radius: 999px; background: var(--success); }
            .stock-fill.low { background: var(--danger); }

            .stock-form { display: flex; align-items: center; gap: 6px; }
            .stock-input { width: 65px; padding: 6px 8px; border: 1px solid var(--border); border-radius: 6px; font-family: inherit; font-size: 13px; color: var(--text); background: var(--surface); outline: none; transition: border-color 0.2s ease; }
            .stock-input:focus { border-color: var(--accent); }
            .btn-save-stock { padding: 6px 12px; background: var(--accent); color: #fff; border: none; border-radius: 6px; font-weight: 600; font-size: 12px; cursor: pointer; transition: background 0.2s ease, filter 0.2s ease; }
            .btn-save-stock:hover { filter: brightness(1.1); }

            .status-form { display: flex; align-items: center; gap: 6px; }
            .status-select {
                appearance: none; -webkit-appearance: none; padding: 6px 32px 6px 12px;
                border-radius: 999px; border: 1px solid transparent; font-size: 11.5px; font-weight: 700;
                cursor: pointer; transition: all 0.2s ease; outline: none;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
                background-repeat: no-repeat; background-position: right 10px center;
            }
            .status-select.status-pending { background-color: var(--warning-soft); color: var(--warning); border-color: rgba(184, 110, 0, 0.2); }
            .status-select.status-shipped { background-color: var(--info-soft); color: var(--info); border-color: rgba(37, 99, 235, 0.2); }
            .status-select.status-completed { background-color: var(--success-soft); color: var(--success); border-color: rgba(15, 157, 107, 0.2); }
            .status-select:hover { filter: brightness(0.95); }
            .status-select option { background-color: var(--surface); color: var(--text); font-weight: 600; }

            @media (max-width: 900px) {
                body { flex-direction: column; height: auto; min-height: 100vh; overflow: auto; }
                .sidebar { width: 100%; flex-direction: row; align-items: center; gap: 6px; padding: 12px 14px; overflow-x: auto; }
                .brand { padding: 0 10px 0 0; }
                .brand-text span, .nav-label { display: none; }
                .nav-item { margin: 0; white-space: nowrap; padding: 9px 12px; }
                .main-content { padding: 22px 16px 30px; overflow: visible; }
                .stats-grid { grid-template-columns: 1fr; }
                .page-title { font-size: 22px; }
            }
        </style>
    </head>
    <body>

        <div class="sidebar">
            <div class="brand">
                <div class="brand-mark">L</div>
                <div class="brand-text">
                    <strong>Lente</strong>
                    <span>Admin Console</span>
                </div>
            </div>

            <div class="nav-label">Menu</div>

            <div class="nav-item active" onclick="switchTab('dashboard', this)">
                <svg viewBox="0 0 24 24"><rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/></svg>
                Dashboard
            </div>
            <div class="nav-item" onclick="switchTab('orders', this)">
                <svg viewBox="0 0 24 24"><path d="M21 8l-9-5-9 5 9 5 9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/></svg>
                Orders
            </div>
            <div class="nav-item" onclick="switchTab('inventory', this)">
                <svg viewBox="0 0 24 24"><path d="M4 7h3l2-3h6l2 3h3a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z"/><circle cx="12" cy="13" r="3.5"/></svg>
                Inventory
            </div>
            <div class="nav-item" onclick="switchTab('users', this)">
                <svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7"/><path d="M18 14.5a6.5 6.5 0 0 1 3.5 5.5"/></svg>
                Users
            </div>
        </div>

        <div class="main-content">
            <div class="page-header">
                <h1 class="page-title" id="pageTitle">Overview</h1>
                <p class="page-subtitle" id="pageSubtitle">Store performance at a glance.</p>
            </div>

            <div id="dashboard-tab" class="tab-pane">
                <div class="stats-grid">
                    <div class="stat-card">
                        <div class="stat-icon">
                            <svg viewBox="0 0 24 24"><path d="M3 17l6-6 4 4 8-8"/><path d="M15 7h6v6"/></svg>
                        </div>
                        <div>
                            <div class="stat-title">Total Revenue</div>
                            <div class="stat-value">₱""" + f"{total_revenue:,}" + """</div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon green">
                            <svg viewBox="0 0 24 24"><path d="M6 2l-3 4v14a1 1 0 0 0 1 1h16a1 1 0 0 0 1-1V6l-3-4z"/><path d="M3 6h18"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>
                        </div>
                        <div>
                            <div class="stat-title">Total Orders</div>
                            <div class="stat-value">""" + str(total_orders) + """</div>
                        </div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon blue">
                            <svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7"/><path d="M18 14.5a6.5 6.5 0 0 1 3.5 5.5"/></svg>
                        </div>
                        <div>
                            <div class="stat-title">Total Users</div>
                            <div class="stat-value">""" + str(total_users) + """</div>
                        </div>
                    </div>
                </div>
                
                <div class="chart-container">
                    <div class="chart-header">Top Selling Products</div>
                    <div class="chart-sub">Revenue by product (top 5)</div>
                    <div class="chart-box">
                        <canvas id="salesChart"></canvas>
                    </div>
                </div>
            </div>
"""

    html += """
            <div class="table-container" id="orders-tab">
                <table>
                    <thead>
                        <tr><th>ID</th><th>Date</th><th>Customer</th><th>Item</th><th>Total</th><th>Payment</th><th>Status</th></tr>
                    </thead>
                    <tbody>
    """
    for o in orders:
        status = o['status']
        if status == 'Pending': s_class = 'status-pending'
        elif status == 'Shipped': s_class = 'status-shipped'
        elif status == 'Completed': s_class = 'status-completed'
        else: s_class = 'status-pending'
        
        options_html = ""
        for st in ['Pending', 'Shipped', 'Completed']:
            selected = 'selected' if status == st else ''
            options_html += f'<option value="{st}" {selected}>{st}</option>'
        
        html += f"""
                        <tr>
                            <td><strong>#{o['id']}</strong></td>
                            <td>{o['date_ordered'] or '-'}</td>
                            <td>{o['user_email']}</td>
                            <td class="cell-wrap">{o['item_name']}</td>
                            <td><strong>₱{o['item_price']:,}</strong></td>
                            <td><span class="pay-chip">{o['payment_method'] or 'COD'}</span></td>
                            <td>
                                <form method="POST" action="/admin/update_order_status" class="status-form">
                                    <input type="hidden" name="order_id" value="{o['id']}">
                                    <select name="status" class="status-select {s_class}">
                                        {options_html}
                                    </select>
                                    <button type="submit" class="btn-save-stock">Save</button>
                                </form>
                            </td>
                        </tr>
        """
    html += "</tbody></table></div>"

    html += """
            <div class="table-container" id="inventory-tab">
                <table>
                    <thead>
                        <tr><th>Product</th><th>Stock Level</th><th>Update Stock</th><th>Status</th></tr>
                    </thead>
                    <tbody>
    """
    for s in raw_stocks:
        stock_val = s['stock']
        p_name = product_names.get(s['product_id'], s['product_id'])
        
        fill_class = "stock-fill" if stock_val > 5 else "stock-fill low"
        percent = min((stock_val / 20) * 100, 100)
        
        html += f"""
                        <tr>
                            <td><strong>{p_name}</strong><span class="cell-sub">{s['product_id']}</span></td>
                            <td>
                                <div class="stock-cell">
                                    <span>{stock_val} pcs</span>
                                    <div class="stock-bar"><div class="{fill_class}" style="width: {percent}%;"></div></div>
                                </div>
                            </td>
                            <td>
                                <form method="POST" action="/admin/update_stock" class="stock-form">
                                    <input type="hidden" name="product_id" value="{s['product_id']}">
                                    <input type="number" name="stock" value="{stock_val}" min="0" class="stock-input">
                                    <button type="submit" class="btn-save-stock">Save</button>
                                </form>
                            </td>
                            <td>{"<span class='badge badge-low'>Low Stock</span>" if stock_val <= 5 else "<span class='badge badge-instock'>In Stock</span>"}</td>
                        </tr>
        """
    html += "</tbody></table></div>"

    html += """
            <div class="table-container" id="users-tab">
                <table>
                    <thead>
                        <tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Address</th></tr>
                    </thead>
                    <tbody>
    """
    for u in users:
        addr = f"{u['house']}, {u['brgy']}, {u['city']}, {u['province']}, {u['region']}".strip(", ")
        if not addr: addr = "<span class='muted'>(Not set)</span>"
        html += f"<tr><td>{u['id']}</td><td><strong>{u['name']}</strong></td><td>{u['email']}</td><td>{u['phone'] or '-'}</td><td class='cell-wrap' style='font-size:12.5px;'>{addr}</td></tr>"
    html += "</tbody></table></div>"

    html += f"""
        </div>

        <script>
            const ctx = document.getElementById('salesChart').getContext('2d');
            const barGradient = ctx.createLinearGradient(0, 0, 0, 300);
            barGradient.addColorStop(0, 'rgba(124, 92, 255, 0.95)');
            barGradient.addColorStop(1, 'rgba(34, 199, 224, 0.65)');

            const salesChart = new Chart(ctx, {{
                type: 'bar',
                data: {{
                    labels: {json.dumps(chart_labels)},
                    datasets: [{{
                        label: 'Revenue (₱)',
                        data: {json.dumps(chart_data)},
                        backgroundColor: barGradient,
                        borderRadius: 8,
                        maxBarThickness: 56
                    }}]
                }},
                options: {{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {{
                        legend: {{ display: false }},
                        tooltip: {{
                            backgroundColor: '#11142b',
                            padding: 10,
                            cornerRadius: 8,
                            displayColors: false,
                            callbacks: {{
                                label: (c) => '₱' + Number(c.parsed.y).toLocaleString()
                            }}
                        }}
                    }},
                    scales: {{
                        y: {{
                            beginAtZero: true,
                            border: {{ display: false }},
                            grid: {{ color: '#eef0f6' }},
                            ticks: {{ color: '#7b819b', callback: (v) => '₱' + Number(v).toLocaleString() }}
                        }},
                        x: {{
                            border: {{ display: false }},
                            grid: {{ display: false }},
                            ticks: {{ color: '#7b819b' }}
                        }}
                    }}
                }}
            }});

            const subtitles = {{
                dashboard: 'Store performance at a glance.',
                orders: 'All customer orders, newest first.',
                inventory: 'Current stock levels per product.',
                users: 'Registered customer accounts.'
            }};

            function switchTab(tabId, el) {{
                document.querySelectorAll('.table-container').forEach(tab => tab.classList.remove('active'));
                document.getElementById('dashboard-tab').style.display = 'none';
                
                document.querySelectorAll('.nav-item').forEach(item => item.classList.remove('active'));
                el.classList.add('active');

                if (tabId === 'dashboard') {{
                    document.getElementById('dashboard-tab').style.display = 'block';
                    document.getElementById('pageTitle').innerText = 'Overview';
                }} else {{
                    document.getElementById(tabId + '-tab').classList.add('active');
                    document.getElementById('pageTitle').innerText = tabId.charAt(0).toUpperCase() + tabId.slice(1);
                }}
                document.getElementById('pageSubtitle').innerText = subtitles[tabId] || '';
            }}
            
            document.getElementById('dashboard-tab').style.display = 'block';
            
            // Basahin ang naka-save na tab
            const savedTab = "{saved_tab}";
            if (savedTab) {{
                const el = document.querySelector(`.nav-item[onclick*="'${{savedTab}}'"]`);
                if (el) switchTab(savedTab, el);
            }}
        </script>
    </body>
    </html>
    """
    
    return html

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
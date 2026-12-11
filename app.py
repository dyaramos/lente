import os
import json
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')
app.secret_key = 'lente_secret_key_123'

# ==========================================
# DATABASE SETUP
# ==========================================
def init_db():
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY, 
            name TEXT, 
            email TEXT, 
            password TEXT, 
            phone TEXT,
            house TEXT,
            brgy TEXT,
            city TEXT,
            province TEXT,
            region TEXT
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY, 
            user_email TEXT,
            item_name TEXT, 
            item_price INTEGER,
            shipping_address TEXT,
            status TEXT DEFAULT 'Pending'
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY, 
            user_email TEXT, 
            product_id TEXT, 
            product_name TEXT, 
            price INTEGER, 
            image TEXT
        );
    """)
    con.commit()
    con.close()

init_db()

# ==========================================
# ROUTES
# ==========================================
@app.route("/")
def home(): return render_template("index.html")

@app.route("/shop")
def shop(): return render_template("shop.html")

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
        return "<h1>Mali ang Email o Password.</h1><a href='/login'>Try Again</a>"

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

# --- CHECKOUT / ORDER (May Safety Net na) ---
@app.route("/checkout", methods=["POST"])
def checkout():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
        
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    
    # Kunin lahat ng items sa cart ng user
    cur.execute("SELECT * FROM cart_items WHERE user_email=?", (session['user_email'],))
    cart_items = cur.fetchall()
    
    if not cart_items:
        con.close()
        return "Walang laman ang cart. <a href='/shop'>Bumalik sa Shop</a>"
        
    # Kunin ang user details
    cur.execute("SELECT * FROM users WHERE email=?", (session['user_email'],))
    user = cur.fetchone()
    
    # SAFETY NET: Kung wala yung user sa DB (e.g. nabura yung lente.db), i-logout agad
    if not user:
        con.close()
        session.clear()
        return redirect(url_for('login_page'))
    
    # Check kung kumpleto ang address
    if not user['house'] or not user['city']:
        con.close()
        return render_template("cart.html", cart_items=cart_items, error="Please complete your shipping address in your Account before checking out.")
        
    # Kung kumpleto, i-save sa orders table
    item_names = ", ".join([item['product_name'] for item in cart_items])
    total_price = sum([item['price'] for item in cart_items])
    user_name = user['name']
    address = f"{user['house']}, {user['brgy']}, {user['city']}, {user['province']}, {user['region']}".strip(", ")
    
    cur.execute("""
        INSERT INTO orders (user_email, item_name, item_price, shipping_address, status) 
        VALUES (?, ?, ?, ?, 'Pending')
    """, (session['user_email'], item_names, total_price, address))
    order_id = cur.lastrowid
    
    # Burahin na ang laman ng cart_items table
    cur.execute("DELETE FROM cart_items WHERE user_email=?", (session['user_email'],))
    
    con.commit()
    con.close()
    
    return render_template("order_confirmation.html", order_id=order_id, item=item_names, user_name=user_name, address=address)

# --- LOGOUT ---
@app.route("/logout")
def logout():
    session.clear() 
    return redirect(url_for('home'))

# --- ADMIN VIEW ---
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
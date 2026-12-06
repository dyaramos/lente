import os
import json
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')
app.secret_key = 'lente_secret_key_123'

# ==========================================
# JSON FILES
# ==========================================
try:
    with open('login.json', 'r') as f: login_data = json.load(f)
    with open('signup.json', 'r') as f: signup_data = json.load(f)
except FileNotFoundError: 
    pass 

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
            name TEXT, 
            address TEXT, 
            item TEXT
        );
    """)
    con.commit()
    con.close()

init_db()

# ==========================================
# LAZY HACK: DYNAMIC PROFILE ICON (SAFE VERSION)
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
            print("Error injecting script:", e)
    return response

# ==========================================
# ROUTES
# ==========================================
@app.route("/")
def home(): return render_template("index.html")

@app.route("/shop")
def shop(): return render_template("shop.html")

@app.route("/cart")
def cart(): return render_template("cart.html")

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

# --- CHECKOUT / ORDER (Dito na tayo pupunta sa magandang page) ---
@app.route("/checkout", methods=["POST"])
def checkout():
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
        
    item = request.form.get("item", "Unknown Item")
    
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE email=?", (session['user_email'],))
    user = cur.fetchone()
    con.close()
    
    if user:
        user_name = user['name']
        address = f"{user['house']}, {user['brgy']}, {user['city']}, {user['province']}, {user['region']}".strip(", ")
        if not address: address = "No address provided"
    else:
        user_name = "Guest"
        address = "No address provided"
    
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    cur.execute("INSERT INTO orders (name, address, item) VALUES (?, ?, ?)", (user_name, address, item))
    order_id = cur.lastrowid # Kunin ang ID para gawing Order Number
    con.commit()
    con.close()
    
    # I-render yung order_confirmation.html mo, at ipasa ang mga variables
    return render_template("order_confirmation.html", order_id=order_id, item=item, user_name=user_name, address=address)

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
    
    html += "<h2>Orders</h2><table border='1'><tr><th>ID</th><th>Name</th><th>Address</th><th>Item</th></tr>"
    for o in orders:
        html += f"<tr><td>{o['id']}</td><td>{o['name']}</td><td>{o['address']}</td><td>{o['item']}</td></tr>"
    html += "</table>"
    
    return html

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
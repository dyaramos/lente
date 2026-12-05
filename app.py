import os
import json
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')
app.secret_key = 'lente_secret_key_123'

# ==========================================
# JSON FILES (Requirement ni Ma'am)
# ==========================================
try:
    with open('login.json', 'r') as f:
        login_data = json.load(f)
    with open('signup.json', 'r') as f:
        signup_data = json.load(f)
except FileNotFoundError:
    pass # I-ignore kung wala pang json files

# ==========================================
# DATABASE SETUP
# ==========================================
def init_db():
    con = sqlite3.connect("lente.db")
    cur = con.cursor()
    # Table para sa Users
    cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, email TEXT, password TEXT);")
    # Table para sa Orders (Pang-checkout mamaya)
    cur.execute("CREATE TABLE IF NOT EXISTS orders (id INTEGER PRIMARY KEY, name TEXT, address TEXT, item TEXT);")
    con.commit()
    con.close()

init_db()

# ==========================================
# LAZY HACK: DYNAMIC PROFILE ICON
# ==========================================
@app.after_request
def inject_auth_script(response):
    if 'text/html' in response.content_type:
        user_name = session.get('user_name')
        target_url = "/profile" if user_name else "/login"
        
        script = f"""
        <script>
            document.addEventListener('DOMContentLoaded', () => {{
                const icon = document.getElementById('profileNavIcon');
                if (icon) {{
                    icon.setAttribute('href', '{target_url}');
                    
                    // Check kung nasa profile page tayo
                    const isProfilePage = window.location.pathname === '/profile';
                    
                    // Highlight lang kung naka-login AT nasa profile page
                    if ('{user_name}' && isProfilePage) {{
                        icon.classList.add('active-profile');
                    }} else {{
                        icon.classList.remove('active-profile');
                    }}
                }}
            }});
        </script>
        """
        # Ipasok ang script bago magsara ang body tag
        response.set_data(response.get_data(as_text=True).replace('</body>', script + '</body>'))
    return response

# ==========================================
# ROUTES
# ==========================================

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/shop")
def shop():
    return render_template("shop.html")

@app.route("/cart")
def cart():
    return render_template("cart.html")

# --- LOGIN ---
@app.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")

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
        session['user_name'] = user[1] # Index 1 ay ang pangalan
        return redirect(url_for('profile'))
    else:
        return "<h1>Mali ang Email o Password.</h1><a href='/login'>Try Again</a>"

# --- SIGNUP (DERETSO LOGIN AT HOME) ---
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
    
    # I-save agad sa session para hindi na kailangan mag-login
    session['user_email'] = email
    session['user_name'] = name
    
    # Derecho sa Home page
    return redirect(url_for('home'))

# --- PROFILE ---
@app.route("/profile")
def profile():
    # Kung walang naka-login, bawal pumasok
    if 'user_email' not in session:
        return redirect(url_for('login_page'))
    
    con = sqlite3.connect("lente.db")
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    cur.execute("SELECT * FROM users WHERE email=?", (session['user_email'],))
    user = cur.fetchone()
    con.close()
    
    # Ipapasa natin ang 'user' variable sa profile.html
    return render_template("profile.html", user=user)

# --- LOGOUT ---
@app.route("/logout")
def logout():
    session.clear() # Burahin ang session
    return redirect(url_for('home'))

# --- ADMIN VIEW (Para kay Ma'am) ---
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
    
    # Simpleng HTML table
    html = "<h1>Admin View</h1>"
    
    html += "<h2>Users</h2><table border='1'><tr><th>ID</th><th>Name</th><th>Email</th><th>Password</th></tr>"
    for u in users:
        html += f"<tr><td>{u['id']}</td><td>{u['name']}</td><td>{u['email']}</td><td>{u['password']}</td></tr>"
    html += "</table>"
    
    html += "<h2>Orders</h2><table border='1'><tr><th>ID</th><th>Name</th><th>Address</th><th>Item</th></tr>"
    for o in orders:
        html += f"<tr><td>{o['id']}</td><td>{o['name']}</td><td>{o['address']}</td><td>{o['item']}</td></tr>"
    html += "</table>"
    
    return html

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
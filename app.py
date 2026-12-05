from flask import Flask, render_template

# Sinasabi natin kay Flask na hanapin yung files sa kasalukuyang folder
app = Flask(__name__, template_folder='.', static_folder='.', static_url_path='')

@app.route("/")
def home():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
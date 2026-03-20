from flask import Flask, request, redirect, jsonify, render_template_string
import sqlite3
import hashlib
import os
from datetime import datetime

app = Flask(__name__)
DB_PATH = "/data/urls.db"
BASE_URL = os.getenv('BASE_URL', 'http://localhost:5000')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS urls 
                 (short_code TEXT PRIMARY KEY, long_url TEXT, clicks INTEGER, created TEXT)''')
    conn.commit()
    conn.close()

@app.route('/')
def home():
    return render_template_string('''
        <h2>LinkTidy - Personal URL Shortener</h2>
        <form action="/shorten" method="post">
            <input name="url" placeholder="Paste long URL" style="width:300px">
            <button type="submit">Shorten</button>
        </form>
        <br><a href="/stats">View Analytics</a>
    ''')

@app.route('/shorten', methods=['POST'])
def shorten():
    long_url = request.form['url']
    short_code = hashlib.md5(long_url.encode()).hexdigest()[:6]
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO urls VALUES (?, ?, 0, ?)", 
              (short_code, long_url, datetime.now()))
    conn.commit()
    conn.close()
    
    short_url = f"{BASE_URL}/{short_code}"
    return f"<h3>Short URL: <a href='{short_url}'>{short_url}</a></h3>"

@app.route('/<code>')
def redirect_url(code):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?", (code,))
    c.execute("SELECT long_url FROM urls WHERE short_code = ?", (code,))
    result = c.fetchone()
    conn.commit()
    conn.close()
    
    if result:
        return redirect(result[0])
    return "URL not found", 404

@app.route('/stats')
def stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM urls ORDER BY clicks DESC")
    data = c.fetchall()
    conn.close()
    
    rows = "".join([f"<tr><td>{r[0]}</td><td>{r[1][:50]}...</td><td>{r[2]}</td></tr>" for r in data])
    return f"<h3>Click Analytics</h3><table border='1'><tr><th>Code</th><th>URL</th><th>Clicks</th></tr>{rows}</table>"

if __name__ == '__main__':
    os.makedirs("/data", exist_ok=True)
    init_db()
    app.run(host='0.0.0.0', port=5000)
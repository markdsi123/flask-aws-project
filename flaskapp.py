import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, send_file, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'  # Required for flash messages

# Absolute path to database and upload folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(BASE_DIR, 'users.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')

# Create uploads folder if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Initialize DB
def init_db():
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    # Create users table
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, password TEXT, firstname TEXT, lastname TEXT, email TEXT, address TEXT, filename TEXT, wordcount INTEGER)''')
    conn.commit()
    conn.close()

init_db()

# Home page - Registration
@app.route('/')
def index():
    return render_template('register.html')

# Handle registration
@app.route('/register', methods=['POST'])
def register():
    username = request.form['username']
    password = request.form['password']
    firstname = request.form['firstname']
    lastname = request.form['lastname']
    email = request.form['email']
    address = request.form['address']

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Check if username already exists
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    if c.fetchone():
        conn.close()
        flash('Username already exists! Please choose another.')
        return redirect(url_for('index'))
    
    c.execute(
        "INSERT INTO users (username, password, firstname, lastname, email, address) VALUES (?, ?, ?, ?, ?, ?)",
        (username, password, firstname, lastname, email, address)
    )
    conn.commit()
    conn.close()

    return redirect(url_for('profile', username=username))

# Profile page
@app.route('/profile/<username>')
def profile(username):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=?", (username,))
    user = c.fetchone()
    conn.close()

    if user:
        return render_template('profile.html', user=user)
    else:
        flash('User not found!')
        return redirect(url_for('index'))

# Login page
@app.route('/login')
def login_page():
    return render_template('login.html')

# Handle login
@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']

    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = c.fetchone()
    conn.close()

    if user:
        return redirect(url_for('profile', username=username))
    else:
        flash('Invalid username or password!')
        return redirect(url_for('login_page'))

# File upload
@app.route('/upload/<username>', methods=['POST'])
def upload_file(username):
    if 'file' not in request.files:
        flash('No file selected!')
        return redirect(url_for('profile', username=username))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('No file selected!')
        return redirect(url_for('profile', username=username))
    
    if file:
        filename = secure_filename(file.filename)
        # Save with username prefix to avoid conflicts
        save_filename = f"{username}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], save_filename)
        file.save(filepath)
        
        # Count words in the file
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            word_count = len(content.split())
        
        # Update database with filename and word count
        conn = sqlite3.connect(db_path)
        c = conn.cursor()
        c.execute("UPDATE users SET filename=?, wordcount=? WHERE username=?", 
                  (save_filename, word_count, username))
        conn.commit()
        conn.close()
        
        flash(f'File uploaded successfully! Word count: {word_count}')
        return redirect(url_for('profile', username=username))

# Download file
@app.route('/download/<username>')
def download_file(username):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT filename FROM users WHERE username=?", (username,))
    result = c.fetchone()
    conn.close()
    
    if result and result[0]:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], result[0])
        if os.path.exists(filepath):
            return send_file(filepath, as_attachment=True)
    
    flash('No file found!')
    return redirect(url_for('profile', username=username))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)

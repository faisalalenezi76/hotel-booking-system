# app.py - Online Hotel Booking System (Python Flask)
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import secrets
import hmac
from datetime import datetime, date
import os

app = Flask(__name__)

# SECURITY: the secret key signs the session cookie. It comes from an environment
# variable so it is never in the source code. Without one, a random key is made at
# startup (users are logged out when the server restarts, which is fine for development).
app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,   # JavaScript cannot read the session cookie
    SESSION_COOKIE_SAMESITE='Lax',  # cookie is not sent on cross-site POST requests
)

MAX_GUESTS = 4
HASH_PREFIXES = ('scrypt:', 'pbkdf2:')  # formats produced by generate_password_hash


# ---------- CSRF protection ----------
# Every form carries a random token stored in the user's session. A POST without
# the matching token (for example one sent from another website) is rejected.
def get_csrf_token():
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

app.jinja_env.globals['csrf_token'] = get_csrf_token

@app.before_request
def check_csrf():
    if request.method == 'POST':
        sent = request.form.get('csrf_token', '')
        expected = session.get('_csrf_token', '')
        if not expected or not hmac.compare_digest(sent, expected):
            abort(400, 'Invalid or missing CSRF token')


# ---------- Password helpers ----------
def verify_password(stored, given):
    """Check a password. Also accepts old plain-text rows so existing databases keep working."""
    if stored.startswith(HASH_PREFIXES):
        return check_password_hash(stored, given)
    return hmac.compare_digest(stored, given)  # legacy plain-text password


# Database Setup
def init_db():
    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 name TEXT NOT NULL,
                 email TEXT UNIQUE NOT NULL,
                 password TEXT NOT NULL,
                 role TEXT DEFAULT 'user')''')

    c.execute('''CREATE TABLE IF NOT EXISTS rooms (
                 id INTEGER PRIMARY KEY,
                 type TEXT,
                 price REAL,
                 available INTEGER)''')

    c.execute('''CREATE TABLE IF NOT EXISTS bookings (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 user_id INTEGER,
                 room_type TEXT,
                 checkin TEXT,
                 checkout TEXT,
                 guests INTEGER,
                 total_price REAL,
                 booking_date TEXT)''')

    # Insert sample rooms if not exist
    c.execute("SELECT COUNT(*) FROM rooms")
    if c.fetchone()[0] == 0:
        rooms = [
            ('Single Room', 80, 10),
            ('Double Room', 120, 8),
            ('Deluxe Suite', 250, 5),
            ('Family Room', 180, 6)
        ]
        c.executemany("INSERT INTO rooms (type, price, available) VALUES (?, ?, ?)", rooms)

    # SECURITY: no hard-coded admin password. Set ADMIN_EMAIL / ADMIN_PASSWORD, or a
    # random password is generated and shown once in the terminal.
    admin_email = os.environ.get('ADMIN_EMAIL', 'admin@ohbs.com')
    admin_password = os.environ.get('ADMIN_PASSWORD')
    generated = admin_password is None
    if generated:
        admin_password = secrets.token_urlsafe(12)
    c.execute("INSERT OR IGNORE INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
              ('Admin', admin_email, generate_password_hash(admin_password), 'admin'))
    if c.rowcount == 1 and generated:
        print(f"[setup] Admin account created: {admin_email} / {admin_password}  (shown only once)")

    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']
        confirm = request.form['confirm']

        if not name or not email:
            flash('Name and email are required!', 'danger')
            return redirect('/register')
        if password != confirm:
            flash('Passwords do not match!', 'danger')
            return redirect('/register')
        if len(password) < 8:
            flash('Password must be at least 8 characters!', 'danger')
            return redirect('/register')

        conn = sqlite3.connect('database.db')
        try:
            c = conn.cursor()
            # SECURITY: store a salted hash, never the password itself
            c.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                      (name, email, generate_password_hash(password)))
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect('/login')
        except sqlite3.IntegrityError:
            flash('Email already exists!', 'danger')
        finally:
            conn.close()

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = c.fetchone()

        if user and verify_password(user[3], password):
            # upgrade an old plain-text password to a hash the first time it is used
            if not user[3].startswith(HASH_PREFIXES):
                c.execute("UPDATE users SET password = ? WHERE id = ?",
                          (generate_password_hash(password), user[0]))
                conn.commit()
            conn.close()

            session.clear()  # SECURITY: new session on login (prevents session fixation)
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            session['role'] = user[4]
            flash(f'Welcome {user[1]}!', 'success')
            if user[4] == 'admin':
                return redirect('/admin')
            return redirect('/')

        conn.close()
        flash('Invalid credentials!', 'danger')  # same message whether the email or password was wrong

    return render_template('login.html')

@app.route('/search')
def search_rooms():
    checkin = request.args.get('checkin')
    checkout = request.args.get('checkout')

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT * FROM rooms WHERE available > 0")
    rooms = c.fetchall()
    conn.close()

    return render_template('search_rooms.html', rooms=rooms, checkin=checkin, checkout=checkout)

@app.route('/book', methods=['GET', 'POST'])
def book_room():
    if 'user_id' not in session:
        flash('Please login first!', 'warning')
        return redirect('/login')

    if request.method == 'POST':
        room_type = request.form.get('room_type', '')

        # SECURITY: validate everything on the server, never trust the form
        try:
            checkin = datetime.strptime(request.form['checkin'], '%Y-%m-%d').date()
            checkout = datetime.strptime(request.form['checkout'], '%Y-%m-%d').date()
            guests = int(request.form['guests'])
        except (KeyError, ValueError):
            flash('Please enter valid dates and number of guests.', 'danger')
            return redirect(url_for('book_room', room=room_type))

        if checkin < date.today():
            flash('Check-in date cannot be in the past.', 'danger')
            return redirect(url_for('book_room', room=room_type))
        if checkout <= checkin:
            flash('Check-out must be after check-in.', 'danger')
            return redirect(url_for('book_room', room=room_type))
        if not 1 <= guests <= MAX_GUESTS:
            flash(f'Guests must be between 1 and {MAX_GUESTS}.', 'danger')
            return redirect(url_for('book_room', room=room_type))

        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        # the price comes from the database, not from the browser
        c.execute("SELECT price FROM rooms WHERE type = ?", (room_type,))
        row = c.fetchone()
        if row is None:
            conn.close()
            flash('Unknown room type.', 'danger')
            return redirect('/search')

        # take a room only if one is still free (checked and updated in one statement)
        c.execute("UPDATE rooms SET available = available - 1 WHERE type = ? AND available > 0", (room_type,))
        if c.rowcount == 0:
            conn.close()
            flash('Sorry, that room type is fully booked.', 'danger')
            return redirect('/search')

        days = (checkout - checkin).days
        total = row[0] * days
        c.execute("INSERT INTO bookings (user_id, room_type, checkin, checkout, guests, total_price, booking_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (session['user_id'], room_type, checkin.isoformat(), checkout.isoformat(), guests, total, datetime.now()))
        conn.commit()
        conn.close()

        flash(f'Booking Confirmed! Total: ${total}', 'success')
        return redirect('/success')

    room_type = request.args.get('room')
    return render_template('book_room.html', room=room_type)

@app.route('/success')
def success():
    return render_template('success.html')

@app.route('/admin')
def admin():
    if session.get('role') != 'admin':
        flash('Access Denied!', 'danger')
        return redirect('/')

    conn = sqlite3.connect('database.db')
    c = conn.cursor()
    c.execute("SELECT * FROM bookings ORDER BY id DESC")
    bookings = c.fetchall()
    c.execute("SELECT * FROM rooms")
    rooms = c.fetchall()
    conn.close()

    return render_template('admin_dashboard.html', bookings=bookings, rooms=rooms)

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'info')
    return redirect('/')

if __name__ == '__main__':
    init_db()
    # SECURITY: the debugger can run code, so it is off unless FLASK_DEBUG=1
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')

# app.py - Online Hotel Booking System (Python Flask)
from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'is201_hotel_project_2025'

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
    
    # Default admin
    c.execute("INSERT OR IGNORE INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
              ('Admin', 'admin@ohbs.com', 'admin123', 'admin'))
    
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        confirm = request.form['confirm']
        
        if password != confirm:
            flash('Passwords do not match!', 'danger')
            return redirect('/register')
        if len(password) < 6:
            flash('Password must be at least 6 characters!', 'danger')
            return redirect('/register')
        
        try:
            conn = sqlite3.connect('database.db')
            c = conn.cursor()
            c.execute("INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                      (name, email, password))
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
        email = request.form['email']
        password = request.form['password']
        
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE email = ? AND password = ?", (email, password))
        user = c.fetchone()
        conn.close()
        
        if user:
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            session['role'] = user[4]
            flash(f'Welcome {user[1]}!', 'success')
            if user[4] == 'admin':
                return redirect('/admin')
            return redirect('/')
        else:
            flash('Invalid credentials!', 'danger')
    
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
        room_type = request.form['room_type']
        checkin = request.form['checkin']
        checkout = request.form['checkout']
        guests = request.form['guests']
        
        # Simple price calculation
        prices = {'Single Room':80, 'Double Room':120, 'Deluxe Suite':250, 'Family Room':180}
        days = (datetime.strptime(checkout, '%Y-%m-%d') - datetime.strptime(checkin, '%Y-%m-%d')).days
        total = prices[room_type] * days
        
        conn = sqlite3.connect('database.db')
        c = conn.cursor()
        c.execute("INSERT INTO bookings (user_id, room_type, checkin, checkout, guests, total_price, booking_date) VALUES (?, ?, ?, ?, ?, ?, ?)",
                  (session['user_id'], room_type, checkin, checkout, guests, total, datetime.now()))
        c.execute("UPDATE rooms SET available = available - 1 WHERE type = ?", (room_type,))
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
    app.run(debug=True)
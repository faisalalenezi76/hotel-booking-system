# Paradise Hotel: Online Hotel Booking System

A web application for a fictional hotel. Guests can create an account, browse available rooms and book a stay, with the price worked out from the number of nights. An administrator gets a dashboard showing room availability and all bookings.

I built it with **Python and Flask** for **IS201** while studying Information Systems / Cybersecurity at Prince Sultan University.

![Home page](screenshots/home.png)

---

## Features

**Guests**
- **Register and log in** with a password confirmation check and a minimum length rule
- **Browse rooms** with price per night and how many rooms of each type are free
- **Book a room** by choosing check-in and check-out dates and the number of guests. The total is calculated automatically (nights × nightly rate).
- **Booking confirmation** page with flash messages throughout the app

**Administrator**
- **Role-based access:** only accounts with the `admin` role can open `/admin`. Everyone else is redirected with "Access Denied".
- **Dashboard** showing live room availability and the most recent bookings

**Under the hood**
- **Session-based authentication** with Flask's signed session cookie
- **SQLite database** created automatically on first run, with sample room types
- **Parameterized SQL queries** everywhere, which prevents SQL injection
- **Jinja2 template inheritance:** every page extends one `base.html` layout with a shared header, navbar, breadcrumb and footer
- Responsive layout with **Bootstrap 5**

## Screenshots

| Search rooms | Book a room |
|---|---|
| ![Search](screenshots/search.png) | ![Book](screenshots/book.png) |

| Admin dashboard | Register |
|---|---|
| ![Admin](screenshots/admin.png) | ![Register](screenshots/register.png) |

## Tech stack

| Layer | Technology |
|---|---|
| Back end | Python 3, Flask |
| Database | SQLite (`sqlite3` standard library) |
| Templates | Jinja2 |
| Front end | HTML, Bootstrap 5.3 |

## Routes

| Route | Method | Access | What it does |
|---|---|---|---|
| `/` | GET | Everyone | Home page |
| `/register` | GET, POST | Everyone | Create an account |
| `/login` | GET, POST | Everyone | Log in (admins are sent to the dashboard) |
| `/search` | GET | Everyone | List rooms that are still available |
| `/book` | GET, POST | Logged-in users | Book a room and save the booking |
| `/success` | GET | Everyone | Booking confirmation |
| `/admin` | GET | Admin only | Room status and recent bookings |
| `/logout` | GET | Logged-in users | Clear the session |

## Database

The app creates `database.db` the first time it runs:

- **`users`**: id, name, email (unique), password, role (`user` / `admin`)
- **`rooms`**: room type, nightly price, number available. Seeded with Single ($80), Double ($120), Family ($180) and Deluxe Suite ($250).
- **`bookings`**: user, room type, check-in, check-out, guests, total price, booking time

## Project structure

```
hotel-booking-system/
├── app.py                 Flask app: database setup, routes, auth and booking logic
├── requirements.txt
├── templates/             Jinja2 pages (all extend base.html)
│   ├── base.html
│   ├── index.html, search_rooms.html, book_room.html, success.html
│   ├── login.html, register.html
│   └── admin_dashboard.html
├── static/                logo.png, style.css
└── screenshots/           Images used in this README
```

## Run it locally

**Requirements:** Python 3.9+

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000**.

A demo admin account is created automatically: **`admin@ohbs.com` / `admin123`**. It exists for local testing only (see the security notes below).

## Security review

I'm studying cybersecurity, so I went back over this project as if I were testing someone else's application. Here is what holds up and what I would fix.

**What's already done right**
- **No SQL injection.** Every query uses `?` placeholders instead of putting user input into SQL strings.
- **Server-side access control.** `/book` checks for a logged-in session and `/admin` checks the role on the server, not just by hiding links.
- **Signed sessions.** Flask signs the session cookie, so a user can't simply edit it to become an admin without the secret key.

**What I would fix before real use**

| Issue | Risk | Fix |
|---|---|---|
| **Passwords stored in plain text** | Anyone who gets the database file can read every user's password, which people often reuse elsewhere. | Hash with `werkzeug.security.generate_password_hash` / `check_password_hash` (or bcrypt/argon2) and look the user up by email only. |
| **Hard-coded `secret_key`** | Anyone who reads the source can forge a session cookie with `role = admin`. | Load a long random key from an environment variable (`os.environ["SECRET_KEY"]`). |
| **Default admin `admin123`** | A well-known default credential. | Create the admin with a setup command or an environment variable and force a strong password. |
| **`debug=True`** | Flask's interactive debugger allows code execution if the app is ever reachable by others. | Turn debug off outside development and run behind a production server (gunicorn / waitress). |
| **No CSRF tokens** | Another site could make a logged-in user submit a booking without knowing it. | Add Flask-WTF `CSRFProtect`. |
| **Booking input isn't validated** | A check-out date before check-in gives a negative total. An unknown room type crashes the request. Availability can drop below zero. | Validate dates and room type on the server, and check `available > 0` in the same `UPDATE` statement. |
| **No login rate limiting** | Passwords can be brute-forced. | Add Flask-Limiter and lock accounts after repeated failures. |

---

*Course project for IS201 at Prince Sultan University. Paradise Hotel is fictional.*

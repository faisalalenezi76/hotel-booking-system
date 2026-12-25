# Paradise Hotel: Online Hotel Booking System

A web application for a fictional hotel. Guests can create an account, browse available rooms and book a stay, with the price worked out from the number of nights. An administrator gets a dashboard showing room availability and all bookings.

I built it with **Python and Flask** for **IS201** while studying Information Systems / Cybersecurity at Prince Sultan University.

📄 **Project documents:** [Project report (PDF)](docs/IS201-Project-Report.pdf) · [Presentation slides (PDF)](docs/IS201-Presentation.pdf). They cover the problem statement, objectives, current vs proposed system, and the system design diagrams.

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
- **Session-based authentication** with Flask's signed session cookie, and **salted password hashing** (Werkzeug scrypt)
- **CSRF protection** on every form, plus server-side validation of all booking input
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
├── docs/                  IS201 project report and presentation (PDF)
└── screenshots/           Images used in this README
```

## Run it locally

**Requirements:** Python 3.9+

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000**.

On the first run the terminal prints a **randomly generated admin password** (shown only once):

```
[setup] Admin account created: admin@ohbs.com / <random password>  (shown only once)
```

Optional environment variables:

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Key that signs session cookies. Set a long random value in any shared or deployed setup. Without it, a new random key is made each time the server starts. |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Choose the admin account instead of getting a random password |
| `FLASK_DEBUG=1` | Turn on Flask's debugger, for local development only |

## Security review and fixes

I'm studying cybersecurity, so after finishing the course version I reviewed the app as if I were testing someone else's code, then fixed what I found. The first commit is the original course submission. The **"Security fixes"** commit holds the changes, so you can compare them on GitHub.

**Already right in the original**
- **No SQL injection.** Every query uses `?` placeholders instead of putting user input into SQL strings.
- **Server-side access control.** `/book` checks for a logged-in session and `/admin` checks the role on the server.

**Found and fixed**

| Issue in the original | Risk | What I changed |
|---|---|---|
| **Passwords stored in plain text** | Anyone who gets the database file can read every password, and people often reuse passwords elsewhere. | Passwords are stored as **salted scrypt hashes** (`generate_password_hash`). Login looks the user up by email and checks the hash. Old plain-text rows still work and are **upgraded to a hash automatically** at the next login. |
| **Hard-coded `secret_key`** | Anyone who reads the source can forge a session cookie with `role = admin`. | The key comes from the `SECRET_KEY` environment variable, or a random key is made at startup. The session cookie is also `HttpOnly` and `SameSite=Lax`. |
| **Default admin `admin123`** | A well-known default password. | The admin password comes from `ADMIN_PASSWORD` or is randomly generated and printed once. |
| **`debug=True`** | Flask's interactive debugger allows code execution if the app is ever reachable by others. | Debug is off unless `FLASK_DEBUG=1` is set. |
| **No CSRF tokens** | Another website could make a logged-in user submit a booking without knowing it. | Every form carries a random per-session token. Any POST without the matching token gets `400 Bad Request` (checked with a constant-time comparison). |
| **Booking input not validated** | A check-out before check-in gave a negative total. An unknown room type crashed the request. Availability could go below zero. | Dates, guest count and room type are checked on the server. The price is read from the database instead of a hard-coded list. A room is taken with `UPDATE ... WHERE available > 0`, so it can't be overbooked. |
| **Session kept across login** | Session fixation | The session is cleared and rebuilt at login. |
| **Admin link shown to every user** | Advertises the admin page | The link only appears for admins. The server-side check was already there. |

Minimum password length also went from 6 to 8 characters.

I checked the fixes with an automated test run in a scratch copy, 24 checks in total. It covered legacy-password login and upgrade, rejected CSRF tokens, the old `admin123` no longer working, every booking validation rule, and refusing a fully booked room.

**Still to do before real deployment**
- **Login rate limiting / account lockout** (for example Flask-Limiter) against password guessing
- Run behind a production server (waitress / gunicorn) with **HTTPS**, and set `SESSION_COOKIE_SECURE=True`
- Per-date room availability. Rooms are currently counted as a single pool rather than per night.

---

*Course project for IS201 at Prince Sultan University. Paradise Hotel is fictional.*

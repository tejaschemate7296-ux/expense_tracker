# Expense Tracking & Budget Management System

A FastAPI-powered budgeting platform with JWT authentication. Users can
record expenses, categorize transactions, set monthly budgets, generate
reports, and visualize spending trends through a dashboard.

**This version uses ZERO JavaScript.** Every page is rendered on the
server with Jinja2, and every action (login, adding an expense, deleting,
setting a budget, changing the report month) happens through a plain
HTML `<form>` that submits to the server and the server sends back a new
page. There are no `<script>` tags anywhere in this project.

## How JWT Authentication Works Without JavaScript

Normally a JWT is stored in the browser using JavaScript (`localStorage`)
and attached to requests in an `Authorization` header. Since this project
has no JavaScript, the **server** stores the JWT inside a secure,
`httponly` browser cookie when you log in. The browser then sends that
cookie back automatically on every request — no JavaScript needed for
that part, it's built into how cookies work. The server reads the cookie,
decodes the JWT, and checks who is logged in, exactly the same way it
would check an `Authorization` header.

## Project Structure

```
expense_tracker/
├── main.py              # FastAPI app: all page + form routes
├── database.py           # SQLite functions (no ORM, plain SQL)
├── auth.py                # Password hashing + JWT token helpers
├── requirements.txt
├── templates/              # HTML pages (Jinja2, all the logic for
│   │                         loops, bars, tables happens here in Python)
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── expenses.html
│   ├── budgets.html
│   └── reports.html
└── static/
    └── style.css           # plain CSS, no JS file at all
```

## How to Run

1. Install the requirements (use `--break-system-packages` if your pip asks for it):
   ```
   pip install -r requirements.txt
   ```

2. Start the server from inside the `expense_tracker` folder:
   ```
   uvicorn main:app --reload
   ```

3. Open your browser at:
   ```
   http://127.0.0.1:8000
   ```

4. Register a new account, log in, and start adding expenses and budgets.

A file called `expense_tracker.db` is created automatically the first
time you run the app — that is your SQLite database, no setup needed.

## How It Works (quick overview)

- **Registration / Login**: passwords are hashed with `hashlib.sha256`
  (simple, easy to understand for a student project — for a real
  production app you would use something like bcrypt with salting).
- **JWT Authentication via cookie**: after a successful login, the server
  creates a JWT with `auth.create_token()` and puts it in a cookie called
  `token`. Every protected page calls `get_logged_in_user()` in `main.py`,
  which reads that cookie, decodes the JWT, and looks up the user. If
  there is no valid token, the page redirects back to the login screen.
- **Expenses**: stored in the `expenses` table (amount, category,
  description, date) tied to the logged-in user. Adding/deleting an
  expense is a normal HTML form `POST` that redirects back to the
  expenses page afterward.
- **Budgets**: stored in the `budgets` table per category, per month.
  You pick a month using the native `<input type="month">` picker (a
  built-in HTML feature, no JS needed) and submit a `GET` form to view it.
- **Dashboard / Reports**: `build_summary()` in `main.py` adds up
  spending per category for a chosen month and compares it against the
  budget for that category — all done in plain Python (loops and
  if/else, no list comprehensions). The result is passed straight into
  the Jinja2 template, which calculates the bar width as a percentage
  and draws it with a plain `<div>` and inline `style="width: X%"` — no
  charting library, no JavaScript.

## Notes for Your Report / Demo

- This is a proof-of-concept / academic project, not a production system.
- Password hashing is simplified (no salting) for readability.
- The JWT `SECRET_KEY` in `auth.py` should be changed and kept private
  for any real deployment.
- Because there is no JavaScript, things like "auto-refresh" or
  "instant" feedback aren't available — every action causes a full page
  reload, which is expected and fine for this kind of project.

# database.py
# This file handles all the SQLite database work.
# We use plain SQL (no fancy ORM) so it is easy to read and follow.

import sqlite3

DB_NAME = "expense_tracker.db"


def get_connection():
    # Opens a new connection to the database file.
    conn = sqlite3.connect(DB_NAME)
    return conn


def init_db():
    # Creates the tables if they do not already exist.
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            date TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            month TEXT NOT NULL,
            amount REAL NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ---------------- USER FUNCTIONS ----------------

def create_user(username, password_hash):
    # Returns True if the user was created, False if the username is taken.
    conn = get_connection()
    cursor = conn.cursor()
    success = True
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        success = False
    conn.close()
    return success


def get_user_by_username(username):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, password_hash FROM users WHERE username = ?",
        (username,)
    )
    row = cursor.fetchone()
    conn.close()

    if row is None:
        return None

    user = {"id": row[0], "username": row[1], "password_hash": row[2]}
    return user


# ---------------- EXPENSE FUNCTIONS ----------------

def add_expense(user_id, amount, category, description, date):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO expenses (user_id, amount, category, description, date) VALUES (?, ?, ?, ?, ?)",
        (user_id, amount, category, description, date)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def get_expenses(user_id, month=None):
    # If month is given (format "YYYY-MM"), only return expenses from that month.
    conn = get_connection()
    cursor = conn.cursor()

    if month:
        cursor.execute(
            "SELECT id, amount, category, description, date FROM expenses "
            "WHERE user_id = ? AND date LIKE ? ORDER BY date DESC",
            (user_id, month + "%")
        )
    else:
        cursor.execute(
            "SELECT id, amount, category, description, date FROM expenses "
            "WHERE user_id = ? ORDER BY date DESC",
            (user_id,)
        )

    rows = cursor.fetchall()
    conn.close()

    expenses = []
    for row in rows:
        expense = {
            "id": row[0],
            "amount": row[1],
            "category": row[2],
            "description": row[3],
            "date": row[4]
        }
        expenses.append(expense)

    return expenses


def delete_expense(expense_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, user_id)
    )
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


# ---------------- BUDGET FUNCTIONS ----------------

def set_budget(user_id, category, month, amount):
    conn = get_connection()
    cursor = conn.cursor()

    # check if a budget already exists for this user/category/month
    cursor.execute(
        "SELECT id FROM budgets WHERE user_id = ? AND category = ? AND month = ?",
        (user_id, category, month)
    )
    existing = cursor.fetchone()

    if existing:
        cursor.execute(
            "UPDATE budgets SET amount = ? WHERE id = ?",
            (amount, existing[0])
        )
    else:
        cursor.execute(
            "INSERT INTO budgets (user_id, category, month, amount) VALUES (?, ?, ?, ?)",
            (user_id, category, month, amount)
        )

    conn.commit()
    conn.close()


def get_budgets(user_id, month):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT category, amount FROM budgets WHERE user_id = ? AND month = ?",
        (user_id, month)
    )
    rows = cursor.fetchall()
    conn.close()

    budgets = {}
    for row in rows:
        budgets[row[0]] = row[1]

    return budgets

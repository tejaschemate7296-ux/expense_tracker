# main.py
# This is the main FastAPI application.
# There is NO JavaScript anywhere in this project. Every page is rendered
# by the server (using Jinja2 templates), and every action (login, adding
# an expense, deleting, setting a budget) happens through a plain HTML
# <form> that submits to the server and gets redirected to a new page.
#
# JWT authentication still happens - but since there is no JavaScript to
# store the token in localStorage, the server stores the JWT inside a
# secure browser cookie instead. The browser sends that cookie back
# automatically on every request, and the server reads and checks it.

from fastapi import FastAPI, Request, Form
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse
from typing import Optional
import datetime

import database
import auth

app = FastAPI(title="Expense Tracking & Budget Management System")

# create the database tables (if they don't exist yet) when the app starts
database.init_db()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# the list of expense categories used across the app
CATEGORIES = ["Food", "Transport", "Bills", "Entertainment", "Shopping", "Health", "Other"]


# ---------------- Helper: figure out who is logged in (reads the cookie) ----------------

def get_logged_in_user(request: Request):
    token = request.cookies.get("token")
    if token is None:
        return None

    username = auth.decode_token(token)
    if username is None:
        return None

    user = database.get_user_by_username(username)
    return user


# ---------------- Helper: build the dashboard / report numbers ----------------

def build_summary(user_id, month):
    expenses = database.get_expenses(user_id, month)
    budgets = database.get_budgets(user_id, month)

    # add up how much was spent in each category
    spending_by_category = {}
    total_spent = 0
    for expense in expenses:
        category = expense["category"]
        amount = expense["amount"]
        total_spent = total_spent + amount

        if category in spending_by_category:
            spending_by_category[category] = spending_by_category[category] + amount
        else:
            spending_by_category[category] = amount

    # add up the total budget across all categories
    total_budget = 0
    for category in budgets:
        total_budget = total_budget + budgets[category]

    # collect every category that has either spending or a budget
    all_categories = list(spending_by_category.keys())
    for category in budgets:
        if category not in all_categories:
            all_categories.append(category)

    breakdown = []
    for category in all_categories:
        spent = 0
        if category in spending_by_category:
            spent = spending_by_category[category]

        budget_amount = 0
        if category in budgets:
            budget_amount = budgets[category]

        percent = 0
        if budget_amount > 0:
            percent = (spent / budget_amount) * 100
        if percent > 100:
            percent = 100

        is_over = False
        if budget_amount > 0 and spent > budget_amount:
            is_over = True

        breakdown.append({
            "category": category,
            "spent": spent,
            "budget": budget_amount,
            "percent": percent,
            "is_over": is_over
        })

    summary = {
        "total_spent": total_spent,
        "total_budget": total_budget,
        "remaining": total_budget - total_spent,
        "breakdown": breakdown,
        "expenses": expenses,
        "recent_expenses": expenses[:5]
    }
    return summary


# ---------------- LOGIN ----------------

@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    user = get_logged_in_user(request)
    if user is not None:
        return RedirectResponse(url="/dashboard", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"error": None})


@app.post("/login")
def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    db_user = database.get_user_by_username(username)

    if db_user is None or not auth.verify_password(password, db_user["password_hash"]):
        return templates.TemplateResponse(request, "login.html", {"error": "Invalid username or password"})

    token = auth.create_token(username)

    response = RedirectResponse(url="/dashboard", status_code=303)
    response.set_cookie(key="token", value=token, httponly=True, max_age=24 * 60 * 60)
    return response


# ---------------- REGISTER ----------------

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request, "register.html", {"error": None, "success": None})


@app.post("/register")
def register_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    password_hash = auth.hash_password(password)
    success = database.create_user(username, password_hash)

    if not success:
        return templates.TemplateResponse(request, "register.html", {"error": "That username is already taken", "success": None})

    return templates.TemplateResponse(request, "register.html", {"error": None, "success": "Account created! You can log in now."})


# ---------------- LOGOUT ----------------

@app.get("/logout")
def logout():
    response = RedirectResponse(url="/", status_code=303)
    response.delete_cookie("token")
    return response


# ---------------- DASHBOARD ----------------

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request):
    user = get_logged_in_user(request)
    if user is None:
        return RedirectResponse(url="/", status_code=303)

    month = datetime.date.today().strftime("%Y-%m")
    summary = build_summary(user["id"], month)

    return templates.TemplateResponse(request, "dashboard.html", {
        "month": month,
        "total_spent": summary["total_spent"],
        "total_budget": summary["total_budget"],
        "remaining": summary["remaining"],
        "breakdown": summary["breakdown"],
        "recent_expenses": summary["recent_expenses"],
        "username": user["username"]
    })


# ---------------- EXPENSES ----------------

@app.get("/expenses", response_class=HTMLResponse)
def expenses_page(request: Request, month: Optional[str] = None):
    user = get_logged_in_user(request)
    if user is None:
        return RedirectResponse(url="/", status_code=303)

    if month is None:
        month = datetime.date.today().strftime("%Y-%m")

    # default the "add expense" date field to the 1st of the selected month
    # (so adding an expense while viewing a past month doesn't accidentally
    # default to today's date, which could land it in the wrong month)
    today = datetime.date.today().strftime("%Y-%m-%d")
    if month == datetime.date.today().strftime("%Y-%m"):
        default_date = today
    else:
        default_date = month + "-01"

    expenses = database.get_expenses(user["id"], month)

    return templates.TemplateResponse(request, "expenses.html", {
        "categories": CATEGORIES,
        "expenses": expenses,
        "today": default_date,
        "month": month
    })


@app.post("/expenses/add")
def add_expense_submit(
    request: Request,
    amount: float = Form(...),
    category: str = Form(...),
    description: str = Form(""),
    date: str = Form(...),
    month: str = Form(...)
):
    user = get_logged_in_user(request)
    if user is None:
        return RedirectResponse(url="/", status_code=303)

    database.add_expense(user["id"], amount, category, description, date)
    return RedirectResponse(url="/expenses?month=" + month, status_code=303)


@app.post("/expenses/delete/{expense_id}")
def delete_expense_submit(request: Request, expense_id: int, month: str = Form(...)):
    user = get_logged_in_user(request)
    if user is None:
        return RedirectResponse(url="/", status_code=303)

    database.delete_expense(expense_id, user["id"])
    return RedirectResponse(url="/expenses?month=" + month, status_code=303)


# ---------------- BUDGETS ----------------

@app.get("/budgets", response_class=HTMLResponse)
def budgets_page(request: Request, month: Optional[str] = None):
    user = get_logged_in_user(request)
    if user is None:
        return RedirectResponse(url="/", status_code=303)

    if month is None:
        month = datetime.date.today().strftime("%Y-%m")

    budgets = database.get_budgets(user["id"], month)

    return templates.TemplateResponse(request, "budgets.html", {
        "categories": CATEGORIES,
        "budgets": budgets,
        "month": month
    })


@app.post("/budgets/save")
def save_budget_submit(
    request: Request,
    category: str = Form(...),
    month: str = Form(...),
    amount: float = Form(...)
):
    user = get_logged_in_user(request)
    if user is None:
        return RedirectResponse(url="/", status_code=303)

    database.set_budget(user["id"], category, month, amount)
    return RedirectResponse(url="/budgets?month=" + month, status_code=303)


# ---------------- REPORTS ----------------

@app.get("/reports", response_class=HTMLResponse)
def reports_page(request: Request, month: Optional[str] = None):
    user = get_logged_in_user(request)
    if user is None:
        return RedirectResponse(url="/", status_code=303)

    if month is None:
        month = datetime.date.today().strftime("%Y-%m")

    summary = build_summary(user["id"], month)

    return templates.TemplateResponse(request, "reports.html", {
        "month": month,
        "total_spent": summary["total_spent"],
        "total_budget": summary["total_budget"],
        "remaining": summary["remaining"],
        "breakdown": summary["breakdown"],
        "expenses": summary["expenses"]
    })

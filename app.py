from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime
import pandas as pd
from flask import send_file
import io

app = Flask(__name__)

DB = "company.db"

# ---------------- DATABASE INIT ----------------
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    # Owners
    c.execute("""
        CREATE TABLE IF NOT EXISTS owners (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)

    # Investments
    c.execute("""
        CREATE TABLE IF NOT EXISTS investments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER,
            amount REAL,
            reason TEXT,
            date TEXT,
            FOREIGN KEY(owner_id) REFERENCES owners(id)
        )
    """)

    # Expenses
    c.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL,
            category TEXT,
            reason TEXT,
            date TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------- DASHBOARD ----------------
@app.route("/")
def dashboard():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("SELECT SUM(amount) FROM investments")
    total_invest = c.fetchone()[0] or 0

    c.execute("SELECT SUM(amount) FROM expenses")
    total_expense = c.fetchone()[0] or 0

    profit = total_invest - total_expense

    c.execute("SELECT COUNT(*) FROM owners")
    owner_count = c.fetchone()[0] or 1

    share = profit / owner_count if owner_count > 0 else 0

    conn.close()
    return render_template("dashboard.html",
                           total_invest=total_invest,
                           total_expense=total_expense,
                           profit=profit,
                           share=share)

# ---------------- OWNERS ----------------
@app.route("/owners")
def owners():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM owners")
    owners_list = c.fetchall()
    conn.close()
    return render_template("owners.html", owners=owners_list)

@app.route("/owners/add", methods=["GET", "POST"])
def owners_add():
    if request.method == "POST":
        name = request.form["name"]
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("INSERT INTO owners(name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
        return redirect(url_for("owners"))
    return render_template("owner_add.html")

@app.route("/owners/edit/<int:owner_id>", methods=["GET", "POST"])
def owners_edit(owner_id):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM owners WHERE id=?", (owner_id,))
    owner = c.fetchone()

    if request.method == "POST":
        new_name = request.form["name"]
        c.execute("UPDATE owners SET name=? WHERE id=?", (new_name, owner_id))
        conn.commit()
        conn.close()
        return redirect(url_for("owners"))

    conn.close()
    return render_template("owner_edit.html", owner=owner)

@app.route("/owners/delete/<int:owner_id>", methods=["POST"])
def owners_delete(owner_id):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    # Prevent deletion if owner has investments
    c.execute("SELECT COUNT(*) FROM investments WHERE owner_id=?", (owner_id,))
    if c.fetchone()[0] > 0:
        conn.close()
        return redirect(url_for("owners"))
    c.execute("DELETE FROM owners WHERE id=?", (owner_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("owners"))

# ---------------- INVESTMENTS ----------------
@app.route("/investments")
def investments():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("""
        SELECT investments.id, owners.name, investments.amount, investments.reason, investments.date
        FROM investments
        JOIN owners ON owners.id = investments.owner_id
    """)
    rows = c.fetchall()
    conn.close()
    return render_template("investments.html", investments=rows)

@app.route("/investments/add", methods=["GET", "POST"])
def investments_add():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM owners")
    owners_list = c.fetchall()
    conn.close()

    if request.method == "POST":
        owner_id = request.form["owner_id"]
        amount = request.form["amount"]
        reason = request.form["reason"]
        date = request.form["date"]
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("INSERT INTO investments(owner_id, amount, reason, date) VALUES (?, ?, ?, ?)",
                  (owner_id, amount, reason, date))
        conn.commit()
        conn.close()
        return redirect(url_for("investments"))
    return render_template("invest_add.html", owners=owners_list)

@app.route("/investments/edit/<int:id>", methods=["GET", "POST"])
def investments_edit(id):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM owners")
    owners_list = c.fetchall()
    c.execute("SELECT * FROM investments WHERE id=?", (id,))
    inv = c.fetchone()

    if request.method == "POST":
        owner_id = request.form["owner_id"]
        amount = request.form["amount"]
        reason = request.form["reason"]
        date = request.form["date"]
        c.execute("UPDATE investments SET owner_id=?, amount=?, reason=?, date=? WHERE id=?",
                  (owner_id, amount, reason, date, id))
        conn.commit()
        conn.close()
        return redirect(url_for("investments"))

    conn.close()
    return render_template("invest_edit.html", investment=inv, owners=owners_list)

@app.route("/investments/delete/<int:id>", methods=["POST"])
def investments_delete(id):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("DELETE FROM investments WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect(url_for("investments"))

# ---------------- EXPENSES ----------------
@app.route("/expenses")
def expenses():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM expenses")
    rows = c.fetchall()
    conn.close()
    return render_template("expenses.html", expenses=rows)

@app.route("/expenses/add", methods=["GET", "POST"])
def expenses_add():
    if request.method == "POST":
        amount = request.form["amount"]
        category = request.form["category"]
        reason = request.form["reason"]
        date = request.form["date"]
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("INSERT INTO expenses(amount, category, reason, date) VALUES (?, ?, ?, ?)",
                  (amount, category, reason, date))
        conn.commit()
        conn.close()
        return redirect(url_for("expenses"))
    return render_template("expense_add.html")

# ---------------- REPORT ----------------
@app.route("/report")
def report():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("SELECT SUM(amount) FROM investments")
    total_invest = c.fetchone()[0] or 0

    c.execute("SELECT SUM(amount) FROM expenses")
    total_expense = c.fetchone()[0] or 0

    profit = total_invest - total_expense

    c.execute("SELECT * FROM owners")
    owners_list = c.fetchall()
    owner_count = len(owners_list)
    share = profit / owner_count if owner_count > 0 else 0

    conn.close()
    return render_template("report.html", owners=owners_list, profit=profit, share=share)

@app.route("/export/investments")
def export_investments():
    conn = sqlite3.connect(DB)
    df = pd.read_sql_query("""
        SELECT investments.id, owners.name as Owner, investments.amount, investments.reason, investments.date
        FROM investments
        JOIN owners ON owners.id = investments.owner_id
    """, conn)
    conn.close()

    output = io.BytesIO()
    df.to_excel(output, index=False, engine='openpyxl')
    output.seek(0)
    return send_file(output, download_name="investments.xlsx", as_attachment=True)

# ---------------- EXPORT EXPENSES ----------------
@app.route("/export/expenses")
def export_expenses():
    conn = sqlite3.connect(DB)
    df = pd.read_sql_query("SELECT * FROM expenses", conn)
    conn.close()

    output = io.BytesIO()
    df.to_excel(output, index=False, engine='openpyxl')
    output.seek(0)
    return send_file(output, download_name="expenses.xlsx", as_attachment=True)

# ---------------- EXPORT REPORT ----------------
@app.route("/export/report")
def export_report():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT SUM(amount) FROM investments")
    total_invest = c.fetchone()[0] or 0
    c.execute("SELECT SUM(amount) FROM expenses")
    total_expense = c.fetchone()[0] or 0
    profit = total_invest - total_expense

    c.execute("SELECT * FROM owners")
    owners_list = c.fetchall()
    owner_count = len(owners_list)
    share = profit / owner_count if owner_count > 0 else 0
    conn.close()

    # Create DataFrame
    data = [{"Owner": o[1], "Profit Share": share} for o in owners_list]
    df = pd.DataFrame(data)
    df.loc["Total"] = ["Total Profit", profit]

    output = io.BytesIO()
    df.to_excel(output, index=False, engine='openpyxl')
    output.seek(0)
    return send_file(output, download_name="report.xlsx", as_attachment=True)

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    app.run(debug=True)

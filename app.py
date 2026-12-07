from flask import Flask, render_template, request, redirect
from database import create_table, get_connection
from datetime import date

app = Flask(__name__)
create_table()


@app.route("/")
def home():
    conn = get_connection()

    transactions = conn.execute(
        "SELECT * FROM transactions ORDER BY id DESC"
    ).fetchall()

    income = conn.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='Income'"
    ).fetchone()[0] or 0

    expenses = conn.execute(
        "SELECT SUM(amount) FROM transactions WHERE type='Expense'"
    ).fetchone()[0] or 0

    current_month = date.today().strftime("%Y-%m")

    budget_row = conn.execute(
        "SELECT amount FROM budgets WHERE month=?",
        (current_month,)
    ).fetchone()

    budget = budget_row["amount"] if budget_row else 0

    monthly_expenses = conn.execute(
        """SELECT SUM(amount) FROM transactions
        WHERE type='Expense' AND date LIKE ?""",
        (current_month + "%",)
    ).fetchone()[0] or 0

    remaining_budget = budget - monthly_expenses

    conn.close()

    return render_template(
        "index.html",
        transactions=transactions,
        income=income,
        expenses=expenses,
        balance=income-expenses,
        budget=budget,
        monthly_expenses=monthly_expenses,
        remaining_budget=remaining_budget
    )


@app.route("/add", methods=["POST"])
def add_transaction():
    title = request.form["title"]
    amount = float(request.form["amount"])
    category = request.form["category"]
    transaction_type = request.form["type"]

    conn = get_connection()

    conn.execute(
        """INSERT INTO transactions
        (title, amount, category, type, date)
        VALUES (?, ?, ?, ?, ?)""",
        (title, amount, category,
         transaction_type, str(date.today()))
    )

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/set_budget", methods=["POST"])
def set_budget():
    amount = float(request.form["budget"])
    current_month = date.today().strftime("%Y-%m")

    conn = get_connection()

    conn.execute(
        """INSERT INTO budgets (amount, month)
        VALUES (?, ?)
        ON CONFLICT(month) DO UPDATE SET amount=excluded.amount""",
        (amount, current_month)
    )

    conn.commit()
    conn.close()

    return redirect("/")

@app.route("/delete/<int:id>")
def delete_transaction(id):
    conn = get_connection()

    conn.execute(
        "DELETE FROM transactions WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/")

@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_transaction(id):

    conn = get_connection()

    if request.method == "POST":
        title = request.form["title"]
        amount = float(request.form["amount"])
        category = request.form["category"]
        transaction_type = request.form["type"]

        conn.execute(
            """UPDATE transactions
            SET title=?, amount=?, category=?, type=?
            WHERE id=?""",
            (title, amount, category, transaction_type, id)
        )

        conn.commit()
        conn.close()
        return redirect("/")

    transaction = conn.execute(
        "SELECT * FROM transactions WHERE id=?", (id,)
    ).fetchone()

    conn.close()

    return render_template("edit.html", transaction=transaction)

if __name__ == "__main__":
    app.run(debug=True)
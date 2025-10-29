import json
from datetime import datetime
import matplotlib.pyplot as plt
import csv
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

# --- Load or initialize data ---
try:
    with open("expenses.json", "r") as file:
        expenses = json.load(file)
except FileNotFoundError:
    expenses = []

budgets = {}

# --- Date Parsing Function ---
def parse_date(date_str):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Date '{date_str}' is not in a recognized format")

# --- Core Functions ---
def save_expenses():
    with open("expenses.json", "w") as file:
        json.dump(expenses, file, indent=4)

def add_expense(amount, category, date_input, description):
    try:
        date_obj = parse_date(date_input)
        date = date_obj.strftime("%Y-%m-%d")
        week = date_obj.isocalendar()[1]
    except ValueError as ve:
        messagebox.showerror("Invalid Date", str(ve))
        return
    
    expense = {"amount": amount, "category": category, "date": date, "description": description, "week": week}
    expenses.append(expense)
    save_expenses()
    messagebox.showinfo("Success", f"Expense added for {category}")
    
    spent = sum(e['amount'] for e in expenses if e['category'] == category)
    if category in budgets and spent > budgets[category]:
        messagebox.showwarning("Budget Alert", f"You have exceeded your budget for '{category}'!")
    
    refresh_expense_table()

def delete_expense(selected_index):
    if selected_index is not None:
        removed = expenses.pop(selected_index)
        save_expenses()
        messagebox.showinfo("Deleted", f"Deleted expense: {removed['description']}")
        refresh_expense_table()

def refresh_expense_table():
    for row in expense_table.get_children():
        expense_table.delete(row)
    for i, e in enumerate(expenses):
        week = e.get("week", parse_date(e["date"]).isocalendar()[1])
        expense_table.insert("", "end", iid=i, values=(e["date"], e["category"], e["amount"], e["description"], week))

# --- Summary Functions ---
def get_summary(period_type, month=None, year=None, week=None):
    summary = {}
    for e in expenses:
        try:
            e_date = parse_date(e['date'])
        except ValueError:
            continue
        e_week = e.get("week", e_date.isocalendar()[1])
        if period_type == 'monthly' and e_date.month == month and e_date.year == year:
            summary[e['category']] = summary.get(e['category'], 0) + e['amount']
        elif period_type == 'yearly' and e_date.year == year:
            summary[e['category']] = summary.get(e['category'], 0) + e['amount']
        elif period_type == 'weekly' and e_week == week and e_date.year == year:
            summary[e['category']] = summary.get(e['category'], 0) + e['amount']
    return summary

def plot_summary(summary, title="Expense Summary"):
    if not summary:
        messagebox.showinfo("No Data", "No expenses found for the selected period")
        return
    categories = list(summary.keys())
    amounts = list(summary.values())
    
    # Bar Chart
    plt.figure(figsize=(8,4))
    plt.bar(categories, amounts, color='skyblue')
    plt.title(title)
    plt.xlabel("Category")
    plt.ylabel("Amount")
    plt.show()
    
    # Pie Chart
    plt.figure(figsize=(6,6))
    plt.pie(amounts, labels=categories, autopct='%1.1f%%', startangle=140)
    plt.title(title)
    plt.show()

# --- NEW: Monthly Report Table ---
def show_monthly_report():
    try:
        month = int(simpledialog.askstring("Input", "Enter month (1-12):"))
        year = int(simpledialog.askstring("Input", "Enter year (YYYY):"))
        summary = get_summary('monthly', month, year)
        if not summary:
            messagebox.showinfo("No Data", "No expenses found for this month.")
            return

        # Create new window for report
        report_window = tk.Toplevel(root)
        report_window.title(f"Monthly Report - {month}/{year}")
        report_window.geometry("500x400")

        tk.Label(report_window, text=f"Monthly Expense Report ({month}/{year})", font=("Arial", 14, "bold")).pack(pady=10)
        
        report_table = ttk.Treeview(report_window, columns=("Category", "Amount"), show="headings")
        report_table.heading("Category", text="Category")
        report_table.heading("Amount", text="Total Spent")
        report_table.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        total_spent = 0
        for category, amount in summary.items():
            report_table.insert("", "end", values=(category, f"₹{amount:.2f}"))
            total_spent += amount
        
        tk.Label(report_window, text=f"Total Spent: ₹{total_spent:.2f}", font=("Arial", 12, "bold")).pack(pady=10)
    except Exception as e:
        messagebox.showerror("Error", f"Invalid input: {e}")

# --- Chart Selector ---
def show_summary_chart(period_type):
    try:
        if period_type == 'monthly':
            month = int(simpledialog.askstring("Input", "Enter month (1-12):"))
            year = int(simpledialog.askstring("Input", "Enter year (YYYY):"))
            summary = get_summary('monthly', month, year)
            plot_summary(summary, f"Monthly Summary {month}/{year}")
        elif period_type == 'yearly':
            year = int(simpledialog.askstring("Input", "Enter year (YYYY):"))
            summary = get_summary('yearly', year=year)
            plot_summary(summary, f"Yearly Summary {year}")
        elif period_type == 'weekly':
            week = int(simpledialog.askstring("Input", "Enter week number (1-52):"))
            year = int(simpledialog.askstring("Input", "Enter year (YYYY):"))
            summary = get_summary('weekly', week=week, year=year)
            plot_summary(summary, f"Weekly Summary {week}/{year}")
    except Exception as e:
        messagebox.showerror("Error", f"Invalid input: {e}")

# --- Export Function ---
def export_to_csv(filename="expenses.csv"):
    with open(filename, "w", newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Date", "Category", "Amount", "Description", "Week"])
        for e in expenses:
            week = e.get("week", parse_date(e["date"]).isocalendar()[1])
            writer.writerow([e['date'], e['category'], e['amount'], e['description'], week])
    messagebox.showinfo("Exported", f"Expenses exported to {filename} successfully!")

# --- Budget Functions ---
def set_budget(category, amount):
    budgets[category] = amount
    messagebox.showinfo("Budget Set", f"Budget for '{category}' set to {amount}")

def check_budget():
    spent_per_category = {}
    for e in expenses:
        spent_per_category[e['category']] = spent_per_category.get(e['category'], 0) + e['amount']
    
    report = ""
    for cat, budget in budgets.items():
        spent = spent_per_category.get(cat, 0)
        remaining = budget - spent
        status = "Within budget" if remaining >= 0 else "Over budget!"
        report += f"{cat}: Spent={spent}, Budget={budget}, Remaining={remaining} -> {status}\n"
    messagebox.showinfo("Budget Report", report)

# --- GUI Setup ---
root = tk.Tk()
root.title("Personal Expense Tracker")
root.geometry("1050x650")

# Input Frame
input_frame = tk.Frame(root)
input_frame.pack(pady=10)

tk.Label(input_frame, text="Amount").grid(row=0, column=0, padx=5)
amount_entry = tk.Entry(input_frame)
amount_entry.grid(row=0, column=1, padx=5)

tk.Label(input_frame, text="Category").grid(row=0, column=2, padx=5)
category_entry = tk.Entry(input_frame)
category_entry.grid(row=0, column=3, padx=5)

tk.Label(input_frame, text="Date").grid(row=1, column=0, padx=5)
date_entry = tk.Entry(input_frame)
date_entry.grid(row=1, column=1, padx=5)

tk.Label(input_frame, text="Description").grid(row=1, column=2, padx=5)
desc_entry = tk.Entry(input_frame)
desc_entry.grid(row=1, column=3, padx=5)

tk.Label(input_frame, text="Week (optional)").grid(row=2, column=0, padx=5)
week_entry = tk.Entry(input_frame)
week_entry.grid(row=2, column=1, padx=5)

def add_button_click():
    try:
        amount = float(amount_entry.get())
        category = category_entry.get()
        description = desc_entry.get()
        week_input = week_entry.get().strip()
        
        if week_input:
            week = int(week_input)
            year = datetime.now().year
            date_obj = datetime.strptime(f'{year}-W{week}-1', "%Y-W%W-%w")
            date_input = date_obj.strftime("%Y-%m-%d")
        else:
            date_input = date_entry.get()
        
        add_expense(amount, category, date_input, description)
        
        amount_entry.delete(0, tk.END)
        category_entry.delete(0, tk.END)
        date_entry.delete(0, tk.END)
        desc_entry.delete(0, tk.END)
        week_entry.delete(0, tk.END)
        amount_entry.focus()
    except ValueError:
        messagebox.showerror("Error", "Invalid input. Please check amount, date, or week.")

add_btn = tk.Button(input_frame, text="Add Expense", command=add_button_click)
add_btn.grid(row=3, column=0, columnspan=4, pady=10)

# Expense Table
columns = ("Date", "Category", "Amount", "Description", "Week")
expense_table = ttk.Treeview(root, columns=columns, show='headings')
for col in columns:
    expense_table.heading(col, text=col)
expense_table.pack(pady=20, fill=tk.BOTH, expand=True)

# Buttons Frame
btn_frame = tk.Frame(root)
btn_frame.pack(pady=10)

tk.Button(btn_frame, text="Delete Selected", command=lambda: delete_expense(int(expense_table.selection()[0])) if expense_table.selection() else messagebox.showwarning("Warning", "No expense selected")).grid(row=0, column=0, padx=5)
tk.Button(btn_frame, text="Monthly Chart", command=lambda: show_summary_chart('monthly')).grid(row=0, column=1, padx=5)
tk.Button(btn_frame, text="Yearly Chart", command=lambda: show_summary_chart('yearly')).grid(row=0, column=2, padx=5)
tk.Button(btn_frame, text="Weekly Chart", command=lambda: show_summary_chart('weekly')).grid(row=0, column=3, padx=5)
tk.Button(btn_frame, text="Monthly Report", command=show_monthly_report).grid(row=0, column=4, padx=5)
tk.Button(btn_frame, text="Set Budget", command=lambda: set_budget(simpledialog.askstring("Category","Enter category:"), float(simpledialog.askstring("Budget","Enter amount:")))).grid(row=0, column=5, padx=5)
tk.Button(btn_frame, text="View Budget", command=check_budget).grid(row=0, column=6, padx=5)
tk.Button(btn_frame, text="Export CSV", command=export_to_csv).grid(row=0, column=7, padx=5)

refresh_expense_table()
amount_entry.focus()
root.mainloop()

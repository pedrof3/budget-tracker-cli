#!/usr/bin/env python3
"""
Personal Budget Tracker — A full-featured CLI app.
Data is stored in ~/.budget_tracker/data.json
"""

import json
import os
import sys
import csv
from datetime import datetime, date
from pathlib import Path
from uuid import uuid4

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.prompt import Prompt, Confirm
from rich import box

# ──────────────────────────────────────────────
#  Constants
# ──────────────────────────────────────────────
DATA_DIR = Path.home() / ".budget_tracker"
DATA_FILE = DATA_DIR / "data.json"

EXPENSE_CATEGORIES = [
    "Food & Dining",
    "Transport",
    "Housing & Rent",
    "Utilities",
    "Healthcare",
    "Entertainment",
    "Shopping",
    "Education",
    "Subscriptions",
    "Personal Care",
    "Travel",
    "Insurance",
    "Debt & Loans",
    "Gifts & Donations",
    "Other Expense",
]

INCOME_CATEGORIES = [
    "Salary",
    "Freelance",
    "Business",
    "Investments",
    "Rental Income",
    "Side Hustle",
    "Gifts Received",
    "Refund",
    "Other Income",
]

console = Console()

# ──────────────────────────────────────────────
#  Color helpers
# ──────────────────────────────────────────────
GREEN = "bold green"
RED = "bold red"
YELLOW = "bold yellow"
CYAN = "bold cyan"
DIM = "dim"
HEADER_BG = "blue"
HIGHLIGHT = "bold white on blue"


# ──────────────────────────────────────────────
#  Data layer
# ──────────────────────────────────────────────
def load_data() -> dict:
    """Load persisted data or return empty structure."""
    if not DATA_FILE.exists():
        return {"transactions": [], "budgets": {}}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, KeyError):
        console.print(f"[{RED}]⚠ Data file corrupted — starting fresh.[/{RED}]")
        return {"transactions": [], "budgets": {}}


def save_data(data: dict) -> None:
    """Persist data to disk."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# ──────────────────────────────────────────────
#  Utility
# ──────────────────────────────────────────────
def parse_amount(raw: str) -> float | None:
    """Parse a positive float from user input."""
    try:
        amt = float(raw.replace(",", ""))
        if amt <= 0:
            console.print(f"[{RED}]Amount must be greater than 0.[/{RED}]")
            return None
        return round(amt, 2)
    except ValueError:
        console.print(f"[{RED}]Invalid number.[/{RED}]")
        return None


def parse_date(raw: str) -> date | None:
    """Parse YYYY-MM-DD or return today."""
    if not raw.strip():
        return date.today()
    try:
        return datetime.strptime(raw.strip(), "%Y-%m-%d").date()
    except ValueError:
        console.print(f"[{RED}]Use YYYY-MM-DD format or leave empty for today.[/{RED}]")
        return None


def pick_category(categories: list[str]) -> str | None:
    """Let user pick from a numbered list; return the chosen string."""
    console.print()
    cols = 3
    for i, cat in enumerate(categories, 1):
        pad = " " * (4 - len(str(i)))
        suffix = "\n" if i % cols == 0 else "  "
        console.print(f"[{CYAN}]{i}{pad}[/{CYAN}]{cat}", end=suffix)
    console.print()

    raw = Prompt.ask(f"[{CYAN}]Choose number[{CYAN}]")
    try:
        idx = int(raw) - 1
        if 0 <= idx < len(categories):
            return categories[idx]
    except ValueError:
        pass
    console.print(f"[{RED}]Invalid choice.[/{RED}]")
    return None


def find_transaction(data: dict, tid: str) -> dict | None:
    for t in data["transactions"]:
        if t["id"] == tid:
            return t
    return None


def month_key(d: date) -> str:
    return f"{d.year}-{d.month:02d}"


# ──────────────────────────────────────────────
#  Actions
# ──────────────────────────────────────────────
def add_transaction(data: dict, ttype: str) -> None:
    """Add an income or expense transaction."""
    label = "💰 Income" if ttype == "income" else "💸 Expense"
    console.print(Panel(f"  Add {label}  ", style=HEADER_BG, box=box.DOUBLE))

    cats = INCOME_CATEGORIES if ttype == "income" else EXPENSE_CATEGORIES
    category = pick_category(cats)
    if category is None:
        return

    raw_amt = Prompt.ask(f"[{CYAN}]Amount")
    amount = parse_amount(raw_amt)
    if amount is None:
        return

    description = Prompt.ask(f"[{CYAN}]Description", default="—")
    raw_date = Prompt.ask(f"[{CYAN}]Date (YYYY-MM-DD)[{DIM}], enter for today[/{DIM}]")
    dt = parse_date(raw_date)
    if dt is None:
        return

    txn = {
        "id": str(uuid4())[:8],
        "type": ttype,
        "category": category,
        "amount": amount,
        "description": description,
        "date": dt.isoformat(),
    }
    data["transactions"].append(txn)
    save_data(data)
    sign = "+" if ttype == "income" else "-"
    color = GREEN if ttype == "income" else RED
    console.print(f"\n[{color}]✓ Added: {sign}{amount:.2f} — {category} ({dt})[/{color}]\n")


def view_transactions(data: dict) -> None:
    """Display transactions with optional filters."""
    console.print(Panel("  Transaction History  ", style=HEADER_BG, box=box.DOUBLE))

    filter_type = Prompt.ask(
        f"[{CYAN}]Filter by type[{DIM}] (income/expense/all)[/{DIM}]",
        default="all",
    ).strip().lower()
    if filter_type not in ("income", "expense", "all"):
        filter_type = "all"

    raw_month = Prompt.ask(
        f"[{CYAN}]Filter by month[{DIM}] (YYYY-MM or empty for all)[/{DIM}]",
        default="",
    ).strip()
    filter_cat = Prompt.ask(
        f"[{CYAN}]Filter by category[{DIM}] (empty for all)[/{DIM}]",
        default="",
    ).strip()

    txns = data["transactions"]
    if filter_type != "all":
        txns = [t for t in txns if t["type"] == filter_type]
    if raw_month:
        txns = [t for t in txns if t["date"][:7] == raw_month]
    if filter_cat:
        txns = [t for t in txns if filter_cat.lower() in t["category"].lower()]

    txns = sorted(txns, key=lambda t: t["date"], reverse=True)

    if not txns:
        console.print(f"[{YELLOW}]No transactions match your filters.[/{YELLOW}]\n")
        return

    table = Table(
        title=f"Showing {len(txns)} transaction(s)",
        box=box.ROUNDED,
        show_lines=False,
        title_style="bold",
    )
    table.add_column("ID", style=DIM, width=8)
    table.add_column("Date", style=CYAN, width=12)
    table.add_column("Type", width=8)
    table.add_column("Category", style="bold", width=20)
    table.add_column("Description", width=24)
    table.add_column("Amount", justify="right", width=12)

    for t in txns:
        color = GREEN if t["type"] == "income" else RED
        sign = "+" if t["type"] == "income" else "-"
        table.add_row(
            t["id"],
            t["date"],
            t["type"].upper(),
            t["category"],
            t["description"],
            f"[{color}]{sign}{t['amount']:.2f}[/{color}]",
        )

    console.print(table)
    _show_page_footer(txns)


def _show_page_footer(txns: list[dict]) -> None:
    """Show totals below the table."""
    income = sum(t["amount"] for t in txns if t["type"] == "income")
    expense = sum(t["amount"] for t in txns if t["type"] == "expense")
    console.print(
        f"  [{GREEN}]Income: +{income:.2f}[/{GREEN}]   "
        f"[{RED}]Expenses: -{expense:.2f}[/{RED}]   "
        f"[{'bold' if income - expense >= 0 else RED}]Net: {income - expense:+.2f}[/{'bold' if income - expense >= 0 else RED}]"
    )
    console.print()


def delete_transaction(data: dict) -> None:
    """Delete a transaction by its short ID."""
    console.print(Panel("  Delete Transaction  ", style=HEADER_BG, box=box.DOUBLE))

    tid = Prompt.ask(f"[{CYAN}]Enter transaction ID").strip()
    txn = find_transaction(data, tid)
    if txn is None:
        console.print(f"[{RED}]Transaction '{tid}' not found.[/{RED}]\n")
        return

    sign = "+" if txn["type"] == "income" else "-"
    console.print(
        f"  [{DIM}]{txn['date']} | {txn['category']} | {txn['description']} | "
        f"{sign}{txn['amount']:.2f}[/{DIM}]"
    )
    if Confirm.ask(f"[{RED}]Delete this transaction?[/{RED}]", default=False):
        data["transactions"] = [t for t in data["transactions"] if t["id"] != tid]
        save_data(data)
        console.print(f"[{GREEN}]✓ Deleted.[/{GREEN}]\n")
    else:
        console.print(f"[{DIM}]Cancelled.[/{DIM}]\n")


def show_summary(data: dict) -> None:
    """Overall balance summary."""
    console.print(Panel("  Budget Summary  ", style=HEADER_BG, box=box.DOUBLE))

    txns = data["transactions"]
    total_income = sum(t["amount"] for t in txns if t["type"] == "income")
    total_expense = sum(t["amount"] for t in txns if t["type"] == "expense")
    balance = total_income - total_expense
    txn_count = len(txns)

    # Per-category expense breakdown
    cat_exp: dict[str, float] = {}
    for t in txns:
        if t["type"] == "expense":
            cat_exp[t["category"]] = cat_exp.get(t["category"], 0) + t["amount"]
    top_cats = sorted(cat_exp.items(), key=lambda x: x[1], reverse=True)[:5]

    bal_color = GREEN if balance >= 0 else RED
    lines = [
        (f"  Total Income   ", f"[{GREEN}]+{total_income:>10.2f}[/{GREEN}]"),
        (f"  Total Expenses ", f"[{RED}]-{total_expense:>10.2f}[/{RED}]"),
        (f"  {'─' * 28}", f"[{DIM}]{'─' * 12}[/{DIM}]"),
        (f"  Balance        ", f"[{bal_color}]{balance:>+10.2f}[/{bal_color}]"),
        (f"  Transactions   ", f"[{CYAN}]{txn_count:>10d}[/{CYAN}]"),
    ]
    table = Table(box=None, show_header=False, padding=(0, 1))
    table.add_column("label", width=28)
    table.add_column("value", width=14, justify="right")
    for label, value in lines:
        table.add_row(label, value)
    console.print(table)
    console.print()

    if top_cats:
        console.print(f"  [{YELLOW}]Top 5 Expense Categories[/{YELLOW}]")
        bar_table = Table(box=None, show_header=False, padding=(0, 1))
        bar_table.add_column("cat", width=22)
        bar_table.add_column("bar", width=30)
        bar_table.add_column("amt", width=12, justify="right")
        max_val = top_cats[0][1] if top_cats[0][1] > 0 else 1
        for cat, amt in top_cats:
            filled = int(amt / max_val * 25)
            bar = f"[{'red'}]{'█' * filled}{'░' * (25 - filled)}[/{'red'}]"
            bar_table.add_row(cat, bar, f"[{RED}]{amt:.2f}[/{RED}]")
        console.print(bar_table)
        console.print()

    # Savings rate
    if total_income > 0:
        rate = (balance / total_income) * 100
        r_color = GREEN if rate >= 20 else (YELLOW if rate >= 0 else RED)
        console.print(f"  Savings Rate: [{r_color}]{rate:.1f}%[/{r_color}]\n")


def monthly_report(data: dict) -> None:
    """Month-by-month breakdown."""
    console.print(Panel("  Monthly Report  ", style=HEADER_BG, box=box.DOUBLE))

    txns = data["transactions"]
    if not txns:
        console.print(f"[{YELLOW}]No transactions yet.[/{YELLOW}]\n")
        return

    months: dict[str, dict] = {}
    for t in txns:
        mk = month_key(date.fromisoformat(t["date"]))
        if mk not in months:
            months[mk] = {"income": 0.0, "expense": 0.0, "count": 0}
        months[mk][t["type"]] += t["amount"]
        months[mk]["count"] += 1

    sorted_months = sorted(months.keys(), reverse=True)

    table = Table(box=box.ROUNDED, title="Monthly Overview", title_style="bold")
    table.add_column("Month", style=CYAN, width=10)
    table.add_column("Income", justify="right", width=14)
    table.add_column("Expenses", justify="right", width=14)
    table.add_column("Net", justify="right", width=14)
    table.add_column("Savings %", justify="right", width=12)
    table.add_column("# Txns", justify="right", width=8)

    for mk in sorted_months:
        m = months[mk]
        net = m["income"] - m["expense"]
        rate = (net / m["income"] * 100) if m["income"] > 0 else 0
        r_color = GREEN if rate >= 20 else (YELLOW if rate >= 0 else RED)
        n_color = GREEN if net >= 0 else RED
        table.add_row(
            mk,
            f"[{GREEN}]{m['income']:.2f}[/{GREEN}]",
            f"[{RED}]{m['expense']:.2f}[/{RED}]",
            f"[{n_color}]{net:+.2f}[/{n_color}]",
            f"[{r_color}]{rate:.1f}%[/{r_color}]",
            str(m["count"]),
        )

    console.print(table)
    console.print()


def category_breakdown(data: dict) -> None:
    """Detailed category breakdown for a chosen month."""
    console.print(Panel("  Category Breakdown  ", style=HEADER_BG, box=box.DOUBLE))

    raw_month = Prompt.ask(
        f"[{CYAN}]Month (YYYY-MM)[{DIM}], empty for all time[/{DIM}]", default=""
    ).strip()

    txns = data["transactions"]
    if raw_month:
        txns = [t for t in txns if t["date"][:7] == raw_month]

    expenses: dict[str, float] = {}
    incomes: dict[str, float] = {}
    for t in txns:
        d = incomes if t["type"] == "income" else expenses
        d[t["category"]] = d.get(t["category"], 0) + t["amount"]

    if not expenses and not incomes:
        console.print(f"[{YELLOW}]No data for that period.[/{YELLOW}]\n")
        return

    if expenses:
        total_exp = sum(expenses.values())
        console.print(f"\n  [{RED}]EXPENSE CATEGORIES (Total: {total_exp:.2f})[/{RED}]")
        table = Table(box=None, show_header=False, padding=(0, 1))
        table.add_column("cat", width=22)
        table.add_column("bar", width=30)
        table.add_column("amt", width=10, justify="right")
        table.add_column("pct", width=8, justify="right")
        sorted_exp = sorted(expenses.items(), key=lambda x: x[1], reverse=True)
        max_val = sorted_exp[0][1] if sorted_exp[0][1] > 0 else 1
        for cat, amt in sorted_exp:
            pct = amt / total_exp * 100
            filled = int(amt / max_val * 25)
            bar = f"[red]{'█' * filled}{'░' * (25 - filled)}[/red]"
            table.add_row(cat, bar, f"[red]{amt:.2f}[/red]", f"{pct:.1f}%")
        console.print(table)

    if incomes:
        total_inc = sum(incomes.values())
        console.print(f"\n  [{GREEN}]INCOME CATEGORIES (Total: {total_inc:.2f})[/{GREEN}]")
        table = Table(box=None, show_header=False, padding=(0, 1))
        table.add_column("cat", width=22)
        table.add_column("bar", width=30)
        table.add_column("amt", width=10, justify="right")
        table.add_column("pct", width=8, justify="right")
        sorted_inc = sorted(incomes.items(), key=lambda x: x[1], reverse=True)
        max_val = sorted_inc[0][1] if sorted_inc[0][1] > 0 else 1
        for cat, amt in sorted_inc:
            pct = amt / total_inc * 100 if total_inc > 0 else 0
            filled = int(amt / max_val * 25)
            bar = f"[green]{'█' * filled}{'░' * (25 - filled)}[/green]"
            table.add_row(cat, bar, f"[green]{amt:.2f}[/green]", f"{pct:.1f}%")
        console.print(table)

    console.print()


def manage_budgets(data: dict) -> None:
    """Set, view, and check budget limits per expense category."""
    console.print(Panel("  Budget Management  ", style=HEADER_BG, box=box.DOUBLE))

    action = Prompt.ask(
        f"[{CYAN}]Action[{DIM}] (set/list/status)[/{DIM}]", default="status"
    ).strip().lower()

    if action == "set":
        cat = pick_category(EXPENSE_CATEGORIES)
        if cat is None:
            return
        raw = Prompt.ask(f"[{CYAN}]Monthly budget limit for '{cat}'")
        amt = parse_amount(raw)
        if amt is None:
            return
        data["budgets"][cat] = amt
        save_data(data)
        console.print(f"[{GREEN}]✓ Budget set: {cat} = {amt:.2f}/mo[/{GREEN}]\n")

    elif action == "list":
        budgets = data["budgets"]
        if not budgets:
            console.print(f"[{YELLOW}]No budgets set.[/{YELLOW}]\n")
            return
        table = Table(box=box.ROUNDED, title="Budget Limits", title_style="bold")
        table.add_column("Category", style="bold", width=24)
        table.add_column("Monthly Limit", justify="right", width=16)
        for cat, limit in sorted(budgets.items()):
            table.add_row(cat, f"{limit:.2f}")
        console.print(table)
        console.print()

    elif action == "status":
        budgets = data["budgets"]
        if not budgets:
            console.print(f"[{YELLOW}]No budgets set. Use 'set' first.[/{YELLOW}]\n")
            return

        current_month = month_key(date.today())
        month_txns = [
            t for t in data["transactions"]
            if t["type"] == "expense" and t["date"][:7] == current_month
        ]
        spent: dict[str, float] = {}
        for t in month_txns:
            spent[t["category"]] = spent.get(t["category"], 0) + t["amount"]

        table = Table(box=box.ROUNDED, title=f"Budget Status — {current_month}", title_style="bold")
        table.add_column("Category", style="bold", width=22)
        table.add_column("Spent", justify="right", width=12)
        table.add_column("Budget", justify="right", width=12)
        table.add_column("Remaining", justify="right", width=14)
        table.add_column("Status", width=14)

        for cat, limit in sorted(budgets.items()):
            s = spent.get(cat, 0)
            remaining = limit - s
            if remaining > 0:
                status = f"[{GREEN}]OK[/{GREEN}]"
                r_str = f"[{GREEN}]{remaining:.2f}[/{GREEN}]"
            elif remaining == 0:
                status = f"[{YELLOW}]MAX[/{YELLOW}]"
                r_str = f"[{YELLOW}]0.00[/{YELLOW}]"
            else:
                status = f"[{RED}]OVER[/{RED}]"
                r_str = f"[{RED}]{remaining:.2f}[/{RED}]"
            filled = min(int(s / limit * 15), 15) if limit > 0 else 0
            bar = f"[{'green' if s / limit <= 0.7 else ('yellow' if s / limit <= 1 else 'red')}]{'█' * filled}{'░' * (15 - filled)}[/]"
            table.add_row(cat, f"{s:.2f}", f"{limit:.2f}", r_str, status)

        console.print(table)
        console.print()
    else:
        console.print(f"[{RED}]Unknown action. Choose set, list, or status.[/{RED}]\n")


def export_csv(data: dict) -> None:
    """Export all transactions to a CSV file."""
    console.print(Panel("  Export to CSV  ", style=HEADER_BG, box=box.DOUBLE))

    if not data["transactions"]:
        console.print(f"[{YELLOW}]Nothing to export.[/{YELLOW}]\n")
        return

    default_name = f"budget_export_{date.today().isoformat()}.csv"
    filename = Prompt.ask(
        f"[{CYAN}]File name", default=default_name
    ).strip()

    if not filename.endswith(".csv"):
        filename += ".csv"

    try:
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Date", "Type", "Category", "Description", "Amount"])
            for t in sorted(data["transactions"], key=lambda x: x["date"]):
                writer.writerow([
                    t["id"], t["date"], t["type"],
                    t["category"], t["description"], t["amount"],
                ])
        console.print(f"[{GREEN}]✓ Exported {len(data['transactions'])} transactions → {filename}[/{GREEN}]\n")
    except OSError as e:
        console.print(f"[{RED}]Export failed: {e}[/{RED}]\n")


def search_transactions(data: dict) -> None:
    """Search transactions by keyword in description or category."""
    console.print(Panel("  Search Transactions  ", style=HEADER_BG, box=box.DOUBLE))

    query = Prompt.ask(f"[{CYAN}]Search term").strip().lower()
    if not query:
        console.print(f"[{YELLOW}]Empty query.[/{YELLOW}]\n")
        return

    results = [
        t for t in data["transactions"]
        if query in t["description"].lower() or query in t["category"].lower()
    ]
    results = sorted(results, key=lambda t: t["date"], reverse=True)

    if not results:
        console.print(f"[{YELLOW}]No results for '{query}'.[/{YELLOW}]\n")
        return

    console.print(f"  Found [bold]{len(results)}[/bold] result(s)\n")
    table = Table(box=box.ROUNDED, show_lines=False)
    table.add_column("ID", style=DIM, width=8)
    table.add_column("Date", style=CYAN, width=12)
    table.add_column("Type", width=8)
    table.add_column("Category", width=20)
    table.add_column("Description", width=24)
    table.add_column("Amount", justify="right", width=12)

    for t in results:
        color = GREEN if t["type"] == "income" else RED
        sign = "+" if t["type"] == "income" else "-"
        table.add_row(
            t["id"], t["date"], t["type"].upper(),
            t["category"], t["description"],
            f"[{color}]{sign}{t['amount']:.2f}[/{color}]",
        )
    console.print(table)
    _show_page_footer(results)


# ──────────────────────────────────────────────
#  Main menu
# ──────────────────────────────────────────────
def show_banner() -> None:
    banner = Text()
    banner.append("  💰 Personal Budget Tracker\n", style=f"bold white on {HEADER_BG}")
    banner.append(f"  Data: {DATA_FILE}\n", style=DIM)
    console.print(Panel(banner, box=box.DOUBLE, expand=False))
    console.print()


def main() -> None:
    data = load_data()

    while True:
        show_banner()

        menu = [
            ("1", "Add Income"),
            ("2", "Add Expense"),
            ("3", "View Transactions"),
            ("4", "Search Transactions"),
            ("5", "Budget Summary"),
            ("6", "Monthly Report"),
            ("7", "Category Breakdown"),
            ("8", "Budget Management"),
            ("9", "Export to CSV"),
            ("0", "Exit"),
        ]
        table = Table(box=None, show_header=False, padding=(0, 2), expand=False)
        table.add_column("num", style=CYAN, width=4)
        table.add_column("action", style="bold", width=28)
        for num, action in menu:
            table.add_row(num, action)
        console.print(table)
        console.print()

        choice = Prompt.ask(f"[{CYAN}]Choose option").strip()

        actions = {
            "1": lambda: add_transaction(data, "income"),
            "2": lambda: add_transaction(data, "expense"),
            "3": lambda: view_transactions(data),
            "4": lambda: search_transactions(data),
            "5": lambda: show_summary(data),
            "6": lambda: monthly_report(data),
            "7": lambda: category_breakdown(data),
            "8": lambda: manage_budgets(data),
            "9": lambda: export_csv(data),
            "0": None,
        }

        if choice == "0":
            console.print(f"[{GREEN}]Goodbye! 👋[/{GREEN}]")
            sys.exit(0)
        elif choice in actions:
            console.print()
            actions[choice]()
        else:
            console.print(f"[{RED}]Invalid option. Try 0-9.[/{RED}]\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print(f"\n[{GREEN}]Goodbye! 👋[/{GREEN}]")
        sys.exit(0)
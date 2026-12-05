import os
import re
from collections import Counter
from datetime import date, datetime
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

import finance as f

for name, words in {'Dining': 'bakery'}.items():
    existing = f.CATEGORIES.get(name, '')
    f.CATEGORIES[name] = (existing + ' ' + words.lower()).strip()
import cashflow as cf
import payment_ui as pay
from monthly_report import build_report

DEMO = """date,merchant,amount,reference
2026-08-01,Apartment rent,12000,DEMO-01
2026-08-07,DMart groceries,4200,DEMO-02
2026-08-21,Metro and Uber,2200,DEMO-03
2026-08-26,Restaurant and cafe,4600,DEMO-04
2026-09-01,Apartment rent,12000,DEMO-05
2026-09-08,BigBasket groceries,5100,DEMO-06
2026-09-15,Swiggy dining,4900,DEMO-07
2026-09-23,Metro pass,1700,DEMO-08
2026-10-01,Apartment rent,12000,DEMO-09
2026-10-09,DMart groceries,5200,DEMO-10
2026-10-17,Restaurant and cafe,5700,DEMO-11
2026-10-24,Amazon shopping,3200,DEMO-12
2026-11-01,Apartment rent,12000,DEMO-13
2026-11-04,BigBasket groceries,2850,DEMO-14
2026-11-08,Metro pass,1100,DEMO-15
2026-11-10,Swiggy order,620,DEMO-16
2026-11-12,DMart groceries,2100,DEMO-17
2026-11-16,Pharmacy,640,DEMO-18
2026-11-19,Netflix subscription,649,DEMO-19
2026-11-21,Restaurant dinner,1680,DEMO-20
2026-11-24,Amazon shopping,2900,DEMO-21
"""

st.set_page_config(page_title='Finch', page_icon="🌿", layout='wide')
state = st.session_state
today = datetime.now(ZoneInfo("Asia/Kolkata")).date()

if state.get("cleared"):
    st.title("Workspace cleared")
    if st.button("Start a new workspace"):
        del state.cleared
        state.page = "Overview"
        st.rerun()
    st.stop()

if "db" not in state:
    state.update(db=f.connect(), budgets={}, goals={}, sources={})

db = state.db
cf.initialize(db)


def load_demo():
    records, _ = f.parse_csv(DEMO.encode())
    f.save(db, records)
    state.budgets.setdefault("2026-11", 2_600_000)
    state.goals.setdefault("Emergency fund", (6_000_000, 1_850_000))
    state.sources.setdefault(
        "Sample budget guide",
        "For emergency savings, start with a realistic target and review the budget each month.",
    )
    cf.save_income(db, "2026-11-01", "Sample salary", 55000, ref="DEMO-INCOME-01")
    state.period = date(2026, 11, 1)


def clear():
    db.close()
    state.clear()
    state.cleared = True


def ledger(records):
    return pay.ledger(records)


def staged_table(records):
    return pd.DataFrame(
        [(r[0], r[1], r[2] / 100, r[3]) for r in records],
        columns=["Date", "Merchant", "Amount (INR)", "Category"],
    )


def record_form(key, source="Manual", when=today, merchant="", paise=0, edit=None):
    with st.form(key, clear_on_submit=source == "Manual" and edit is None):
        left, right = st.columns(2)
        when = left.date_input("Date", value=when)
        merchant = right.text_input("Merchant", value=merchant, max_chars=160)
        rupees = left.number_input(
            "Amount (INR)",
            min_value=0.0,
            max_value=100_000_000.0,
            value=paise / 100,
            step=0.01,
            format="%.2f",
        )
        options = ["Auto-detect", *f.CATEGORIES]
        group = right.selectbox(
            "Category", options, index=options.index(edit["category"]) if edit else 0
        )

        if st.form_submit_button("Save expense", type="primary"):
            try:
                record = f.expense(
                    when,
                    merchant,
                    rupees,
                    None if group == "Auto-detect" else group,
                    source,
                )
                if edit:
                    with db:
                        db.execute(
                            "UPDATE expenses SET day=?,merchant=?,paise=?,category=? WHERE id=?",
                            (*record[:4], edit["id"]),
                        )
                else:
                    f.save(db, [record])
                st.success("Expense saved.")
            except ValueError as exc:
                st.error(str(exc))


def rupees(label, value=0):
    return st.number_input(
        label,
        min_value=0.0,
        max_value=100_000_000.0,
        value=value / 100,
        step=100.0,
        format="%.2f",
    )


with st.sidebar:
    st.title('Finch')
    page = st.radio(
        "Workspace",
        ["Overview", "Transactions", "Budget & goals", "Advisor", "Reports"],
        key="page",
    )
    st.button("Load sample workspace", on_click=load_demo)
    selected = st.date_input("Reporting month", today.replace(day=1), key="period")
    with st.expander("Data & privacy"):
        st.caption("Records are stored for this browser session. Export reports before clearing them.")
        confirmed = st.checkbox("Confirm deletion")
        st.button("Clear workspace", on_click=clear, disabled=not confirmed)

month = selected.strftime("%Y-%m")
all_rows = cf.ledger(db)
month_rows = [r for r in all_rows if r["day"].startswith(month)]
rows = [r for r in month_rows if r["direction"] == "expense"]
snapshot = cf.monthly(db, month)
groups = f.totals(rows)
spent = sum(groups.values())
budget = state.budgets.get(month, 0)

history = Counter()
for row in all_rows:
    if row["direction"] == "expense":
        history[row["day"][:7]] += row["paise"]

forecast = f.monthly_forecast(history, month)


if page == "Overview":
    st.title('Monthly finance dashboard')
    st.caption(selected.strftime("%B %Y"))

    a, b, c, d = st.columns(4)
    a.metric('Total spent', f.money(spent))
    b.metric("Budget remaining", f.money(budget - spent) if budget else "—")
    c.metric("Transactions", len(month_rows))
    d.metric("Expected spending", f.money(forecast) if forecast is not None else "—")
    incoming, balance = st.columns(2)
    incoming.metric("Total income", f.money(snapshot["income"]))
    balance.metric("Net cash flow", f.money(snapshot["net"]))
    if snapshot["income"]:
        st.caption(f'Estimated savings rate: {snapshot["net"] / snapshot["income"]:.1%}')
    elif snapshot["expenses"]:
        st.caption("Add recorded income to estimate savings.")
    with st.expander("All-time totals"):
        all_income = sum(r["paise"] for r in all_rows if r["direction"] == "income")
        all_spending = sum(r["paise"] for r in all_rows if r["direction"] == "expense")
        income_col, expense_col, net_col = st.columns(3)
        income_col.metric("All-time income", f.money(all_income))
        expense_col.metric("All-time spending", f.money(all_spending))
        net_col.metric("All-time net", f.money(all_income - all_spending))

    if groups:
        st.subheader("Spending by category")
        st.bar_chart(
            pd.Series({group: value / 100 for group, value in groups.items()}, name="INR"), color='#7C3AED')
    if history:
        st.subheader("Monthly trend")
        st.line_chart(
            pd.Series({key: history[key] / 100 for key in sorted(history)}, name="INR"), color='#7C3AED')
    if not all_rows:
        st.info("Select Load sample workspace or add your own transactions.")

    st.dataframe(ledger(month_rows), hide_index=True)


elif page == "Transactions":
    st.title("Transactions")
    method = st.selectbox(
        "Input method",
        ["Manual", "Manual income", "Receipt OCR", "UPI message", "Bank CSV", "Splitwise", "Edit ledger"],
    )

    if method == "Manual":
        record_form("manual")

    elif method == "Manual income":
        pay.income_input(db, today)
    elif method == "Receipt OCR":
        pay.screenshot_input(db, state, today)
    elif method == "UPI message":
        pay.message_input(db, today)
    elif method == "Bank CSV":
        st.caption(
            "Required columns: date, merchant or description, and amount or debit. "
            "Optional: reference, type, category, currency."
        )
        upload = st.file_uploader("Bank statement", type="csv")
        if upload:
            try:
                records, errors = f.parse_csv(upload.getvalue())
                st.caption(f"{len(records)} valid expense rows, {len(errors)} invalid rows")

                if errors:
                    with st.expander("Invalid rows"):
                        st.text("\n".join(errors[:100]))

                if records:
                    st.dataframe(staged_table(records[:20]), hide_index=True)
                    if st.button("Import CSV"):
                        st.success(f"Imported {f.save(db, records)} new expenses.")
            except (ValueError, KeyError) as exc:
                st.error(str(exc))

    elif method == "Splitwise":
        with st.form("split", clear_on_submit=True):
            token = st.text_input("Splitwise API key", type="password")
            group_id = st.number_input("Group ID (0 for non-group expenses)", min_value=0, step=1)

            if st.form_submit_button("Fetch expenses"):
                state.pop("split_preview", None)
                try:
                    if not token.strip():
                        raise ValueError("Enter a Splitwise API key.")
                    state.split_preview = f.splitwise(token.strip(), group_id)
                except ValueError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Splitwise could not be reached or returned unexpected data.")

        if "split_preview" in state:
            records = state.split_preview
            st.caption(f"{len(records)} INR expenses matched")
            if records:
                st.dataframe(staged_table(records[:20]), hide_index=True)
                if st.button("Import Splitwise expenses"):
                    st.success(f"Imported {f.save(db, records)} new expenses.")

    else:
        st.dataframe(ledger(all_rows), hide_index=True)
        if all_rows:
            lookup = {r["id"]: r for r in all_rows}
            choice = st.selectbox(
                "Transaction ID",
                list(lookup),
                format_func=lambda key: f'{key} · {lookup[key]["day"]} · {lookup[key]["merchant"]}',
            )
            row = lookup[choice]
            record_form(
                f"edit-{choice}",
                row["source"],
                date.fromisoformat(row["day"]),
                row["merchant"],
                row["paise"],
                row,
            )

            if st.checkbox("Confirm transaction deletion") and st.button("Delete expense"):
                with db:
                    db.execute("DELETE FROM expenses WHERE id=?", (choice,))
                st.rerun()


elif page == "Budget & goals":
    st.title("Budget & goals")
    st.caption(selected.strftime("%B %Y"))

    if budget:
        st.progress(min(spent / budget, 1.0), text=f"{f.money(spent)} spent of {f.money(budget)}")
        if spent > budget:
            st.warning(f"Over budget by {f.money(spent - budget)}.")

    if forecast is not None:
        st.info(f"The previous three months suggest a monthly baseline of {f.money(forecast)}.")

    with st.form("budget"):
        limit = rupees("Monthly budget (INR)", budget)
        if st.form_submit_button("Save budget"):
            try:
                state.budgets[month] = f.amount(limit) if limit else 0
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    st.subheader("Savings goals")
    for name, (target, saved) in state.goals.items():
        st.progress(
            min(saved / target, 1.0),
            text=f"{name} · {f.money(saved)} of {f.money(target)}",
        )

    with st.form("goals"):
        name = st.text_input("Goal name", max_chars=80)
        target = rupees("Target (INR)")
        saved = rupees("Saved so far (INR)")

        if st.form_submit_button("Save or update goal"):
            try:
                if not name.strip():
                    raise ValueError("Enter a goal name.")
                state.goals[name.strip()] = (f.amount(target), f.amount(saved) if saved else 0)
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    if state.goals:
        name = st.selectbox("Goal to remove", list(state.goals))
        if st.button("Remove goal"):
            del state.goals[name]
            st.rerun()


elif page == "Advisor":
    st.title("Financial advisor")
    st.caption("Educational guidance based on the selected month.")

    with st.expander("Reference library"):
        with st.form("reference"):
            title = st.text_input("Source title", max_chars=100)
            url = st.text_input("Article URL (optional)", max_chars=500)
            excerpt = st.text_area("Article excerpt", max_chars=8000)
            pdf = st.file_uploader("Book PDF", type="pdf")

            if st.form_submit_button("Add reference"):
                try:
                    if url:
                        link = urlsplit(url)
                        if link.scheme not in {"http", "https"} or not link.hostname:
                            raise ValueError("Enter a valid HTTP or HTTPS URL.")
                    if len(state.sources) >= 12:
                        raise ValueError("Remove a reference before adding another.")

                    content = f.pdf_text(pdf.getvalue()) if pdf else excerpt.strip()
                    if not content.strip():
                        raise ValueError("Upload a readable PDF or paste an article excerpt.")

                    name = title.strip() or (pdf.name if pdf else "Article")
                    state.sources[f"{name} · {url}" if url else name] = content
                    st.success("Reference added.")
                except ValueError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Could not read the PDF.")

        if state.sources:
            name = st.selectbox("Reference to remove", list(state.sources))
            if st.button("Remove reference"):
                del state.sources[name]
                st.rerun()

    with st.form("advice"):
        philosophy = st.selectbox("Financial philosophy", list(f.PRINCIPLES))
        question = st.text_area(
            "Question", "Where can I reduce spending to save more?", max_chars=1000
        )
        enabled = bool(os.getenv("GEMINI_API_KEY"))
        external = st.checkbox(
            "Generate an AI answer with Gemini",
            disabled=not enabled,
            help="Sends your question, category totals and selected references to Google Gemini."
        )

        if not enabled:
            st.caption("Local guidance is available. Configure the Gemini API key for AI-generated advice.")

        if st.form_submit_button("Generate guidance"):
            model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite") if external else None
            try:
                answer, notes, references = cf.advice(snapshot, budget, philosophy, question, state.sources, model)
            except Exception:
                if model is None:
                    raise
                st.warning("Gemini could not generate a response. Showing local guidance.")
                answer, notes, references = cf.advice(snapshot, budget, philosophy, question, state.sources)
            state.latest_guidance = (snapshot, budget, tuple(notes), answer)
            st.subheader("Ledger insights")
            for note in notes:
                st.write(f"• {note}")
            if answer:
                st.subheader("AI-generated advice")
                st.markdown(answer)
            for title, excerpt in references:
                with st.expander(title):
                    st.text(excerpt)


else:
    st.title("Reports")
    st.caption(selected.strftime("%B %Y"))

    summary = pd.DataFrame(
        [(key, value / 100) for key, value in groups.most_common()],
        columns=["Category", "Amount (INR)"],
    )
    st.dataframe(summary, hide_index=True)

    report = pd.DataFrame([{
        "Month": month,
        "Budget (INR)": budget / 100 if budget else None,
        "Spent (INR)": spent / 100,
        "Income (INR)": snapshot["income"] / 100,
        "Net cash flow (INR)": snapshot["net"] / 100,
        "Remaining (INR)": (budget - spent) / 100 if budget else None,
        "Forecast (INR)": forecast / 100 if forecast is not None else None,
    }])

    export = ledger(month_rows)
    for column in export.columns.drop("Amount (INR)"):
        export[column] = export[column].map(
            lambda value: "'" + value if isinstance(value, str) and (
                re.match(r"^\s*[=+@-]", value) or value.startswith(("\t", "\r", "\n"))
            ) else value
        )
    for label, frame in [("ledger", export), ("summary", summary), ("budget", report)]:
        st.download_button(
            f"Download {label} CSV",
            frame.to_csv(index=False).encode("utf-8-sig"),
            f"finch-{label}-{month}.csv",
            mime="text/csv",
        )

    saved_guidance = state.get("latest_guidance")
    if saved_guidance and saved_guidance[:2] == (snapshot, budget):
        notes = list(saved_guidance[2])
        if saved_guidance[3]:
            notes.append("AI-generated advice: " + saved_guidance[3])
    else:
        _, notes, _ = cf.advice(snapshot, budget, next(iter(f.PRINCIPLES)),
                                "Where can I reduce spending to save more?", state.sources)
    document = build_report(snapshot, budget, month_rows, notes)
    st.download_button("Download monthly report (HTML)", document.encode("utf-8"),
                       f"finch-monthly-{month}.html", mime="text/html")
    st.caption("Open the downloaded report in a browser. Use Print → Save as PDF for a PDF copy.")

"""Payment review and ledger display for Finch."""
import hashlib
from datetime import date

import pandas as pd
import streamlit as st

import cashflow as cf
import finance as f
from payment_ocr import parse_payment, read_payment


def ledger(records):
    columns = {
        "day": "Date", "merchant": "Merchant", "paise": "Amount (INR)",
        "category": "Category", "direction": "Direction", "source": "Source",
        "payment_app": "Payment app", "payment_status": "Status",
        "payment_time": "Time", "ref": "Reference",
    }
    frame = pd.DataFrame([dict(row) for row in records]).reindex(columns=list(columns))
    frame = frame.rename(columns=columns)
    frame["Amount (INR)"] = frame["Amount (INR)"] / 100
    frame["Direction"] = frame["Direction"].map({"income": "Income", "expense": "Expense"})
    return frame


def payment_fields(result, today, key):
    with st.expander("Detected text"):
        st.text(result["text"][:6000])
    candidates = result["amounts"]
    if len(candidates) > 1:
        st.caption("Amount candidates: " + ", ".join(map(f.money, candidates)))
    elif not candidates:
        st.warning("No amount detected. Enter the amount from the screenshot.")
    if not result["date"]:
        st.warning("No date detected. Verify the date before saving.")
    if result.get("upi_id"):
        st.write("Detected UPI ID")
        st.text(result["upi_id"])

    left, right = st.columns(2)
    when = left.date_input(
        "Transaction date", date.fromisoformat(result["date"]) if result["date"] else today, key=key + "-date"
    )
    merchant = right.text_input(
        "Paid to / received from", result["merchant"], max_chars=160, key=key + "-merchant"
    )
    value = left.number_input(
        "Amount (INR)", 0.0, 100_000_000.0, (candidates[0] if candidates else 0) / 100,
        0.01, format="%.2f", key=key + "-amount",
    )
    directions = ["Select direction", "Expense", "Income"]
    direction = right.selectbox(
        "Direction", directions, index=directions.index(result["direction"] or directions[0]), key=key + "-direction"
    )
    category = right.selectbox("Expense category", ["Auto-detect", *f.CATEGORIES], key=key + "-category")
    statuses = ["Unknown", "Successful", "Pending", "Failed"]
    status = left.selectbox(
        "Payment status", statuses, index=statuses.index(result["status"]), key=key + "-status"
    )
    app = left.text_input(
        "Payment app", "" if result["app"] == "Unknown" else result["app"], max_chars=60, key=key + "-app"
    )
    payment_time = right.text_input(
        "Time (if shown)", result.get("time") or "", max_chars=30, key=key + "-time"
    )
    ref = left.text_input("Transaction reference", result["reference"] or "", max_chars=80, key=key + "-ref")
    return dict(
        when=when, merchant=merchant, value=value, direction=direction.lower(),
        category=None if category == "Auto-detect" else category, ref=ref,
        payment_app=app, payment_status=status, payment_time=payment_time,
    )


def save_review(db, data, source, evidence):
    if data["payment_status"] != "Successful":
        raise ValueError("Confirm from the record that the payment succeeded before saving.")
    if data["direction"] == "select direction":
        raise ValueError("Choose Expense for money paid or Income for money received.")
    return cf.save_verified(db, source=source, evidence=evidence, **data)


def screenshot_input(db, state, today):
    uploads = st.file_uploader(
        "UPI or payment screenshots", type=["png", "jpg", "jpeg", "webp"], accept_multiple_files=True
    )
    by_digest = {}
    for upload in uploads:
        raw = upload.getvalue()
        by_digest.setdefault(hashlib.sha256(raw).hexdigest(), (upload.name, raw))
    cache = {key: value for key, value in state.get("batch_scans", {}).items() if key in by_digest}
    for digest, (name, raw) in by_digest.items():
        if digest not in cache:
            try:
                with st.spinner(f"Reading {name}…"):
                    cache[digest] = (read_payment(raw), None)
            except (ValueError, RuntimeError) as exc:
                cache[digest] = (None, str(exc))
    state.batch_scans = cache
    if not uploads:
        return

    st.caption(f"{len(uploads)} uploaded · {len(by_digest)} unique · {sum(error is None for _, error in cache.values())} read")
    reviews = []
    for digest, (name, _) in by_digest.items():
        result, error = cache[digest]
        if error:
            st.error(f"{name}: {error}")
        else:
            reviews.append((digest, name, result))
    if not reviews:
        return

    with st.form("batch-payments"):
        st.caption("Confirm only transactions you verified. Pending and failed payments are excluded.")
        pending = []
        tabs = st.tabs([f"{index}. {name}" for index, (_, name, _) in enumerate(reviews, 1)])
        for tab, (digest, name, result) in zip(tabs, reviews):
            with tab:
                data = payment_fields(result, today, digest)
                if st.checkbox("I verified this payment", key=f"confirmed-{digest}"):
                    pending.append((digest, name, data))
        submit = st.form_submit_button("Save selected payments", type="primary")
    if submit:
        if not pending:
            st.info("Verify at least one payment before saving.")
            return
        added = duplicates = 0
        for digest, name, data in pending:
            try:
                count = save_review(db, data, "OCR", digest)
                added += count
                duplicates += 1 - count
            except ValueError as exc:
                st.error(f"{name}: {exc}")
        st.success(f"Saved {added} payment(s). Skipped {duplicates} duplicate(s).")


def message_input(db, today):
    text = st.text_area(
        "Payment message", max_chars=3000,
        placeholder="INR 460.00 paid to Zomato on 14/11/2026 via UPI",
    )
    if not text.strip():
        return
    digest = hashlib.sha256(text.strip().encode()).hexdigest()
    with st.form(f"upi-{digest}"):
        data = payment_fields(parse_payment(text), today, f"upi-{digest}")
        if st.form_submit_button("Save verified payment"):
            try:
                saved = save_review(db, data, "UPI message", digest)
                st.success("Payment saved." if saved else "This payment is already recorded.")
            except ValueError as exc:
                st.error(str(exc))


def income_input(db, today):
    with st.form("manual-income", clear_on_submit=True):
        when = st.date_input("Date", value=today)
        description = st.text_input("Received from / description", max_chars=160)
        value = st.number_input("Amount received (INR)", min_value=0.0, max_value=100_000_000.0, step=0.01)
        if st.form_submit_button("Save income"):
            try:
                cf.save_income(db, when, description, value)
                st.success("Income saved.")
            except ValueError as exc:
                st.error(str(exc))

"""Printable, self-contained monthly Finch report."""

from datetime import datetime
from html import escape

from finance import money


def build_report(snapshot, budget, records, notes):
    month = datetime.strptime(snapshot["month"], "%Y-%m").strftime("%B %Y")
    income, spent, net = (snapshot[key] for key in ("income", "expenses", "net"))
    rate = f"{net / income:.1%}" if income else "—"
    figures = (
        ("Recorded income", money(income)),
        ("Recorded expenses", money(spent)),
        ("Net cash flow", money(net)),
        ("Estimated savings rate", rate),
    )
    metrics = "".join(f"<dt>{label}</dt><dd>{value}</dd>" for label, value in figures)
    budget_line = ""
    if budget:
        difference = budget - spent
        result = (f"{money(difference)} remaining" if difference >= 0
                  else f"{money(-difference)} over the limit")
        budget_line = f"<p>Budget {money(budget)} · {result}</p>"

    categories = "".join(
        f'<tr><th scope="row">{escape(name)}</th><td class="amount">{money(amount)}</td></tr>'
        for name, amount in sorted(snapshot["categories"].items(), key=lambda item: -item[1])
    ) or '<tr><td colspan="2">No recorded expenses this month.</td></tr>'

    transactions = []
    for record in records:
        if not str(record["day"]).startswith(snapshot["month"] + "-"):
            continue
        direction = record["direction"]
        fields = (record["day"], record["merchant"], direction.title(),
                  record["category"] if direction == "expense" else "—", record["source"])
        cells = "".join(f"<td>{escape(str(value or '—'))}</td>" for value in fields)
        transactions.append(
            f'<tr>{cells}<td class="amount">{money(record["paise"])}</td></tr>'
        )
    ledger = "".join(transactions) or '<tr><td colspan="6">No transactions this month.</td></tr>'
    tips = "".join(f"<li>{escape(str(note))}</li>" for note in notes)
    advice = f"<ul>{tips}</ul>" if tips else "<p>No guidance was generated for this report.</p>"
    footnote = ("The savings rate divides net cash flow by recorded income."
                if income else "No income was recorded. Add income to calculate the savings rate.")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Finch · {month} report</title>
<style>
  :root {{ color-scheme: light; color: #17332b; background: #fff; }}
  body {{ font: 15px/1.5 system-ui, sans-serif; max-width: 960px; padding: 2rem; margin: auto; }}
  h1, h2 {{ line-height: 1.2; }}
  h1 {{ margin: .3rem 0 1.2rem; }}
  h2 {{ margin: 1.7rem 0 .6rem; break-after: avoid; }}
  header p {{ margin: 0; color: #146d57; font-weight: bold; }}
  dl {{ display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); margin-bottom: .6rem; }}
  dt, dd {{ padding: .35rem .6rem; margin: 0; border-bottom: 1px solid #bad0c8; }}
  dd, .amount {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .amount {{ white-space: nowrap; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th, td {{ text-align: left; padding: .4rem .6rem; border-bottom: 1px solid #bad0c8; overflow-wrap: anywhere; }}
  thead {{ background: #eef6f2; }}
  li {{ margin-bottom: .4rem; }}
  @media print {{
    @page {{ margin: 12mm; }}
    body {{ max-width: none; padding: 0; font-size: 10pt; }}
    thead {{ display: table-header-group; }}
    tr {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>
<header><p>Finch monthly report</p><h1>{month}</h1></header>
<main>
  <section><h2>Cash flow</h2><dl>{metrics}</dl><p>{footnote}</p>{budget_line}</section>
  <section><h2>Expenses by category</h2><table>
    <thead><tr><th scope="col">Category</th><th scope="col" class="amount">Total</th></tr></thead>
    <tbody>{categories}</tbody>
  </table></section>
  <section><h2>Transactions</h2><table>
    <thead><tr><th scope="col">Date</th><th scope="col">Description</th><th scope="col">Direction</th>
    <th scope="col">Category</th><th scope="col">Source</th><th scope="col" class="amount">Amount</th></tr></thead>
    <tbody>{ledger}</tbody>
  </table></section>
  <section><h2>Financial guidance</h2>{advice}</section>
</main>
</body>
</html>
"""

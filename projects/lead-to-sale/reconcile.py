"""Reconcile a single USD lead cohort. Python 3.10+, standard library only."""
import csv
import json
import re
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

FIELDS = {
    "spend": ["channel", "spend_usd"],
    "forms": ["lead_id", "channel"],
    "crm": ["lead_id"],
    "wins": ["deal_id", "lead_id", "amount_usd"],
}
DEMO = {
    "spend": [("Search", "600"), ("Social", "400")],
    "forms": [("L01", "Search"), ("L02", "Search"), ("L03", "Search"),
              ("L04", "Social"), ("L05", "Social"), ("L06", "Social")],
    "crm": [("L01",), ("L02",), ("L03",), ("L04",), ("L05",), ("L07",)],
    "wins": [("D01", "L01", "1200"), ("D02", "L02", "900"),
             ("D03", "L04", "1000"), ("D03", "L04", "1000"),
             ("D04", "L07", "700")],
}


def cents(s):
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?", s):
        raise ValueError("Expected nonnegative USD with up to two decimals")
    dollars, _, fraction = s.partition(".")
    return int(dollars) * 100 + int(fraction.ljust(2, "0"))


def read(folder):
    tables = {}
    for name, header in FIELDS.items():
        with (Path(folder) / (name+".csv")).open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, strict=True)
            if next(reader, None) != header:
                raise ValueError(f"{name}: expected {header}")
            tables[name] = [tuple(row) for row in reader]
    return tables


def audit(data):
    for name, header in FIELDS.items():
        for i, row in enumerate(data[name], 2):
            if len(row) != len(header) or any(not s.strip() or s != s.strip() for s in row):
                raise ValueError(f"{name} row {i}: check fields and surrounding whitespace")
    channels, sources, crm = {}, {}, set()
    for channel, spend in data["spend"]:
        if channel in channels:
            raise ValueError("Expected one spend total per channel")
        channels[channel] = dict(spend=cents(spend), forms=0, crm=0, deals=0, won=0)
    if not channels or not data["forms"]:
        raise ValueError("Require spend and form data")
    for lead, channel in data["forms"]:
        if lead in sources or channel not in channels:
            raise ValueError("Check duplicate lead IDs and channel mapping")
        sources[lead] = channel
        channels[channel]["forms"] += 1
    for (lead,) in data["crm"]:
        if lead in crm:
            raise ValueError("Duplicate CRM lead ID")
        crm.add(lead)
    flags = []
    for lead, channel in sorted(sources.items()):
        if lead in crm:
            channels[channel]["crm"] += 1
        else:
            flags.append((lead, "Form missing in CRM", "Check the form handoff and export window."))
    for lead in sorted(crm - sources.keys()):
        flags.append((lead, "CRM lead without form", "Check referrals or other intake channels."))

    grouped = defaultdict(list)
    for deal, lead, amount in data["wins"]:
        grouped[deal].append((lead, cents(amount)))
    raw = repeats = held = 0
    decisions = []
    for deal, entries in sorted(grouped.items()):
        total = sum(amount for _, amount in entries)
        raw += total
        if len(set(entries)) > 1:
            held += total
            flags.append((deal, "Conflicting deal rows", "Review every version before counting this deal."))
            decisions.append((deal, "conflict", len(entries), total, 0))
            continue
        lead, amount = entries[0]
        if len(entries) > 1:
            repeats += total - amount
            flags.append((deal, "Repeated won deal", f"Count at most once. Remove {len(entries)-1} extra row(s) from the sum."))
        if lead not in sources or lead not in crm:
            held += amount
            flags.append((deal, "Unmatched won deal", f"Check lead {lead} in both exports before assigning revenue."))
            decisions.append((deal, "unmatched", len(entries), total, 0))
            continue
        channel = channels[sources[lead]]
        channel["won"] += amount
        channel["deals"] += 1
        decisions.append((deal, "matched", len(entries), total, amount))
    matched = sum(c["won"] for c in channels.values())
    if raw != matched + held + repeats:
        raise RuntimeError("Unbalanced report")
    return dict(raw=raw, matched=matched, held=held, repeats=repeats,
                channels=channels, flags=flags, decisions=decisions)


def money(n):
    return f"$ {n/100:,.2f}" if n % 100 else f"$ {n//100:,}"


def report(a, demo):
    label = "Independent demo · Fictional records" if demo else "Provided files · One reporting period"
    stats = [("Won rows, raw", "raw"), ("Repeated rows", "repeats"),
             ("Held for review", "held"), ("Matched to source", "matched")]
    stats_html = "".join(f"<div>{s}<strong>{money(a[k])}</strong></div>" for s,k in stats)
    rows = ""
    for source, c in sorted(a["channels"].items()):
        ratio = f'{c["won"]/c["spend"]:.2f}×' if c["spend"] else "—"
        rows += f"""<tr><th>{escape(source)}</th><td>{money(c['spend'])}</td>
        <td>{c['forms']}</td><td>{c['crm']}</td><td>{c['deals']}</td>
        <td>{money(c['won'])}</td><td>{ratio}</td></tr>"""
    flags = "".join("<tr>"+"".join(f"<td>{escape(s)}</td>" for s in r)+"</tr>" for r in a["flags"])
    note = ("Search returned $3.50 in matched sales per ad dollar. Social appeared to return $5.00 "
            "until the repeated deal was removed. Its matched return is $2.50."
            if demo else "Review unmatched records before comparing sources or changing spend.")
    return """<!doctype html><html lang=en><meta charset=utf-8>
    <meta name=viewport content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
    <title>Lead and sales reconciliation</title><style>
    *{box-sizing:border-box}body{margin:auto;padding:36px 5%;max-width:1200px;color:#152f3d;background:#f7f9f7;
    font:16px/1.45 system-ui,sans-serif;font-variant-numeric:tabular-nums}
    header{color:#056358;letter-spacing:1.6px;text-transform:uppercase;font-size:13px;font-weight:700}
    h1{font-size:clamp(30px,4vw,48px);margin:10px 0 20px;line-height:1.12;letter-spacing:-1.2px}
    section{display:grid;grid-template-columns:repeat(4,1fr);background:#153847;color:white;border-radius:12px;overflow:hidden}
    section div{padding:20px;font-size:15px}strong{display:block;font-size:clamp(23px,3vw,34px)}
    section div:last-child{background:#006858}h2{font-size:21px;margin:24px 0 8px}
    article{overflow:auto}table{background:white;width:100%;border-collapse:collapse;font-size:15px}
    th,td{padding:11px 13px;text-align:right;border-bottom:1px solid #d9e3df;white-space:nowrap}
    th:first-child,.issues td,.issues th{text-align:left}thead{color:#365866;background:#e6eeec}
    .issues td:last-child{white-space:normal;min-width:230px}p{max-width:90ch}
    footer{margin-top:24px;font-size:14px;color:#405968}
    @media(max-width:780px){section{grid-template-columns:1fr 1fr}section div{padding:12px}}
    @media print{body{padding:0;print-color-adjust:exact}td,th{font-size:10pt;padding:6px}}
    </style>""" + f"""<header>{label} · USD</header><h1>Which leads turned into sales?</h1>
    <section>{stats_html}</section><p>{note}</p>
    <h2>Sales by recorded lead source</h2><article><table><thead><tr><th>Source</th><th>Ad spend</th>
    <th>Forms</th><th>In CRM</th><th>Won deals</th><th>Sales</th><th>ROAS</th></tr></thead>
    <tbody>{rows}</tbody></table></article>
    <h2>Records to check</h2><article><table class=issues><thead><tr><th>ID</th><th>Finding</th>
    <th>Next check</th></tr></thead><tbody>{flags or '<tr><td colspan=3>No exceptions found.</td></tr>'}</tbody></table></article>
    <footer>ROAS divides matched won deal value by ad spend. A dash means zero spend.
    Won deals are bookings, not cash collections. One lead may have several deals. This check uses the source recorded on the form.
    It cannot prove what caused a sale. No source records were changed.</footer></html>"""


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: python reconcile.py --demo|INPUT_FOLDER NEW_OUTPUT_FOLDER")
    demo = sys.argv[1] == "--demo"
    result = audit(DEMO if demo else read(sys.argv[1]))
    out = Path(sys.argv[2])
    out.mkdir(exist_ok=False)
    (out/"report.html").write_text(report(result, demo), encoding="utf-8")
    (out/"audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")

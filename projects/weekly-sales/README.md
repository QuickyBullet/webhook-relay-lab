# Why did $800 in sales show up as $830?

One $30 item appeared twice in the export. Removing every repeated order number would also have dropped a real item. This Google Apps Script checks the order **and** line together, then saves one total per week.

**Independent demonstration with fictional data.** The tests run locally in Node.js with simulated Google Sheets services. Live Google Sheets execution has not been verified.

| Week | Order | Line | USD | Decision |
|---|---|---|---:|---|
| W50-2026 | B21 | L1 | 450 | Keep |
| W50-2026 | B21 | L2 | 30 | Keep the second item |
| W50-2026 | B22 | L1 | 320 | Keep |
| W50-2026 | B21 | L2 | 30 | Skip the exact repeat |

**Result** · Two orders, three items, $800. The previous week stays at $680. Repeating or reordering the import leaves both weeks unchanged. If a saved week changes, the script stops for review, even when the new total is the same.

## Run the test locally

With Node.js 20 or later, run `node test.cjs` from this folder. The [test](test.cjs) runs the [same script](Code.gs) with in-memory substitutes for the spreadsheet and lock. No external packages or customer data are needed.

## Try it on a blank test sheet

1. Name the first tab **Import**. Open Extensions → Apps Script. Paste [Code.gs](Code.gs) into a new bound script, save and reload the spreadsheet.
2. Paste the following tab-separated sample into A1. Choose Sales → Save week. Review any Google authorization request before running.

```text
Week	Order	Line	USD
W49-2026	A12	L1	680
```

3. Replace the Import tab contents with this sample. Save the week twice and check the **Weekly sales** tab.

```text
Week	Order	Line	USD
W50-2026	B21	L1	450
W50-2026	B21	L2	30
W50-2026	B22	L1	320
W50-2026	B21	L2	30
```

4. Expect one row per week. Change the last amount to 32 and save again. The conflict should stop the import without changing history.

Use one complete week per import, stable uppercase text IDs and nonnegative numeric USD amounts with up to two decimals. This example assumes one currency and one store. It keeps a short record of the lines in one cell per week, so it is for small demonstrations. Refunds, very large files, scheduled imports and approved corrections require separate handling.

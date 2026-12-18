# What changed between exports?

A store has 50,000 products. Someone sorted the latest CSV in reverse order and changed one stock count. How do you find it?

[Download Compare-Exports.html](https://github.com/QuickyBullet/webhook-relay-lab/raw/refs/heads/main/projects/compare-exports/Compare-Exports.html) and open it in a browser. No installation, account or file upload. Click **50,000 rows**. SKU-50000 moved from row 50,001 to row 2. The old file says 4. The new file says 9. The other 49,999 counts match.

## Three ways to use it

| Sample | What to check | What you'll see |
| --- | --- | --- |
| Sales | Compare order amounts across exports | A-21 goes from 30.00 to 35.00. A-22 appears twice in the new file and needs review. |
| Inventory | Compare approved stock to the next export | 0074 drops to zero. 74 stays at 7. BAG-01 has two different new counts. |
| Contacts | Check a CRM export against the list you started with | Jamie is missing even though Sam still has the same email. Check the export filters before assuming someone was deleted. |

## Check your own files

1. Select the old CSV and the new one. Use comma-separated UTF-8 files with headers, up to 50,000 data rows, 50 columns and 25 MB each.
2. Choose a stable ID, like an order number, SKU or contact ID. Choose one field to compare, then click **Compare files**. Both header names must match exactly across exports.
3. Start with **Review** for repeated or missing IDs. Look at **Missing** and **Added** for records that appear in only one file. **Changed** compares the selected field as text. For example, 4 and 4.00 are different.
4. Download all filtered results as a CSV. Import the ID column as text to preserve leading zeros. Some formula-like values are prefixed with an apostrophe for spreadsheet safety.

This is a read-only comparison. It doesn't change records, guess matches or check unselected columns. Every sample uses fictional data.

## Run the checks

Save both files in the same folder and run `node check-compare.cjs` with Node 18 or newer. The tests cover parsing, field comparisons, duplicate IDs, file limits, sample results and the controls with a simulated page. No extra packages needed.

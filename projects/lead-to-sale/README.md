# Which leads turned into sales?

One repeated deal made Social look like the better place to spend the next ad dollar. The source export showed $2,000 in Social wins against $400 of spend. One $1,000 deal appeared twice.

| Lead source | Ad spend | Forms | Found in CRM | Matched deals | Matched sales | Matched sales per ad dollar |
|---|---:|---:|---:|---:|---:|---:|
| Search | $600 | 3 | 3 | 2 | $2,100 | $3.50 |
| Social | $400 | 3 | 2 | 1 | $1,000 | $2.50 |

The original $4,800 breaks down into **$3,100 matched to sources**, $1,000 repeated and $700 pending review. The $700 deal may be real. Its lead has no matching form, so it stays outside channel results. The two lead files have six IDs each, but one lead is missing on each side.

**Independent demonstration with fictional data.** This is a read-only check of exports. No CRM credentials, live customer data or ad account changes. Won amounts are sales bookings. They do not establish cash received or the causal impact of ads.

## Run the example

Use Python 3.10+ with no additional packages. From this directory, run these commands and open `example/report.html` in a browser.

```sh
python -m unittest -v test_reconcile
python reconcile.py --demo example
```

[Report source](reconcile.py) · [Tests](test_reconcile.py) · [Downloadable HTML sample](report.html)

## Check a compatible set of exports

Use `python reconcile.py input_folder new_output_folder`. Supply four UTF-8 CSV files with these exact headings, in this order. Use one agreed cohort, reporting cutoff, attribution rule and currency. Include only relevant leads and deals. Use stable pseudonymous IDs, retain leading zeros and keep all data and outputs private.

| File | Headers | Expected rows |
|---|---|---|
| spend.csv | `channel,spend_usd` | One spend total per source, including zero for unpaid sources |
| forms.csv | `lead_id,channel` | One row per lead and one agreed source |
| crm.csv | `lead_id` | One CRM row per lead |
| wins.csv | `deal_id,lead_id,amount_usd` | Closed-won deals only, one complete deal per row |

The script stops on ambiguous lead IDs, invalid amounts or unexpected columns. Exact repeat deals count once. Different IDs for two sales of the same amount remain separate. A conflicting ID holds all versions. Held totals are raw rows awaiting review, not a forecast of lost revenue. The HTML groups results by source. The JSON keeps amounts in cents and lists each decision as deal ID, status, row count, raw cents and matched cents.

This check does not merge contacts by name, infer missing campaign tags, process refunds or reconcile multiple currencies. Unmatched records need investigation. A change to a live CRM, a scheduled import or an API repair is separate work with separate acceptance tests.

# Six leads in both lists. Only five match.

An agency checks its form submissions against a CRM before sending the weekly report. The counts agree. Comparing IDs reveals that L06 never appears in the contact export and L07 has no matching form. Investigate the time window and other intake channels before changing either list.

**[Watch the 25-second CRM example](https://raw.githubusercontent.com/QuickyBullet/webhook-relay-lab/main/docs/CRM-Sales-Audit.mp4)** · [View the sales audit](../lead-to-sale)

### What ran

A Python client reads contact IDs through HTTP from a local test server using the HubSpot v3 contacts response format. Page two fails once with HTTP 503. On retry, a contact from page one appears again. The client accepts identical overlaps once, rejects conflicting IDs and passes six unique records to the [sales audit](../lead-to-sale/reconcile.py). It matches $3,100 in bookings, removes one extra $1,000 row and sets aside $700 with no matching source.

The same form and CRM IDs go through three JavaScript examples. Each returns REVIEW, five matches, one ID missing from the CRM and one CRM-only ID. They stop on malformed or duplicate input. The outputs include counts and up to ten examples per side. They never change records or send a message.

| Platform | Example | How to test with synthetic data |
|---|---|---|
| n8n | [Manual workflow](n8n.json) | Import into a test workspace and inspect the three nodes. Run manually with the included sample. |
| Make | [Make Code JavaScript](make.js) | Map the two text inputs to a JavaScript step in a test scenario. |
| Zapier | [Code by Zapier JavaScript](zapier.js) | Use the same text fields as Input Data in a JavaScript step. |

These examples use fictional records. All three code bodies ran in Node with simulated inputs. The workflow import, vendor runtimes and live HubSpot access remain unverified.

### Reproduce locally

From this directory with Python 3.11+ and Node 20+ in the repository checkout, run

```sh
python contacts.py --demo
python -m unittest -v
node test.cjs
```

The last command runs the local HTTP example again and checks the results against all three adapters. Supply one batch of case-sensitive ID arrays encoded as JSON text. Example inputs for a smaller check are below.

| Field | Text |
|---|---|
| form_ids | `["L01","L06"]` |
| crm_ids | `["L01","L07"]` |

Use 1 to 5,000 IDs on each side. Keep leading zeros. Compare the same time period and business in both sources. No email or name matching is attempted.

### Optional read-only test portal

The separate `python contacts.py --hubspot-count` command requires an authorized, isolated HubSpot test portal, a read token in HUBSPOT_TOKEN and a unique custom contact property called external_lead_id on every contact. It requests the property from the official API and prints only the unique count and number of successful pages. It reads the full test portal up to 500 pages, so use a dedicated fixture with no real contacts. It does not combine portal records with demo amounts. The default demo never reads a token.

[HubSpot contacts](https://developers.hubspot.com/docs/api-reference/legacy/crm/objects/contacts/guide) · [Make Code](https://apps.make.com/code) · [Code by Zapier](https://help.zapier.com/hc/en-us/articles/8496310939021-Use-JavaScript-code-in-Classic-Zaps) · [n8n Code](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.code/)

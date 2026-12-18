# Stop a quick-add button from picking the wrong size

A buyer clicks Add on a collection page. Two sizes exist and one is sold out. The picker asks the buyer to choose, even when only one size is available.

| Action | Result |
|---|---|
| Open the picker | Show available size 007 |
| Select unavailable size 008 | No substitution |
| Click 007 twice while the first request is pending | One request for one item |
| Choose another available size during the first request | Each size gets its own request |

## Run locally

Use Node.js 20+ from this directory. No packages needed.

```sh
node cart.js
node --test cart.test.js
```

The demo prints the choice state, the rejected choice and the one accepted mock request. No live store is connected.

## Integration boundary

Call `choose(variants, selectedId)` for the display state. Use one `addOnce(post)` handler per cart session. Pass a fresh array of objects with unique string IDs and an available boolean. The injected post function receives an items array. Only show success when the store confirms the cart update.

This example combines overlapping clicks in a single instance. A server must still validate price and stock. If the reply is lost, check the real cart before a manual retry. Cross-tab and server-side deduplication require separate controls.

[Inspect the seven tests](cart.test.js) · [See all projects](../../PORTFOLIO.md)

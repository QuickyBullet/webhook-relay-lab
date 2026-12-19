# A little garden in Brazilian Portuguese

**English → PT-BR · Independent mobile game localization sample**

A player sees “Open” twice on the same screen. On the garden gate, it’s a button. On the shop sign, it tells you the shop is open. The button says **Abrir**. The sign says **Aberta**, because it refers to *a loja*.

## A first harvest

These are original strings for a fictional garden game. The last column shows visible characters per line against the sample limit.

| Screen or action | English | Brazilian Portuguese | Used / limit |
|---|---|---|---:|
| Garden gate | `Open` | `Abrir` | 5 / 6 |
| Shop hours | `Open` | `Aberta` | 6 / 6 |
| Gift box | `Open` | `Abrir` | 5 / 6 |
| Empty plot | `Plant a seed` | `Plante uma semente` | 18 / 18 |
| Seed picker | `Pick one` | `Escolha uma` | 11 / 12 |
| Ready to pick | `Pick strawberries` | `Colher morangos` | 15 / 16 |
| One item | `You picked 1 strawberry!` | `Você colheu 1 morango!` | 22 / 24 |
| Several items | `You picked {count} strawberries!` | `Você colheu {count} morangos!` | 24 / 26 |
| Watering can | `Refill for {coins} coins?` | `Encher por {coins} moedas?` | 21 / 24 |
| Full basket | `Your basket is full.\nMake room to pick more.` | `A cesta está cheia.\nAbra espaço para colher mais.` | 19 + 29 / 30 |
| First bloom | `[b]{pet}[/b] found a flower!` | `[b]{pet}[/b] achou uma flor!` | 22 / 24 |
| Return to garden | `Back to garden` | `Voltar à horta` | 14 / 15 |

## Two choices to check on screen

- **Pick** means *escolher* when the player chooses a seed and *colher* once the fruit is ripe. A seed picker asks the player to choose one seed, so *uma* refers to *semente*.
- **Singular and plural** use separate strings. With one strawberry the player sees *Você colheu 1 morango!* With twelve they see *Você colheu 12 morangos!*

## Checks before handoff

All 12 translations keep the source placeholders, formatting tags and line breaks in order. For the length check I used `12` for `{count}`, `25` for `{coins}` and `Pipoca` for `{pet}`. The two lines of the basket message are counted separately. Formatting tags take no visible space.

All lines fit the sample character limits with those values. The next check is in the game font, especially with a longer pet name or a larger price.

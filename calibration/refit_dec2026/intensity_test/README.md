# Rainfall intensity in the sediment equations (test, 3 Dec 2026)

Rainfall I30 from the event summary sheets (187 of 199 events), applied as a factor (I30/25)^e to soil movement and suspended load. The exponent is shared by the sites; b, K and A are refitted as in the December refit. Days without an I30 take a factor of 1. Statistics are pooled over the ten catchments, on days with observed sediment.

| | Soil movement daily NSE | 3-day NSE | Suspended daily NSE | 3-day NSE |
|---|---|---|---|---|
| No intensity term | 0.55 | 0.61 | 0.49 | 0.55 |
| Sheet I30, exponent 0.99 (soil movement), 1.06 (suspended) | **0.77** | **0.82** | **0.71** | **0.75** |
| I30 estimated from daily rain (exponent at its bound of 3) | 0.64 | 0.71 | 0.59 | 0.67 |

- An exponent of about 1 means sediment scales with runoff × I30, close to the EI30 idea behind the USLE.
- The spread of event errors (SD of log observed/predicted) falls from 1.76 to 1.44 for soil movement, and from 1.33 to 1.08 for suspended load.
- Daily rain explains only 9 % of the variance in log I30 (I30 ≈ 7.95 × rain^0.31). Estimated I30 therefore acts as a rain-amount term: it helps the largest events but leaves the event error spread unchanged (1.73).
- Measured I30 exists only for runoff days, so the term can be used to analyse these data but not, as it stands, in long-term simulations without an intensity input.

# Event scoring: rule fixed before scoring (18 December 2026)

Written and committed before any event is scored. The tablet-form results of the events are already known to the
scorers (S.G. and Claude); the scoring is therefore not blind, and the guards below take the place of a blind scorer.

## Events (18)
- The ten turning points of the main text: Urukagina (c. 2351), Šulgi 21 (2072), Šulgi 39 / Puzriš-Dagan (2054),
  Ibbi-Suen 3 (2024), Hammurabi takes Larsa (1763), Samsu-iluna loses the south (1739), Sargon II > Sennacherib (705),
  Esarhaddon (681), Cyrus (539), Darius I (521).
- The seven Kassite successions at Nippur (1332, 1307, 1281, 1263, 1254, 1245, 1232).
- Larsa under Babylonian rule, change point of 1756 BCE.

## Scope and moments
Each event is scored for the polity and region whose tablets were tested (e.g. the province of Larsa for 1763 and 1756),
at two moments: the 20 years before the event and the 20 years from it (the windows of the form test; for 1756 the
10-year scan windows).

## Scale and evidence
The twelve parameters and level definitions of the period codebook (SI Appendix, Codebook), unchanged: A reach (TERR,
HIER, FISC, COMM), B institutional economy (PAL, TEMP, TCTL, PRIV; PRIV reversed in the index), C control of writing
(BUR, SCHOOL, LAW, STD). 0 to 3 in half points, confidence L/M/H, a range where sources disagree. A score rests on quoted
statements with page references that speak to the window. Statements are drawn by a fixed rule: the OHANE chapter for
the state and period, the period statements already collected (915), and the main archive study for the event's site.
Statements that describe tablet form, format or layout are excluded from scoring (as in the period codebook).
New references are verified from source and added to Zotero (citation protocol).

## Change and rule
For each parameter, change = after − before. ΔA, ΔB, ΔC = mean change over the four parameters of each dimension.
- Institutional event: ΔB ≥ 0.5 or ΔC ≥ 0.5 (absolute value; reduction counts).
- Reach-only event: |ΔA| ≥ 0.5 and |ΔB|, |ΔC| < 0.5.
- No change: all three below 0.5.
Prediction: tablet form changes (protocol excess, q < 0.05 in the VAE run with site × type strata) at institutional
events and not at reach-only or no-change events.

## Test and reports
- 2 × 2 table of predicted against observed change; Fisher exact p.
- Spearman correlation of |ΔB| + |ΔC| with the form excess, permutation p (10,000).
- Both on (a) the literature-median scores before S.G.'s review and (b) the final scores after it; every change made
  in review is logged with its reason.
- Sensitivity: each event's ΔA, ΔB, ΔC moved by ±0.5 in turn; report how many predictions flip.
- Reported whatever the outcome. Methods states that the scorers knew the form results.

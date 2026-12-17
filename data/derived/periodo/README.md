# Period labels linked to PeriodO

Written by `analysis/scripts/110_periodo_crosswalk.py` from the PeriodO dataset (version and download date in
`periodo_version.json`; PeriodO data are CC0).

| File | Contents |
|---|---|
| `period_periodo_crosswalk.csv` | One row per pair of corpus period and PeriodO period, in four PeriodO authorities: CDLI (`p07ffbf`), British Museum (`p08m57h`), EAMENA (`p0m64td`) and Pleiades (`p03wskd`). Columns give the CDLI period entity and its current time range, the PeriodO URI, label, start and stop (ISO 8601 years as PeriodO stores them, so -1899 is 1900 BCE), spatial coverage, the match type and a note. `match = none` marks an authority with no suitable period. |
| `period_periodo_crosswalk.ttl` | The same mappings as SKOS triples, with the CDLI period entity (`https://cdli.earth/periods/N`) as subject. |
| `tablet_periodo.csv.gz` | Every tablet in the corpus (CDLI id), its corpus period, the CDLI period URI and the PeriodO URI of the CDLI definition. The 436 tablets labelled `other` are not linked. |

Match types follow SKOS. `exactMatch`: the same named period, with bounds within about 50 years. `closeMatch`: the same
period under another name (Uruk III and Jemdet Nasr, Early Old Babylonian and Isin-Larsa) or with bounds that differ by more.
`broadMatch`: the PeriodO period contains ours. `narrowMatch`: the PeriodO period is a part of ours (the listed parts
together cover it). `relatedMatch`: the two overlap but neither contains the other.

Points to know:
- Our labels come from CDLI, whose periodisation is the PeriodO authority `p07ffbf` (2016). Every corpus label except
  `other` has an exact CDLI definition there. Our `Hittite` label (the 2024 label, since merged by CDLI into Middle
  Hittite) is a close match to CDLI Middle Hittite.
- The PeriodO copy of CDLI is from 2016. Middle Elamite there is 1300-1000 BC; CDLI now gives 1500-1100 BC.
- British Museum and EAMENA have period definitions for almost all our labels; Pleiades has only broad
  regional periods (for example Akkadian-Ur III Mesopotamia), so most Pleiades links are `broadMatch`.
- EAMENA defines periods per region; its Hellenistic periods are defined for the Levant and its Achaemenid for Iran.
  EAMENA does not cover Anatolia, and the British Museum authority has no Near Eastern Hellenistic period.
- Reigns and dated turning points are not linked: PeriodO has no reign-level periods for Mesopotamian rulers.

# Walkthrough: reading the coverage grid

**Scope.** One recorded, synthetic snapshot (`example.json`). Nothing here searches live, crawls a site or calls a paid service. The grid shows bounded coverage for one fixed comparison. It says nothing about a real market or business.

**Denominator.** 5 planned cells. Result: **1 of 5 ranked, 1 of 5 verified absent, 3 of 5 unknown.**

## The fixed comparison

Every cell is judged against the same context. A capture that differs on any of these is not comparable.

| Field | Value |
| --- | --- |
| Query | example car brake and tire shop |
| Device | mobile |
| Engine | synthetic-search (fictional) |
| Observed on | 2026-12-04 |
| Surface | organic results |
| Requested depth | top 10 |

## The grid

This table was written by hand from the fixture. `test_cases.py` checks it against the program output.

| Cell | Status | Reason | What the capture shows |
| --- | --- | --- | --- |
| north | ranked | observed_within_requested_depth | Listed at position 4 in a complete top-10 organic capture. |
| east | verified_absent | complete_requested_depth | A complete top-10 organic capture with no listing. |
| south | unknown | incomplete_requested_depth | The capture stopped at 5 results and is marked incomplete. |
| west | unknown | missing_capture | No capture was saved for this cell. |
| central | unknown | context_mismatch | The capture is from the map pack (surface `map`), not organic results. |

## Why three cells stay unknown

Each unknown cell has its own reason, so a reviewer knows what would settle it.

- **south, partial capture.** Only 5 of the 10 requested positions were seen. The business could sit at positions 6 to 10. Absence is not proven. Settle it with a complete top-10 capture.
- **west, missing capture.** There is no observation. Settle it by capturing this cell under the same context.
- **central, map vs. organic.** A map-pack position 2 is a real result, but on a different surface. Counting it as organic rank would mix two surfaces. Settle it with an organic capture, or run a separate map-pack grid. The reason code says `context_mismatch`. The fixture shows that the differing field is `surface`.

"Verified absent" needs a complete capture that reaches the requested depth. A short, partial or missing capture never counts as absent.

## Other holds the program can give

- `ambiguous_capture`: two or more captures for one cell. The program will not pick one.
- `invalid_rank`: a rank outside 1 to the observed depth, or not a whole number.
- `missing_or_invalid_depth`: the capture does not say how deep it looked.
- `out_of_grid`: captures for cells outside the plan are listed separately and are not counted.

## Run it

```sh
python3 -B demo.py example.json
python3 -B -m unittest -v
```

## Limits

- Synthetic fixture only. No live search, production crawl or provider charge is in scope.
- One query, one device, one date and one surface per run. Comparing across them needs separate runs.
- The reason `context_mismatch` does not name the differing field. Read the capture to see it.
- A passing demo does not establish live runtime or practitioner acceptance.

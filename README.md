# TeamKinetic × Nottingham Trent University — intelligent brokerage prototype

Seven fictional records from the KTP candidate pack. **Standard-library Python only** for the executable engine; no accounts, credentials, paid tools or network calls. Jupyter is **optional**.

## Quick start

Extract the ZIP, open a terminal **inside this folder**, then run:

```bash
python matching_engine.py --case A
python matching_engine.py --case B
python -m unittest -v test_matching.py
```

On Windows, replace `python` with `py` if needed. Requires Python 3.8+.

## Change an input (same matching logic)

```bash
python matching_engine.py --case B --max-miles 5
python matching_engine.py --case B --safeguarding verified
python matching_engine.py --case A --online no --days Wed,Fri
python matching_engine.py --case B --digital no --one-to-one yes
python matching_engine.py --case B --interests "I want to support people one to one"
python matching_engine.py --case B --interests "Online is fine"
python matching_engine.py --case B --days Sat,Sun
python matching_engine.py --case A --json
```

`--interests` now changes **both** the interpreted volunteer preferences and the separate literal keyword baseline. A small interest lexicon identifies digital and one-to-one phrases, with matching source evidence. `--digital yes/no` and `--one-to-one yes/no` explicitly override this interpretation. **“Online is fine” is a delivery constraint, not a digital-support interest.** The same concept identifiers are used for volunteer interests and role activities, but the two phrase dictionaries remain inspectable and separate. For all other options, run `python matching_engine.py --help`.

## Interpret the results

- **Confirmed recommendations** (up to three): mandatory checks pass and at least one stated preference matches.
- **Potential matches — eligibility not yet confirmed**: relevant but distance or clearance needs human verification; **not ready for referral**.
- **Excluded**: a known mandatory constraint fails. Always visible in the audit, never in a recommendation list.
- **Feasible but no preference overlap**: retained in the audit, not silently recommended.
- **Source fields** reproduce the seven supplied fictional records. **Derived concepts** are generated at runtime from listing text via `CONCEPT_LEXICON`; matching evidence quotes its source phrase. The rules are human-authored and limited, not trained NLP.
- **Baselines**: literal token overlap from the volunteer's interests (no eligibility logic), and availability/distance-only filtering (deliberately mishandles missing information). They illustrate trade-offs, not performance claims.

## Included files

- `matching_engine.py` — full, editable matching algorithm and CLI.
- `test_matching.py` — 47 automated regression and boundary tests (including corrected missed phrasing, negative controls, interest interpretation and weekend availability).
- `executable_matching_prototype.ipynb` — **saved with executed results**; optional Jupyter demonstration, shared engine, case comparison and tests.
- `case_results.txt` and `test_results.txt` — captured execution evidence.
- `KTP_Intelligent_Brokerage_Enhanced_Note.docx` — supporting written note (under 1,000 words).
- `NOTE.md` — editable source of the note.

Lexicon-based matching is not a trained semantic model; unfamiliar expressions can be missed, and ambiguous phrases can create false positives; the lexicon is not proven to generalise. Weekend support is included for hypothetical custom records, though the seven supplied opportunities are all weekday roles. No real volunteers, TeamKinetic data or production platform are used. This prototype does not establish accuracy, fairness or real-world eligibility. AI assistance was used to generate and revise code, tests and documentation. The supplied code and automated tests were executed; applicants should independently review the work and disclose their actual involvement.

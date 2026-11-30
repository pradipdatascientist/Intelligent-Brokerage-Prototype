# TeamKinetic × Nottingham Trent University — intelligent brokerage prototype

Seven fictional records from the KTP candidate pack. **Standard-library Python only** for the executable engine; no accounts, credentials, paid tools or network calls. Jupyter is **optional**.

## Quick start

Open a terminal **inside this folder**, then run:

```bash
python matching_engine.py --case A
python matching_engine.py --case B
python -m unittest -v test_matching.py
```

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
- `KTP_Intelligent_Brokerage_Enhanced_Note.docx` — supporting written note.

Lexicon-based matching is not a trained semantic model; unfamiliar expressions can be missed, and ambiguous phrases can create false positives; the lexicon is not proven to generalise. Weekend support is included for hypothetical custom records, though the seven supplied opportunities are all weekday roles. No real volunteers, TeamKinetic data or production platform are used. This prototype does not establish accuracy, fairness or real-world eligibility. 

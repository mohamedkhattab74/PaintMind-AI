# PaintMind AI V1.1 stability report

## Second stability pass

The second pass keeps the existing catalog, prices, model and retrieval architecture. It separates explicit changes in the current message from stored requirements. Numeric values are parsed from the customer's text and validated before being committed. Informational state questions and comparisons leave the requirements unchanged. Ambiguous edits request clarification.

The previous implementation merged model-extracted values when a field's keyword appeared in the message. A reference to the old height could therefore authorize a guessed height, while replacement wording could fail to update length and width. Coat follow-ups could be classified as questions without applying the new count. A state question could enter the recommendation path. The interface also exposed signed budget differences and mixed Arabic and English units.

The [previous-revision capture](../results/conversations_before_second_pass.json) runs the original sequence against commit `72b94d0` with the local model. It records the actual responses and extraction traces. Model output can differ from the manual failure report. The [final reliability traces](../results/stability_confirmed/conversations_reliability.json) record the expected and actual canonical state and result after each turn in three fresh sessions.

### Expected canonical state by turn

All turns retain zero opening area, interior use and Fenomastic Wonderwall. The remaining fields are shown below.

| Turn | Length × width × height | Coats | Budget EGP | Wall area |
| --- | --- | --- | --- | --- |
| 1 | 4 × 5 × 3 m | 2 | 3000 | 54 m² |
| 2 | 4 × 5 × 3 m | 2 | 5000 | 54 m² |
| 3 | 4 × 5 × 3 m | 1 | 5000 | 54 m² |
| 4 | 4 × 5 × 3 m | 1 | 5000 | 54 m² |
| 5 | 6 × 4 × 3 m | 1 | 5000 | 60 m² |
| 6 | 6 × 4 × 3 m | 1 | 5000 | 60 m², read only |

The final estimate is 4.72–7.89 L, with 8 L purchased for a synthetic 2500 EGP. The remaining budget is 2500 EGP. The Streamlit browser session reproduced all six turns, displayed the official product link, and returned no saved room details after reset. Evidence is available in the [calculation capture](../assets/screenshots/v1-1-second-pass.jpg) and [state answer capture](../assets/screenshots/v1-1-state-answer.jpg).

The actual previous-revision capture reproduced the failure at turn 3, retaining two coats. Turn 4 corrected the count. Turn 5 retained 4 × 5 m and changed the height to 2.5 m, producing 45 m². Turn 6 retained those dimensions and returned a product card despite classifying the request as a question. The final traces can be compared turn by turn with that capture.

### Verification results

| Check | Result | Evidence |
| --- | --- | --- |
| Automated tests | 81 passed, 2 dependency deprecation warnings | `python -m pytest -q` |
| Development | 66/66 turns across 21 conversations | [Final development run](../results/stability_confirmed/conversations_development.json) |
| Held out | 15/15 turns across 5 conversations | [Final held-out run](../results/stability_confirmed/conversations_heldout.json) |
| Repeated original | 18/18 turns across 3 fresh sessions | [Final reliability run](../results/stability_confirmed/conversations_reliability.json) |
| Product explanation | Passed a two-turn live check | [Explanation trace](../results/explanation_live.json) |

The final runs used the local Ollama `qwen3:4b-q4_K_M` model with temperature zero and thinking disabled. The multilingual embedding model built the FAISS index from the existing catalog and guides. The evaluator checks canonical state after every turn, read-only behavior, displayed state answers, area and supported estimates against independent arithmetic. No held-out examples were used to adjust the implementation.

An earlier development run passed 66/66 and an earlier reliability run passed 18/18. Their records remain in [development](../results/conversations_development.json) and [reliability](../results/conversations_reliability.json). A later full run passed 66/66 development, 18/18 reliability and 15/15 held-out turns before the product-explanation response was added. Its records remain in [the earlier development run](../results/stability_final/conversations_development.json), [reliability run](../results/stability_final/conversations_reliability.json) and [held-out run](../results/stability_final/conversations_heldout.json). Three intervening launches were interrupted before saving a complete first conversation during refinements. The final runs above used the frozen implementation. The held-out set was evaluated twice and was not used to tune the implementation. The previous-revision capture is retained even where it failed.

### Scope and limitations

The implementation uses deterministic language patterns alongside model intent classification. Unrecognized wording can require clarification, and malformed model JSON can still interrupt a response. Comparison and state queries preserve the stored requirements. Only Wonderwall has enough verified coverage and package data for a full estimate. Prices are synthetic and exclude labor and primer. The small authored evaluations and three repeated sessions do not establish general reliability.

The security review scanned the repository for common credential patterns, private keys and local user paths. No matches were found. The local `.env`, virtual environment and cache are excluded from version control. No catalog expansion or new agent was added.

### Remote verification

A clean HTTPS clone of `v1.1-stability` at `4728931a8efa4b7938711f0bc90ccff3f30e8576` contained the README, screenshots, notebook, documentation, datasets and evaluation records. Using the existing pinned environment, the clone rebuilt 15 FAISS chunks, passed 81 tests, started Streamlit with a healthy response, and passed all six original turns against local Ollama. The [remote clone trace](../results/remote_clone_smoke.json) records the live responses. This check reused the installed environment and cached models. The subsequent publication commit changes only this report and adds the clone trace.

The final implementation commit is `fe4425dcf2b330650f5894a924c403569e893929`. The final report commit can be identified with `git log -1 --format=%H -- docs/V1_1_STABILITY_REPORT.md`. The final branch head can be checked with `git rev-parse HEAD`. A commit cannot contain its own hash. The final publication preserves `main` and the `v1.0.0` tag at `75460d22d1c8fffd91f2f7b3f4e1f51fbd4f14d5`.

### Earlier V1.1 pass

## Scope and preservation

The stability branch starts from the submitted `v1.0.0` commit. The product records, prices, model provider and core FAISS and LangChain architecture remain in place. No agent, fine-tuning or new products were added.

## Confirmed failures and fixes

| Stage | Observed cause | Correction |
| --- | --- | --- |
| Extraction | The English run returned the prefixed name `Jotun Fenomastic Wonderwall`. The Arabic run returned `Paint`, a guessed white color, one coat and null openings despite explicit instructions. | Normalize Arabic digits and spelling, match catalog aliases, recover explicit quantities and remove unsupported optional guesses. |
| Filtering | The V1 substring check searched for the full extracted name inside the shorter catalog name. A generic extracted name could also eliminate all candidates. | Resolve names to catalog names and include explicitly requested catalog records even when retrieval misses them. Preserve and display conflicts. |
| Calculation | No candidate reached the calculation function. An explicit zero was lost in the Arabic extraction. | Preserve zero openings and use existing area, coverage and package tools for supported records. Show the budget difference and label synthetic costs. |
| Memory | Model guesses from earlier turns could overwrite unchanged numbers. | Update numeric fields only when the current turn supplies relevant evidence. Reset clears the session. |
| Parsing | The first stability run returned a short JSON object for comparison and a nonnumeric coat value in Arabic. | Fill omitted optional fields, normalize explicit facts and validate finite numbers. Malformed JSON still produces an error. |
| Follow-up and display | Model-generated questions could ask for color or openings already supplied. Raw intent labels and English labels appeared in the interface. | Ask only for missing dimensions when needed. Render calculation results and source links directly, with Arabic labels for Arabic requests. |
| Unsupported requests | The first stability run substituted catalog products for an unknown paint and requested room dimensions for a warranty question. | Keep an explicit unknown name unmatched. Report unverified warranty information and suppress the unrelated follow-up. |
| Comparison and catalog | A comparison could be misclassified, and the catalog lacked text search. | Recognize explicit comparison requests, display catalog comparisons and add a name filter. |
| Follow-up memory | A model repeated dimensions on a budget turn and triggered the new-room reset, clearing the selected product. A later coat question was classified as a general question and skipped calculation. | Require explicit new-room evidence before clearing a product. Treat a contextual coat question as a calculation. |

The V1 capture is in `results/v1_reproduction.json`, including raw model calls and final responses. The first English capture had a correct 54 m² area and a retrieved technical sheet but no product card. The Arabic capture had 54 m², no product card and an unnecessary openings question. These are the actual observed outputs of this run, which differ in some fields from the original manual report.

## Calculation verification

For 4 × 5 × 3 m, gross and net walls are 54 m² when openings are zero. Two coats require 108 m² of coverage. The verified Wonderwall range is 7.6–12.7 m²/L, giving 14.21 L conservative and 8.50 L optimistic. The existing synthetic prices are 350 EGP for 1 L, 900 EGP for 3 L and 2,650 EGP for 10 L. The least-cost covering plan is two 1 L, one 3 L and one 10 L package, totaling 15 L and 4,250 EGP. The cost exceeds 3,000 EGP by 1,250 EGP. Other products lack sufficient verified coverage or package data for a complete estimate.

## Verification evidence

The original 29 tests remain. The expanded suite passed 47 tests with two dependency deprecation warnings. It includes deterministic normalization, mocked chain behavior and Streamlit AppTest checks for offline calculation, search, reset and invalid openings.

The first full live run recorded 24 of 28 steps passing across 21 scenarios. Its four failures and actual responses are preserved in `results/v1_1_previous_run.json`. The next run recorded 27 of 28 steps passing and is preserved in `results/v1_1_second_run.json`. An earlier interrupted run is in `results/v1_1_initial_partial.json`. Each live record includes expected values, actual output, pass status, failure reasons and attempt number. These checks use the real local Ollama model, with no automatic retries.

The final rerun passed all 28 steps across 21 scenarios, including 23 distinct prompts. Results are in `results/v1_1_live.json`. The original English and Arabic prompts each returned a sourced Wonderwall estimate of 8.50–14.21 L, 15 L purchased and 4,250 EGP in synthetic costs. The interface showed the 1,250 EGP budget excess. The Arabic response used Arabic labels and a source link. The final rerun followed the recorded fixes, so its score is a regression result on these examples and does not measure general accuracy.

The publication review checked the changed files for credential patterns and local user paths. The ignored environment, cache and virtual environment are excluded. The `v1.0.0` tag and `main` branch remain at their submitted commit.

## Files changed

`src/normalization.py` handles explicit facts and aliases. `src/schemas.py` handles partial JSON and validation. `src/chains.py` connects normalized facts to matching, calculations, memory and trace capture. `app.py` renders localized results and adds catalog search. The new tests cover these paths and Streamlit behavior. The live and trace scripts, recorded results, screenshot, notebook and documentation support verification.

The browser displayed both original prompts with sourced recommendations and the expected estimate. The calculator, catalog search, comparison and About views were inspected. The Arabic browser capture is in `assets/screenshots/v1-1-arabic.png`. The stage trace script records extraction, retrieval, filtering and calculation evidence in `results/v1_1_traces.json`.

The updated notebook was executed in a fresh Python 3.11 kernel. All 12 code cells executed without cell errors. The live model cell remains opt-in and the notebook reads recorded results by default.

## Run locally

Start Ollama and install `qwen3:4b-q4_K_M` as described in the README. In PowerShell from the repository root run the following commands.

```powershell
uv pip install --python .venv\Scripts\python.exe -r requirements.lock
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe evaluate_stability.py
.venv\Scripts\python.exe trace_stability.py
.venv\Scripts\python.exe -m streamlit run app.py
```

The default Ollama endpoint is `http://127.0.0.1:11434/api/generate`. Set `PAINTMIND_OLLAMA_ENDPOINT` in the environment if your server uses another port. Verification used a local server on port 11435.

## Limitations

Only Wonderwall has sufficient verified coverage and package data for a cost estimate. Prices remain synthetic. Arabic interface labels and follow-up questions are localized; catalog names and source documents remain in their original language. The model can still return invalid JSON or fail to interpret unfamiliar phrasing. The live suite checks the declared examples and does not establish general accuracy. LangChain emits two deprecation warnings.

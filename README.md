# Job-board application analysis work sample

## Files
- `job-board-applications.csv` — supplied dataset used for this analysis (1,206 source rows).
- `analyze_applications.py` — reproducible Python analysis for all three questions; writes summary tables and a chart.
- `manager_note.md` — findings, caveats, and recommendations.
- `analysis_output/` — generated CSV tables, data-quality checks, and `q3_reply_gap_chart.png`.

## Run it
Install the dependencies:
`python -m pip install pandas matplotlib`

Run from this folder:
`python analyze_applications.py job-board-applications.csv`

The script writes its result tables and chart to `analysis_output/`.

## Definitions and data checks
- Six duplicate application IDs were exact duplicate rows; one copy of each was retained (1,200 unique applications).
- Paid = monthly stipend greater than ₹0. Unpaid = ₹0.
- Missing `days_to_first_reply` is treated as no reply recorded. Mean and median reply times are calculated only for applications with a recorded reply.
- Missing source values are retained as `Unknown`.
- Twenty-one applications marked shortlisted or hired have only 0–1 steps recorded; five of these are marked hired. These records should be checked against the source system.
- `work_mode` labels have inconsistent casing/formatting (for example, `remote`/`Remote`, `hybrid`/`Hybrid`, and `on_site`/`On-site`). Standardize before comparing work modes.
- Role/source conversion rates should be read alongside the application-count table because some groups are small.
- The data is observational: the relationship between completed steps and shortlisting is an association, not proof of causation.

## AI assistance disclosure
ChatGPT assisted with drafting and refining parts of the Python analysis, chart-generation code, and manager-note wording. I checked the calculations against the supplied CSV, reviewed the generated outputs, and made the final decisions about the cleaning rules, interpretation, and recommendations.

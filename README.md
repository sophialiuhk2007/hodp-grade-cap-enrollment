# Did Harvard's A-grade cap change what students take?

A [Harvard Open Data Project](https://www.hodp.org/) analysis. Data: FAS Registrar enrollment reports, Fall 2021 – Fall 2026.

![Scorecard: the data shows no sign of six of seven student theories](figures/fig0_scorecard.png)

## The rule

- On 6 February 2026, a faculty committee made the proposal public.
- In May 2026, the Harvard faculty approved a cap on A grades. The vote was 458 to 201.
- The cap starts in Fall 2027.
- In each class, A grades are limited to **20% of the undergraduates, plus 4**.
- A- grades have no limit.

Sources: [The Crimson (proposal)](https://www.thecrimson.com/article/2026/2/6/faculty-propose-grade-cap/), [The Crimson (vote)](https://www.thecrimson.com/article/2026/5/20/fas-passes-a-grade-cap/), [Harvard Magazine](https://www.harvardmagazine.com/university-news/harvard-faculty-approve-a-cap-on-a-grades).

## 1. The rule allows about 36% A's, not 20%

![The rule lets about 36% of grades be A's](figures/fig2_cap_curve.png)

- The "+4" helps small classes most. A class of 5 can give an A to all 5 students.
- The typical class has 10 undergraduates. But the average student sits in a class of 114.
- We applied the rule to every real class. Across all students, the rule allows **36.2%** A's (average of 11 terms).

![The rule gives 35–37% A's in every term](figures/fig3_cap_by_term.png)

- The result is 34.8% to 37.2% in every term since Fall 2021.
- The rule does not say how to round, or if sections of one course share a cap. Other readings give 33.2% to 37.5%.
- The faculty committee estimated "about 34%".

## 2. Most student theories do not agree with the data

![Most blue dots are inside the grey band](figures/fig1_hypotheses.png)

**How to read this chart:**
- Each row is a group of courses.
- The dot shows how much the group grew, compared with all other courses.
- The grey band shows the normal range from earlier years.
- A blue dot inside the grey band means: 2026 was a normal year.

**Result:** No 2026 change is more than 1.4 standard deviations from the earlier years.

## 3. Students did not move into classes of five

![The bar at 5 did not change](figures/fig5_bunching.png)

- In a class of 5 or fewer, all students can get an A.
- If students wanted those classes, more classes would have exactly 5 students.
- In Spring 2026, 4.28% of classes had 5 students. In earlier springs, it was also 4.28%.

## 4. Fewer students take CS, but the drop started before the cap

![CS share of enrollments, 2021–2027](figures/fig4_cs_share.png)

- CS fell from 6.7% of all enrollments (Fall 2023) to 4.5% (Fall 2026).
- Compared with other courses, CS dropped 24 points from Fall 2024 to Fall 2025. Nobody knew about the cap then.
- From Fall 2025 to Fall 2026, CS dropped 26 points. That is almost the same.

![Six large courses, each fall](figures/fig7_courses.png)

## 5. Only a few departments changed more than usual

![Department changes in 2026](figures/fig6_departments.png)

- **Fall 2026, unusual drops:** Psychology (−20 points), Social Studies (−10 points).
- **Spring 2026, unusual drop:** Economics (−6 points).
- **Spring 2026, unusual rises:** Chemistry (+6 points), Physics (+19 points).
- We made about 40 comparisons. Chance alone can make some of them look unusual.

## What changed in this update

| Finding | Before | Now | Why |
|---|---|---|---|
| A's the rule allows | "about 37%" | **36.2%** (34.8–37.2% by term) | 37.2% was the highest term (Spring 2026). We now give the average of 11 terms. |
| Fall 2026 data | 15 Sep pull | **6 Oct pull** | The public archive now has a later report. |
| Sections cut in Fall 2026 | 171 | **110** | The later report has more sections. |
| Math 55a, Fall 2026 | 82, "highest ever" | **68** | Students leave Math 55a in the first weeks. 82 was an early count. |
| Mathematics, Fall 2026 | "unusual drop" | **normal** (z = −0.8) | Fall 2021 is now in the baseline. Math also dropped in 2021–22. |
| CS, Spring 2026 | "−26%" in the text | **−19.6%** | Text error. The table said −19.6%. |
| Baseline | Fall 2022 – Spring 2025 | **Fall 2021 – Spring 2025** | Fall 2021 added from the archive. |
| New data | — | **Spring 2027** (early) | Shown only as early data. It was pulled before the term. |

## Data

- Source: [FAS Registrar enrollment-report archive](https://registrar.fas.harvard.edu/links/archive/enrollment-reports).
- 12 terms, Fall 2021 to Spring 2027. 35,072 class rows.
- The data has counts for each class. It has no data about individual students.
- The raw files are not in this repository. [`data/README.md`](data/README.md) tells you how to get them.

## Method

- **Same courses only.** For each pair of years, we use only courses that had undergraduates in both years. A new or cancelled course does not count as a student choice.
- **Compare with all other courses.** We give each group's growth minus the growth of all other courses.
- **Compare with normal years.** We compare 2026 with the same change in earlier years (4 fall pairs, 3 spring pairs).
- **Uncertainty.** We resample courses 2,000 times to get a 95% confidence interval.
- **Class size.** One class = one registrar class number. Class size = number of undergraduates, because the rule counts only undergraduates.
- **Independent check.** [`scripts/verify.py`](scripts/verify.py) calculates the headline numbers again with plain Python. It shares no code with the analysis.

## Limits

- The cap starts in Fall 2027. The data shows only the time before it starts.
- Spring 2026 classes started before the proposal was public (6 February 2026). Students chose most Spring 2026 courses before they knew about it.
- We have only 3 or 4 earlier years. A small effect can hide in normal year-to-year change.
- Each report was pulled on a different day of the term. Some courses lose students in the first weeks.
- Spring 2027 data was pulled before the term started. It is not complete.
- First-year seminars are graded pass/fail, so the cap does not apply to them. Without them, the rule allows 35.8%.

## Run it yourself

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make          # analysis -> results/, figures -> figures/, then the independent check
```

Get the data first. See [`data/README.md`](data/README.md).

## Files

```
gradecap/         the analysis code (loader, rule, panel, class sizes, figure style)
scripts/          run_analysis.py, make_figures.py, verify.py
results/          every table the analysis writes; findings.json has the headline numbers
figures/          all charts in this README
data/README.md    where to get the raw data
```

Every number in this README comes from a file in `results/`.

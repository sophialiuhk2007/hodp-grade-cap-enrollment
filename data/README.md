# Data

All data comes from the **FAS Registrar enrollment-report archive**:
<https://registrar.fas.harvard.edu/links/archive/enrollment-reports>

Each report is an Excel file. It gives, for each class, the number of undergraduates,
graduate students and other students. The files are not in this repository. To run the
analysis, download them and save them here as CSV.

## Steps

1. Open the archive page. The links open Harvard SharePoint. You must sign in with HarvardKey.
2. Download each term in the table below.
3. Save the first sheet as CSV (UTF-8 or Latin-1).
4. Put the CSV in `data/raw/` with the file name in the table.
5. Run `make`. The loader checks the "Time run" date and the row count of each file.
   If a file is different, the loader stops with an error.

| Term | File name in `data/raw/` | "Time run" date | Rows | Use |
|---|---|---|---|---|
| Fall 2021 | `F21.csv` | 2021-10-08 | 2,758 | Earlier year (baseline) |
| Spring 2022 | `S22.csv` | 2022-03-22 | 2,891 | Earlier year |
| Fall 2022 | `F22.csv` | 2022-12-12 | 2,865 | Earlier year |
| Spring 2023 | `S23.csv` | 2023-05-17 | 2,946 | Earlier year (pulled late in term) |
| Fall 2023 | `F23.csv` | 2023-12-18 | 2,968 | Earlier year |
| Spring 2024 | `S24.csv` | 2024-03-19 | 3,059 | Earlier year |
| Fall 2024 | `F24.csv` | 2024-11-05 | 3,024 | Earlier year |
| Spring 2025 | `S25.csv` | 2025-03-26 | 3,031 | Earlier year |
| Fall 2025 | `F25.csv` | 2025-10-31 | 3,048 | Earlier year |
| Spring 2026 | `S26.csv` | 2026-03-24 | 3,057 | 2026 |
| Fall 2026 | `F26_2026-10-06.csv` | 2026-10-06 | 2,938 | 2026 |
| Spring 2027 | `S27_2026-11-19.csv` | 2026-11-19 | 2,487 | Early data only (pulled before the term) |
| Fall 2026, early pull | `F26_2026-09-15.csv` | 2026-09-15 | 2,877 | Only to test the effect of the pull date |

The Fall 2026 early pull (15 September) was the file in the first version of this analysis.
The archive now has a later pull (6 October). The analysis uses the later pull.

## What the files contain

The reports give counts for each class. They do not contain data about individual
students. They do contain instructor names. The loader drops that column, and no output in
`results/` contains names.

To use a different folder, set `GRADECAP_DATA=/path/to/folder`.

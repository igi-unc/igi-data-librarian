# reports/

Reports built from a search's merged output. Each lives in `<topic>_<YYYY-MM>/` and rebuilds itself
with one command, so no number in a report is maintained by hand:

```
bash reports/<dir>/render_report.sh
```

That prepares the report's tables from the search (`prepare_report_data.R`), then renders the Quarto
document to PDF through Typst, all inside one container image. The image and the shared plotting
folder are machine-specific and come from `search/config.sh` (`REPORT_IMAGE`, `PLOT_STYLE_DIR`); with
no style folder the report falls back to a documented plain theme and still renders.

**Read [REPORT_GUIDELINES.md](REPORT_GUIDELINES.md) before writing or revising a report**: what
belongs in one and what belongs in its README, how studies, patients and samples are counted, and the
label set and its fixed order.

Kept in each report's folder: the `.qmd`, the preparation script, the launcher, the prepared
`data/*.tsv`, the PDF, and a `README.md` holding the process detail and observations the report
itself leaves out. Not kept: Quarto and Typst intermediates and caches (`.gitignore`).

`labels.R` defines the report labels, their display order, which search verdicts collapse onto each,
and which labels carry patient and sample counts. Every report and every preparation script sources
it, so a table, a figure and a legend cannot disagree.

`palette.R`, keyed on `labels.R`, holds the label and access colours. They are Okabe-Ito hues
checked for colour-blind safety in R before first use; the file records the check, and records that
an earlier palette was rejected because `lens-plus` and `lens-minus` collapsed under protanopia.

| report | built from |
|---|---|
| `public_mpe_2026-12/` | [`searches/2026-12-17_public_mpe/`](../searches/2026-12-17_public_mpe/FINDINGS.md) |

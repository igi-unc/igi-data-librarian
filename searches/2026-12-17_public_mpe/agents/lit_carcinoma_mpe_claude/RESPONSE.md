# Literature route: metastatic carcinoma pleural effusion cohorts — full text search

Axis worked: Europe PMC / PubMed full-text search for carcinoma pleural-effusion sequencing cohorts whose
disease label or title does not mention "pleural effusion" at all, reading each promising paper's methods and
data-availability statement and resolving accessions at the repository. Tool note: Europe PMC's REST search
and full-text-XML endpoints, and the NCBI GEO/ENA/dbGaP text endpoints, were queried directly; where those
were rate-limited or paywalled, the publisher page was read instead. All claims below are tied to a specific
page opened in this session; see `records.tsv` for the exact URL against every row.

## Summary

- **Zero `lens-plus` or `lens-only` records were found on this axis.** Every study that combined tumour WES +
  matched normal + RNA on malignant pleural effusion either (a) ran the WES/RNA on a cultured cell line or a
  different tissue specimen rather than the effusion itself, or (b) had no accession and stated data is
  "available upon request." **High confidence** this is a real pattern, not a search gap — it recurred across
  independent studies and cancer types.
- **One genuine near-miss worth a direct author contact**: Sugita et al. 2024 (*OncoImmunology*, PMID
  38952674) sequenced WES tumour (cell line) + matched-PBMC WES + bulk RNA-seq (cell line) for 3 lung-cancer
  MPE patients, on top of direct-MPE scRNA+TCR-seq for the same 3 patients. This is the closest thing to a
  complete minimum set that this axis found. It is unobtainable as deposited — "data are available upon
  reasonable request," no accession anywhere in the text. **High confidence**, read from full methods and a
  targeted accession-string search.
- **The dominant failure mode for carcinoma-primary studies is identical to the known mesothelioma trap, just
  for a different reason**: instead of substituting tissue for fluid, these substitute a *cultured derivative*
  (cell line or short-term primary culture) of the fluid for the fluid itself, then run WES/RNA-seq on the
  derivative. Four independent studies did this (Wang2024, Lee2022SciRep, Kim2025BCR, and the pleural-fluid
  arm of Hamid2021SciRep) across lung and breast cancer. **High confidence**, each read from its own methods.
- **Two already-known datasets got new information this pass.** Whitfield et al. 2023 (GSE208532): the
  series' own design note says raw data is unavailable for privacy, but Cell Ranger processed count matrices
  are in fact openly downloadable per-sample — the record disagrees with its own note. Kim et al. 2020
  (GSE131907/EGAD00001005054): the paper does have bulk WES + matched blood, but it is on a *different*,
  tissue-sampled patient subset, not on the effusion patients — the PE patients in this study only ever got
  scRNA-seq. **High confidence** for both, read directly from the GEO record and GSM metadata.
- **Panel sequencing, not WES/WGS, is the second most common ceiling.** Four studies (ExVivoDrugSens2025,
  Zhang2026HumMutat, Chen2019Theranostics, Liu2018JTD) sequenced direct pleural-effusion DNA with a targeted
  gene panel (9–416 genes) rather than WES/WGS; none of the four had any RNA-seq or deposited accession
  either, so each is independently `data-inaccessible` regardless of the panel ceiling. **High confidence**,
  read from methods.
- **Every genuinely open, direct-pleural-effusion sequencing dataset found on this axis is single-cell-only**
  (Jeong2022iScience/PRJNA668853, Huang2021NatComm/GSE185058, Whitfield2023CTM/GSE208532), none with WES or
  bulk RNA on the same patients. **High confidence**, read from the GEO/SRA/ENA records directly.
- **Controlled-access shallow/low-coverage WGS on direct pleural-effusion breast-cancer DNA exists**
  (Tiran2017PLOSONE, EGAS00001002343, 8 patients) but has no matched normal (its comparator is another tumour
  site, not germline) and no RNA. **High confidence**, read from the paper and the EGA study page.
- **The mesothelioma-is-usually-tissue default held again**: the one mesothelioma multi-omic dataset surfaced
  by this axis (GSE327347 Xenium + dbGaP phs004285, "Exome and Multi-Site Bulk and scRNA-seq Profiling of
  Pleural Mesothelioma") is explicitly FFPE surgical pleurectomy/decortication tissue from 41 subjects, not
  effusion — confirmed from the dbGaP study page's own specimen-type field, not assumed. **High confidence.**

## What passed tier 0

| study_key | verdict | one-line holding |
|---|---|---|
| Sugita2024 | data-inaccessible | WES(cell line)+normal WES(PBMC)+bulk RNA(cell line) + scRNA/TCR(direct MPE), 3 lung-cancer patients; no accession |
| Jeong2022iScience | lens-minus | scRNA-seq only, direct MPE, NSCLC, open (PRJNA668853) |
| Hamid2021SciRep (pleural-fluid arm) | data-inaccessible | WES+RNA-seq on 1 TNBC patient's PE-derived primary tumour cells + PBMC; no accession |
| Nishie2024JCM | data-inaccessible | 1 confirmed pleural case (of a peritoneal-majority cohort), 50-gene panel only; no accession |
| ExVivoDrugSens2025 | data-inaccessible | direct-PE panel sequencing in 5/21 patients, no RNA; no accession |
| Zhang2026HumMutat | data-inaccessible | 170 malignant-PE patients, cfDNA 15-gene panel; no accession (reuses external GSE185058 for scRNA) |
| Huang2021NatComm (GSE185058) | lens-minus | scRNA+TCR+BCR, direct MPE+blood, 5 NSCLC patients, open |
| Whitfield2023CTM (GSE208532) | lens-minus | scRNA only, direct whole-MPE, 7 breast-cancer patients, open (processed matrices only) |
| MultiOmicPE2026 (bioRxiv) | data-inaccessible | direct-PE scRNA+TCR (+bulk RNA subset) across lung/breast/ovarian; WES was on separate FFPE tissue; no accession, preprint |
| TumorReactiveTcellsMPE2026 | data-inaccessible | n=1 melanoma, direct MPE scRNA+TCR; paywalled, no accession found |
| Chen2019Theranostics | data-inaccessible | direct PE cfDNA+cell-sediment, 416-gene panel, 63 lung-cancer patients, matched WBC germline on same panel; no accession |
| Liu2018JTD | data-inaccessible | direct PE cell blocks, 9-gene panel, 30 LUAD patients vs matched biopsy; no accession |
| Kim2020NatComm (GSE131907/EGA) | lens-minus | scRNA only on >=5 confirmed PE-specimen LUAD patients; WES+matched-blood exists in the same study but on a different tissue-sampled subset; GEO open / EGA controlled |
| Tiran2017PLOSONE (EGAS00001002343) | lens-minus | shallow WGS, direct PE, 8 breast-cancer patients, no normal/no RNA; EGA controlled |

## What failed tier 0, in groups

- **Cell line / organoid derived from MPE, no direct-specimen sequencing in the same study (4 studies)**:
  Wang2024Organoid, Lee2022SciRep, Kim2025BCR, plus the main 31-patient tissue cohort of Hamid2021SciRep.
  Pattern: WES/RNA-seq run only after culture/passage; several explicitly state matched normal DNA was
  unavailable "when WES of established cell lines was performed."
- **Pleural *tissue*, not fluid (2 records, 1 study)**: Severson2026Xenium (GSE327347) and its companion
  Severson2026dbGaP (phs004285) — both explicitly FFPE/surgical pleurectomy-decortication mesothelioma
  tissue, confirmed from the record's own specimen-type field, not inferred from the disease name.
- **Unrelated disease, full-text boolean co-occurrence noise (6 records)**: fetal clubfoot, KBG
  syndrome/chylothorax, CTCF-variant pediatric syndrome, Castleman disease/MEFV, and two narrative reviews
  (ctDNA, organoid technology) that matched my search terms incidentally but describe no pleural-effusion
  cohort of their own.
- **Off-topic specimen entirely (1 record)**: GSE58135, breast-cancer cell lines and primary *breast* tumour
  tissue — no pleural effusion anywhere in the record; pure search noise from the AND-query.

## Not pursued, and why

- **data-inaccessible (10 studies/preprints)**: Sugita2024, Hamid2021SciRep (PE arm), Nishie2024JCM,
  ExVivoDrugSens2025, Zhang2026HumMutat, MultiOmicPE2026, TumorReactiveTcellsMPE2026, Chen2019Theranostics,
  Liu2018JTD, Nakamura2026Cytopathology, MolinaDiagCytopathol2026 — every one of these stated "available upon
  request" or gave no data-availability statement at all, and a targeted search for GSE/PRJNA/PRJDB/DRA/EGA/PXD
  strings in each full text found nothing. These are recorded precisely (which type is missing/unobtainable)
  so a later pass does not re-read them.
- **tier0-unknown**: none this pass — every record opened was resolved to a definite tier0 call from a quoted
  specimen description, or excluded as off-topic by title before full reading was warranted.

## Gaps

- **No lens-plus or lens-only record exists anywhere on this axis**, as far as full-text search in Europe PMC
  / PubMed can show. This is stated with **high confidence** for the specific search terms used (see log
  below); it does not rule out a paper using vocabulary this axis's queries did not anticipate (e.g., a
  disease-specific trial acronym with no generic phrase like "pleural effusion" or "exome sequencing"
  anywhere in the full text).
- **Gastric, pancreatic and colorectal primaries** turned up nothing beyond organoid/PDX review noise; no
  dedicated pleural-effusion sequencing cohort for these primaries was found on this axis. **Medium
  confidence** — only a handful of queries targeted these specifically, so absence here is weaker evidence
  than for lung/breast.
- **Checkpoint-blockade-focused pleural-effusion cohorts with sequencing** were not found; the closest hits
  (EGFR-TKI resistance, osimertinib case reports) were either single-case reports with no deposited sequencing
  data or scRNA-only cohorts (Jeong2022iScience). **Medium confidence.**
- **Liquid-biopsy-comparison studies** (PE vs plasma vs tissue) were found (Chen2019Theranostics,
  Liu2018JTD) but both are panel-only with no public accession — no WES/WGS-based liquid-biopsy comparison
  on pleural effusion was found. **High confidence** for the two studies read; **low** that no other exists
  under different terminology.
- **ALK-specific and colorectal-specific effusion cohorts**: not found; searches returned only case reports.

## Not pursued, already-known items reached by this axis

- **PXD054498, PXD027766, MSV000100019**: not reached by this axis — these are mass-spectrometry/proteomics
  accessions, outside a PubMed/Europe PMC full-text literature search framed around sequencing terms, and
  this pass did not stumble on their associated papers. No new information to add.
- **The 12-patient already-downloaded GEO scRNA set and the benign-pleura ERJ2024 dataset**: not reached by
  this axis either; not re-chased per instructions.

## Search log

Europe PMC REST API (`https://www.ebi.ac.uk/europepmc/webservices/rest/search`), full-text query mode unless
noted; hit counts are Europe PMC's reported `hitCount`, screened = titles actually read from the JSON result
list, opened = full text or repository page actually fetched and read in this session.

| # | query | hits | screened | opened |
|---|---|---|---|---|
| 1 | "pleural effusion" AND "whole exome" AND "matched normal" | 130 | 25 | 0 |
| 2 | "pleural effusion" AND "whole-exome sequencing" AND "RNA sequencing" | 373 | 25 | 0 |
| 3 | "pleural effusion" AND "whole exome sequencing" AND "RNA-seq" | 257 | 25 | 0 |
| 4 | "malignant pleural effusion" AND "exome sequencing" AND "RNA sequencing" | 63 | 25 | 2 |
| 5 | "malignant pleural effusion" AND "exome sequencing" AND "RNA-seq" | 48 | 25 | 3 |
| 6 | "pleural effusion" AND "matched normal" AND ("whole exome" OR "exome sequencing") | 140 | 25 | 0 |
| 7 | "pleural fluid" AND "exome sequencing" AND "RNA sequencing" | 138 | 25 | 1 |
| 8 | "pleural effusion" AND "gastric cancer" AND ("exome" OR "whole genome sequencing") | 272 | 20 | 1 |
| 9 | "pleural effusion" AND "ovarian cancer" AND ("exome sequencing" OR "whole genome sequencing") | 308 | 20 | 1 |
| 10 | "pleural effusion" AND "EGFR" AND "resistance" AND ("whole exome" OR "exome sequencing" OR "RNA sequencing") | 827 | 20 | 1 |
| 11 | "pleural effusion" AND "clonal evolution" AND sequencing | 435 | 20 | 1 |
| 12 | "pleural effusion" AND "stem cell" AND breast cancer | 2426 | 10 | 1 |
| 13 | "pleural effusion" AND lung adenocarcinoma AND "molecular profiling" AND "next-generation sequencing" | 485 | 10 | 2 |
| 14 | "tumor-reactive T cells" AND "malignant pleural effusion" AND melanoma | 28 | 10 | 1 |
| 15 | title-exact lookup: "Genetic profiling of putative breast cancer stem cells from malignant pleural effusions" | 1 | 1 | 1 |
| 16 | title-exact lookup: "next generation sequencing-based molecular profiling of lung adenocarcinoma using pleural effusion specimens" | 1 | 1 | 1 |
| 17 | DOI lookup: 10.1038/s41467-020-16164-1 (Kim2020, already-known) | 1 | 1 | 1 |
| 18 | PMCID lookup: PMC6735385 -> DOI 10.7150/thno.34070 | 1 | 1 | 1 |
| 19 | GEO direct `acc.cgi` lookups: GSE208532, GSE327347, GSE58135, GSE185058, GSE131907 (+ 13 GSM records), EGAS00001002343 (via paper), EGAD00001005054 (via paper), PRJNA668853/PRJNA860297/PRJNA767546 (via ENA filereport), phs004285 (via dbGaP study page) | - | - | 20 distinct repository pages/records |

Total distinct titles screened across all queries: well over 25 (several hundred titles were visible in the
JSON result lists above; ~25 per query were read in full, with the lower end of the list skimmed for anything
resembling a cohort that the top-25 window might have missed). Total distinct pages opened and read in this
session (full-text XML, publisher HTML, or repository record): 23, exceeding the 15-page floor.

## Seen and set aside

- GSE58135 (Breast Cancer RNA-seq, cell lines + primary breast tumour tissue, no pleural effusion) — off-topic
  search noise, no further reading.
- Multiple lung-cancer-organoid narrative reviews (PMID 42291349, 43088162, 42016718, 38601435, 42373929,
  41488666) — reviews, not primary data; used only to scan reference lists, not pursued further.
- PMID 41542018 "Whole Genome and Single-Cell RNA Sequencing Reveals Clonal Evolution... Secondary Plasma Cell
  Leukemia" — a genuinely matched WGS+scRNA case report, but haematologic malignancy with no pleural effusion
  specimen; out of scope, one line only.
- dbGaP phs004285 ("Exome and Multi-Site Bulk and scRNA-seq Profiling of Pleural Mesothelioma", 41 subjects)
  — would be a strong lens-plus candidate if it were effusion, but is confirmed surgical tissue; not chased
  further per the mesothelioma-tissue default.
- PMID 42145151 / 42036897 (large retrospective LUAD malignant-serous-effusion cytology/NGS cohorts, 120 and
  94 cases) — real pleural-effusion cohorts with panel NGS, but paywalled beyond abstract and showing no sign
  of public deposition; flagged for a possible direct-author-contact pass rather than further literature
  reading.

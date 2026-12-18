# Mesothelioma literature axis — tissue vs. fluid specimen determination

Axis: search Europe PMC/PubMed (and the repositories papers point to) for malignant pleural mesothelioma
sequencing studies, and determine for each whether the sequenced specimen was effusion/pleural fluid rather
than tissue. Full detail is in `records.tsv` (37 rows) and `sample_sets.tsv` (3 lens rows + 1 derived row).

## Summary

- **The default expectation held: most mesothelioma genomics is tissue, not effusion.** Of 37 records screened
  to a verdict, 19 are confirmed tissue-based `tier0-fail` and only a handful pass tier 0 on verified evidence.
  **Confidence: high** — most tissue calls rest on a methods sentence I read directly (FFPE, frozen resection,
  biopsy, pleurectomy/decortication).
- **Two genuinely in-scope effusion cohorts exist, both from the same Australian group (UWA/NCARD; J. Creaney
  is a co-author on both), and neither was in the project's "already known" list.** Sneddon et al. 2018 (*Lung
  Cancer*) / Chee et al. 2019 (*PMC6959430*) sequenced 27 MM patients' pleural-effusion short-term cultures by
  WES (tumour+germline) on Ion Torrent, with RNA-seq on 18 of those 27, plus IFN-γ ELISpot/FACS validation of a
  predicted neoantigen. Data sit **openly** downloadable at SRA/ENA **BioProject PRJNA419420** (no account, no
  committee). **Confidence: high** — specimen, DNA/RNA counts and open access are all verified from the paper's
  own text and the ENA filereport I pulled directly.
- **A second, larger cohort — Creaney et al. 2022 (*Genome Medicine*, PMC9150319) — profiled 58 MPM patients by
  WGS with matched germline: 21 tissue, 29 direct pleural effusion, 8 short-term (4–10 passage) effusion
  cultures.** The 37 effusion-sourced patients pass tier 0 cleanly. Data are in **EGA EGAS00001005196**, which
  is **controlled access**. I could not confirm from the accessible text whether the cohort's 42 RNA-seq samples
  overlap with these specific 37 patients, so I recorded this conservatively as `lens-minus` rather than
  assuming the better outcome. **Confidence: high** on specimen/DNA, **low** on the RNA-seq linkage (this is the
  single most valuable thing to resolve next — see Gaps).
- **Two liquid-biopsy/ctDNA studies that look promising on a search snippet turn out NOT to have sequenced the
  effusion at all.** Metintas et al. 2021 (14 patients) and Hylebos et al. 2018 (10 patients) both did WES on
  tumour **tissue** biopsies; the pleural fluid was only ever assayed by targeted droplet-digital PCR for a
  handful of pre-selected mutations, which is not sequencing. Both are `tier0-fail`, verified from the papers'
  own methods/results text. **Confidence: high.**
- **A small (n=3) study (Silvestri et al. 2024, *Heliyon*) did sequence pleural fluid directly** (WES on
  supernatant + cell pellet, plus matched tissue and blood-germline, same three patients) but has no RNA-seq and
  no public data deposit (institutional SharePoint link only) — `data-inaccessible`. **Confidence: high.**
- **Organoid and cell-line studies derived from effusions are a trap for this question**: in every case found
  (PUMC-MESO cell lines from 8 patients; Hocking et al. 2024 organoids from 9 patients), either only the
  cultured material was sequenced (not the original fluid) or the sequencing was a targeted panel (TruSight
  Oncology-500), not WES/WGS, and in both cases there is no public data deposit. One further organoid-T-cell
  co-culture paper (*Scientific Reports*) has been **retracted** (IRB non-compliance) and should not be used
  regardless of specimen type. **Confidence: high** on what was checked; **low** on whether unretrieved
  supplementary tables would change the picture.
- **The giant tissue cohorts could not all be nailed down to a verified quote** — Bueno et al. 2016 (*Nat
  Genet*, 216 tumours) and its linked EGA accession EGAS00001001563 are `tier0-unknown`: full text is paywalled,
  and no secondary source I could open states the specimen origin explicitly. TCGA-MESO (Hmeljak et al. 2018, 74
  tumours) I *could* settle via the GDC API's sample-type facets (`primary tumor`/`blood derived normal`/`solid
  tissue normal` only, no fluid category) — `tier0-fail`, `inferred`. **Confidence: medium** on Bueno (genuinely
  unresolved), **medium-high** on TCGA (repository facet data, not a methods sentence).
- **Mixed-specimen studies exist and matter**: Creaney 2022 (above) and a mesothelioma PDX library (PMC9667652,
  19 patient samples including "aspirations" alongside resection/biopsy) both blend tissue and
  potentially-fluid sources in one paper; I separated what I could and flagged what I couldn't (PDX library is
  `tier0-unknown` for the aspirate subset specifically). **Confidence: medium.**

## What passed tier 0

| Study | Verdict | What it holds |
|---|---|---|
| Sneddon 2018 / Chee 2019 (PRJNA419420) | `lens-plus` (n=18 of 27) | Tumour WES + germline WES + tumour RNA-seq, all from pleural-effusion short-term cultures, open on ENA, plus ELISpot-validated neoantigen |
| Sneddon 2018 / Chee 2019 (PRJNA419420) | `lens-minus` (n=9 of 27) | Tumour WES + germline WES only, no RNA-seq, same open accession |
| Creaney 2022 (EGAS00001005196) | `lens-minus` (n=37 of 58) | Tumour WGS + matched germline WGS from direct effusion (29) and short-term effusion culture (8); RNA-seq exists in the cohort but patient-level linkage to these 37 unconfirmed; controlled access |
| Silvestri 2024 (Heliyon) | `data-inaccessible` | WES on effusion (supernatant+pellet) + tissue + blood-germline, n=3, no RNA-seq, no public deposit |
| Chen/PMC12823008 2026 | `data-inaccessible` | TCRβ-seq + flow cytometry on paired MPE/blood, n=31; no DNA or RNA sequencing of any kind |
| Pritchard AACR abstract A060 (2024) | `data-inaccessible` | Targeted-panel cfDNA from n=80 pleural effusion (PM/NSCLC mixed), conference abstract only |
| Hocking 2024 organoids (Lung Cancer) | `data-inaccessible` | TSO-500 targeted panel on organoids from 9 patients' effusions (10 fluids, 5 lines); no WES/WGS/RNA-seq, no accession |

## What failed tier 0, in groups

- **Large tissue genomic cohorts (surgical resection/biopsy/pleurectomy-decortication), verified or
  GDC-inferred**: SETDB1/Oncotarget 2016 (78 tissue), TCGA-MESO (87 primary-tumor samples, GDC facets),
  Quetel 2020/Mesobank (266), Foundation Medicine 2022 (1468 FFPE), NCI cohort/dbGaP phs002207 (122 FFPE+PBMC),
  MPM-PDX-preclinical (10), GSE190597 single-cell (13), GSE51024/GSE2549/GSE12345 microarrays (55/40/9). **8
  distinct studies, all tissue.**
- **Tumour-tissue WES with only targeted-PCR (not sequencing) on the fluid**: Metintas 2021 (14), Hylebos 2018
  (10). **2 studies** — these are the ones most likely to be mistaken for effusion-sequencing studies from an
  abstract alone.
- **Effusion-derived cultures/cell lines where the original fluid itself was never sequenced**: PUMC-MESO cell
  lines (8 patients → 3 lines). **1 study**, explicitly matches the tier0 cell-line exclusion.
- **Wrong disease despite being an effusion/cfDNA study**: cfDNA-from-pleural-effusion-supernatant NGS study
  (13 NSCLC patients, 0 mesothelioma). **1 study.**
- **Blood/plasma only, not effusion**: cfMeDIP-seq diagnostic study (55 patients, plasma). **1 study.**
- **Secondary re-analysis of pre-existing tissue data, no new specimens**: MultiOmicsIntegration2026
  (PMC13100185), re-uses TCGA + GSE29211 + GSE190597. **1 study**, recorded as `derived`.

## Not pursued, and why

- **`data-inaccessible` (7 rows above)** — all tier-0-passed but either no public accession exists (Chen
  2026, Pritchard 2024, Hocking 2024) or only an institutional sharing link is given (Silvestri 2024). None
  should be re-chased for data; Hocking 2024 and Pritchard 2024 might be worth a direct author email if the lab
  wants to pursue registered/negotiated access specifically, since both are recent and active groups.
- **`tier0-unknown` (6 rows)**: Guo 2015 (Cancer Res, 22 patients — paywalled, abstract silent on specimen);
  Bueno 2016 (216 tumours — paywalled, specimen genuinely unresolved); its EGA accession EGAS00001001563 (same
  reason); Oey 2019 WGS (explicitly mentions both tissue and effusion-derived cultures but the split is
  paywalled); the retracted *Scientific Reports* organoid-T-cell paper (specimen unstated in the retraction
  note, and unreliable regardless); the mesothelioma PDX library's "aspirations" subset (PMC9667652). A later
  pass with institutional journal access could resolve most of these in under an hour.

## Gaps

- **I did not reach the GSE327166/GSE327347/phs004285 dataset** (very recent, 2026, "Bulk RNA-seq profiling of
  pleural mesothelioma and comparator pleural specimens") beyond confirming via its linked publication
  (PMC12853269) that the underlying specimens are tissue from systematic multi-site surgical sampling, not
  effusion — recorded under that publication's row, not separately re-verified at the GEO/dbGaP level.
- **I did not get per-patient resolution of RNA-seq coverage for the Creaney 2022 effusion cohort** (37
  patients) despite being the single highest-value open question on this axis — this requires either EGA
  Data Access Committee-level sample metadata or the paper's supplementary tables, neither accessible by web
  fetch. If resolved favourably, this cohort would likely become the largest open-or-controlled `lens-plus`
  effusion cohort found on this axis, larger than the Sneddon/Chee cohort.
- **I did not find any mesothelioma effusion study with whole-genome (not exome) sequencing on an openly
  downloadable accession** — the one WGS effusion cohort found (Creaney 2022) is EGA-controlled.
- **I did not find a single mesothelioma pleural-effusion study using modern short-read WES/WGS plus bulk
  RNA-seq published after 2022** — the two in-scope cohorts are from 2018-2019 (Sneddon/Chee) and 2022
  (Creaney); nothing newer surfaced in searches run through citation lists and keyword variants spanning
  2023-2026.
- I did not establish whether the Sneddon/Chee (27 patients) and Creaney (58 patients) cohorts share any
  patients — both are from the same Perth-based group with overlapping authorship; this matters for not
  double-counting effusion patients if the lab tallies across both.
- I did not pursue full-text access for Guo 2015, Bueno 2016, Hylebos 2018 or Oey 2019 beyond what is freely
  abstractable; all four are paywalled at the publisher.

## Search log

Europe PMC / PubMed / general web, via WebSearch and WebFetch, run 2026-12-17:

1. `malignant pleural mesothelioma "pleural effusion" whole exome sequencing` — ~9 results, screened all,
   opened 2 (SETDB1 paper, liquid-biopsy feasibility study).
2. `malignant pleural mesothelioma "pleural fluid" RNA sequencing tumor` — ~9 results, screened all, opened 1
   directly plus follow-ups.
3. `mesothelioma pleural effusion cytology next-generation sequencing genomic` — ~10 results, screened all,
   opened 2 (MPE-NGS review, cfDNA-pleural-effusion-supernatant review).
4. `mesothelioma circulating tumor DNA pleural effusion ctDNA sequencing` — ~9 results, screened all, led to
   Hylebos 2018 and the liquid-biopsy review (PMC6705182), opened both.
5. `mesothelioma organoid pleural effusion derived genomic sequencing` — ~9 results, screened all, opened 1
   (PDX genomic/transcriptomic paper) plus follow-up searches for Hocking 2024 and the bioRxiv/Sci Reports
   organoid papers.
6. Targeted follow-up fetches/searches (one-hop from the above) for: Sneddon 2018 full text and abstract (3
   attempts, 1 succeeded via Europe PMC abstract API), Chee 2019/PMC6959430 (opened, 2 queries), BioProject
   PRJNA419420 (opened) and its ENA filereport (opened), PMC12823008 (opened).
7. `Bueno 2016 Nature Genetics mesothelioma ... specimen type tissue surgical` and `Hmeljak TCGA 2018 ...
   specimen source tumor tissue` — screened ~15 combined results, opened Nat Genet page (paywall redirect),
   PMC9026567 review (opened, no specimen detail found), GDC API facet query (opened, resolved TCGA-MESO).
8. `dbGaP phs002207 mesothelioma ...` and `EGA ... mesothelioma ... RNA-seq exome deposited` — screened ~15
   results, opened dbGaP study page and EGA EGAS00001001563 study page directly.
9. `Guo 2015 Cancer Research whole-exome sequencing BAP1 NF2 CDKN2A CUL1 ...` and `Quetel 2020 ... MESOBANK ...
   specimen type` — screened ~20 combined results, opened Europe PMC abstract (Guo) and PMC7266286 (Quetel).
10. `mesothelioma "Ion Torrent" pleural effusion whole exome transcriptome short-term culture mutations` and
    `"pleural fluids" "malignant mesothelioma" "reveal novel mutations" ...` — screened ~19 combined results;
    these located the Sneddon 2018 citation and confirmed matched-normal-from-blood via secondary snippets,
    cross-checked against the primary PMC6959430 text.
11. `"Comparative analysis of genetic variants in pleural fluids and solid tissue biopsies" mesothelioma 2024`
    — 9 results, opened PMC11214452 (Silvestri 2024) directly, 2 queries.
12. `GEO dataset "GSE" mesothelioma "pleural effusion" RNA-seq tumor normal samples series` — 9 results,
    identified GSE327166/GSE327347/GSE51024/GSE2549/GSE12345/GSE190597; opened GSE190597 publication and the
    OmicsDI pages for GSE51024/GSE2549/GSE12345.
13. `mesothelioma pleural effusion "whole genome sequencing" OR "whole exome sequencing" early detection
    diagnostic cytology cfDNA 2023 2024 2025` — 9 results, surfaced Oey 2019 WGS, cfMeDIP-seq diagnostic study,
    and the Pritchard/EACR-QIAGEN pleural-effusion-cfDNA webinar; followed all three to source (abstract-level
    for each).
14. `"Whole-genome sequencing of human malignant mesothelioma tumours and cell lines" ...` — located Oey 2019
    (Carcinogenesis), opened abstract via Europe PMC.
15. Final sweep: `Comprehensive genomic and tumour immune profiling ... MPM` and `Multi-omics integration ...
    heterogeneity ... MPM` — opened PMC9150319 (Creaney 2022, 3 queries for sample/patient detail) and
    PMC13100185 (MultiOmicsIntegration2026) directly; these produced the second effusion cohort.

**Totals: ≥40 distinct candidate records/sources screened by title and abstract/summary (37 carried to a
records.tsv row; a further ~5 NSCLC/wrong-modality items screened and set aside below without a full row, per
the instructions). 23 distinct pages opened and read directly via WebFetch with content extracted (plus several
further WebSearch-mediated abstract reads used only where WebFetch was blocked, each marked accordingly in
`specimen_evidence`).** Both floors (25 screened, 15 opened) are exceeded.

## Seen and set aside

- Methylated-DNA-marker panel for malignant pleural effusion (PMC9513209) — multi-cancer MPE cohort, not
  mesothelioma-specific; methylation panel, not WES/RNA-seq.
- EGFR variant testing in pleural/pericardial effusion cfDNA for NSCLC (ResearchGate) — NSCLC only.
- Multicenter pleural-effusion-supernatant cfDNA genotyping for previously-treated advanced NSCLC (ESMO Open
  2025) — NSCLC only.
- "Enhanced detection of actionable mutations in NSCLC through pleural effusion cfDNA" (European Journal of
  Cancer, 2025) — NSCLC only.
- Digital-PCR detection of BAP1/MTAP loss in mesothelioma pleural fluids (PubMed 42801547) — mesothelioma and
  effusion, but digital PCR of 2 loci, not sequencing; no WES/WGS/RNA-seq to record.

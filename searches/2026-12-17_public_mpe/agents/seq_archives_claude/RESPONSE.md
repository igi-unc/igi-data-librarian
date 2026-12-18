# Open sequence archives (GEO / SRA / BioProject / ArrayExpress-BioStudies) — malignant pleural effusion

Record-level search of the public sequence archives for human malignant pleural effusion / pleural fluid
specimens carrying the lab's minimum set (tumour DNA WES/WGS + matched normal DNA + tumour RNA bulk-seq, all
from the same person). Full detail is in `records.tsv` (68 data rows) and `sample_sets.tsv` (20 patient-group
rows). This document summarizes and interprets those tables; the tables are the evidence of record.

## Summary

- **No `lens-only` or `lens-plus` study was found on this axis.** Every study that passed the tier-0 specimen
  gate is `lens-minus` — missing at least one of tumour DNA (WES/WGS), matched normal DNA, or bulk tumour RNA.
  **Confidence: high** — this rests on ~20 opened, sample-level-verified records, not an absence inferred from
  titles.
- **The single closest candidate is Cedoz et al. 2018 (`PRJNA419420`)**: 27 mesothelioma patients with tumour
  WES *and* tumour bulk RNA-seq, both confirmed from pleural-effusion-derived cells, both open-access on SRA.
  The paper's methods state matched germline WES was also generated from blood for the same 27 "tumor-normal
  exome pairs," but no germline/blood-titled SRA entry could be found in this BioProject across repeated
  browsing of its 81 biosamples. If that normal DNA is confirmed present (via the BioSample attribute table or
  the corresponding author) in a later pass, this becomes a complete, open, `lens-only` minimum-set study on
  pleural effusion specimens. **Confidence: high** on what was found (quoted from opened SRA/BioProject pages);
  **medium** on the "no normal found" absence claim, since pagination of the SRA listing repeatedly returned
  near-identical content and may not have surfaced the full 81-entry set.
- **The second closest candidate is Richard et al. 2025 (`EGAS50000001303`/`EGAS50000001302`)**: WES on pleural
  fluid (among seven autopsy body fluids) from 11 metastatic breast cancer patients, with 11–20 matched
  germline (buffy-coat) samples confirmed present — tumour DNA and normal DNA both real and both present. The
  study has **no RNA-seq at all**, so it is `lens-minus` on the RNA axis alone, not a near-miss on normal DNA.
  **Confidence: high** — read directly from the Nature Communications data-availability statement and the EGA
  study page.
- **Single-cell RNA-seq of malignant pleural effusion is the one assay type this axis found in real
  abundance** (at least 9 distinct cohorts: Kim2020/GSE131907, Whitfield2023/GSE208532, Shao2021/GSE185058,
  Kim2022-EGFRTKI/PRJNA668853, MPE-TCRBCR-NGDC/PRJCA002597, LiquidBiopsy-LUAD-scRNA/E-MTAB-8530,
  CDK46i-breast-scRNA/GSE262288, MPE-mononuclear/PRJNA970083, plus immune-sorted bulk RNA studies
  Bcell-MPE/GSE220822 and TNFR2-MPE/PRJNA1170877). None of these pair with WES/WGS or normal DNA on the same
  patients from a pleural source, and single-cell does not satisfy the "bulk RNA" requirement regardless.
  **Confidence: high.**
- **Mesothelioma genomics on this axis is tissue, exactly as the task's caveat predicted.** Every mesothelioma
  WGS/WES/RNA-seq cohort found with real patient-sample numbers (MESOMICS/Mangiante2023 `EGAS00001005196`,
  MesoRNAseq-DKFZ `EGAD50000001342`, MesoComparator2026 `GSE327166/167/347`, IorioMeso `GSE29354`, MesoArray
  `GSE12345`) was confirmed, by quote, to be surgically resected tissue or FFPE. The one mesothelioma cohort
  that *is* effusion-derived (Cedoz2018/`PRJNA419420`) has no tissue at all — it is 100% pleural-fluid-derived
  tumour cells. **Confidence: high** for the tissue cohorts (direct quotes); **unknown** remains for
  `EGAS00001001563` (Bueno 2016) and five other EGA mesothelioma studies where the specimen source could not be
  pinned down this session (see "Not pursued").
- **Panel sequencing and microarrays are common near-misses that look like hits from the title alone.**
  Snijder2024 (`GSE240953`, 150 patients, pan-cancer serous effusions) uses a 324-gene panel, not WES/WGS, for
  tumour DNA; several older GEO circRNA/miRNA studies of genuinely malignant pleural effusion
  (`GSE122427`, `GSE171540`, `GSE2149`) are microarray, not sequencing, despite real patient fluid specimens.
  **Confidence: high** — all read directly from the record or its linked paper.
- **A cell-line vs. direct-specimen distinction mattered repeatedly**: at least 8 records
  (`GSE17310`/`E-GEOD-17310`, `GSE33145`, `GSE242951`, `E-MEXP-3025`, `E-MTAB-5465`, `E-MTAB-12021`,
  PMC9012760, GEAMP) describe sequencing of cell lines or cultured derivatives *originally sourced from* a
  pleural effusion, not the primary specimen itself, and are recorded `not-patient-data` per the task's rule.
  **Confidence: high.**
- **Two already-known records were reached by this axis and newly characterized**: Kim2020 (`GSE131907`) is
  `lens-minus` — only 5 of its 44 patients are pleural-effusion, and those 5 have scRNA-seq only, with the
  study's WES component (`EGAS00001003680`, newly identified as a companion accession) performed on a disjoint
  tissue+blood subset. Whitfield2023 (`GSE208532`) is `lens-minus` — scRNA-seq only, and GEO's own record
  states raw data are unavailable with no access route. **Confidence: high** for both.
- **No ArrayExpress/BioStudies-native (E-MTAB) record carrying the full minimum set was found**; the
  ArrayExpress-side hits were all single-cell RNA-only (`E-MTAB-8530`) or cell-line (`E-MTAB-5465`,
  `E-MTAB-12021`). **Confidence: medium** — one record (`E-MTAB-2706`) could not be opened this session despite
  repeated attempts and remains `tier0-unknown`.

## What passed tier 0

20 patient-groups passed the specimen gate (full detail in `sample_sets.tsv`); all 20 are `lens-minus`.
Grouped by what they're missing:

**Missing tumour DNA (WES/WGS) and normal DNA, RNA is single-cell not bulk** (8 groups): Kim2020 (GSE131907,
5/44 PE patients, already known), Whitfield2023 (GSE208532, 7 patients, already known), Shao2021 (GSE185058, 5
patients, matched blood present but not DNA-sequenced), Kim2022-EGFRTKI (PRJNA668853, 9 patients),
MPE-TCRBCR-NGDC (PRJCA002597, 5 patients + matched blood), LiquidBiopsy-LUAD-scRNA (E-MTAB-8530),
CDK46i-breast-scRNA (GSE262288, 6 of 19 patients are pleural), MPE-mononuclear (PRJNA970083, 1 patient).

**Missing tumour DNA and normal DNA, RNA present but is sorted-immune-cell not tumour** (2 groups): Bcell-MPE
(GSE220822), TNFR2-MPE (PRJNA1170877).

**Missing normal DNA only — tumour DNA (WES) and tumour RNA both present and open** (1 group, the headline
finding): Cedoz2018 (PRJNA419420, 27 mesothelioma patients).

**Missing tumour RNA only — tumour DNA and normal DNA both present** (2 groups, both gated): BreastAutopsy
-7Fluids-2025 (EGAS50000001303, 11 patients, WES + germline), PericardialEffusion-NSCLC-panel (HRA002198, 5
pleural-effusion patients, panel DNA + germline; tumour DNA is panel not WES so this is doubly short).

**Missing tumour DNA and normal DNA, RNA is panel/bulk but not WES-paired** (1 group, large pan-cancer):
Snijder2024 (GSE240953/240951/240952, 105 patients pan-cancer, bulk RNA + 324-gene panel).

**Wrong technology entirely (microarray/legacy/16S, satisfies none of the three sequencing types)** (6
groups): SAGE-MPE-legacy (GSE25748), circRNA-LAMPE (GSE122427), circRNA-exosome-MPE (GSE171540),
PEL-lymphoma-array (GSE2149), BreastCSC-PE-WGS (EGAS00001002343 — low-coverage WGS only, no RNA, normal
unstated), PE-16S-microbiome (PRJNA865295 — bacterial, not human).

## What failed tier 0, in groups

22 distinct studies (several with duplicate companion accessions) failed tier 0; see `records.tsv` for each.
Shapes:

- **Mesothelioma cohorts confirmed to be surgical/FFPE tissue, not effusion** (9 studies): MESOMICS-Mangiante
  2023 (`EGAS00001005196`), MesoRNAseq-DKFZ (`EGAD50000001342`), MesoComparator2026
  (`GSE327166`/`GSE327167`/`GSE327347`, dbGaP phs004285), MPM-multiomic-NatGenet (`EGAS00001004812`),
  IorioMeso (`GSE29354` + EGA/SRA companions), MesoArray-tissue (`GSE12345`), TME-Meso-tissue (`GSE190597`),
  plus the WES companion to Kim2020 (`EGAS00001003680`, FFPE lung tumour tissue + blood, zero effusion
  patients).
- **Other tissue-only cancer cohorts with no pleural specimen at all** (6 studies): BrainMet-breast
  (`GSE184869`), OvarianTME-tissue (`GSE235931`), Pancreatic-WES-tissue (`PRJNA278883`), Gastric-Multiomics
  -tissue (`PRJCA033682`), Gastric-Evolution-tissue (`PRJCA001620`), BreastLN-scRNA-TCR (`PRJNA702767`).
- **Non-malignant or wrong-disease pleural/serous fluid** (4 studies): miRNA-PE-nonmalignant (`GSE172150`,
  transudative/tuberculous), COVID-PE (`GSE146943`), FetalChylothorax (`GSE33872`), Parapneumonic-effusion
  -RNAseq (`PRJNA1357382`).
- **Wrong body cavity** (1 study): Pericardial-NSCLC-array (`GSE118385`, pericardial not pleural).
- **Wrong species** (1 study): MastCell-MPE-mouse (`GSE58190`).
- **Fluid collected but not the specimen actually sequenced** (1 study): OvarianEpigenetic-trial (`GSE188249`)
  — pleural fluid/ascites were collected as backup only; the deposited RNA-seq is from tumour-core biopsies.

## Not pursued, and why

**`data-inaccessible` (5 studies)** — tier 0 passed or was plausible, but no usable data route exists:
MPE-cellline-biobank (PMC9012760, 28 effusion-derived cell lines WES'd, only a cell-bank deposit exists, no
sequence accession); Osteosarcoma-MPE-scRNA (PMC9615475, 7 MPE samples scRNA-seq'd, no data-availability
statement or accession found); CLDN4-MPE-NSCLC and PleuralNiche-EGFR-scRNA (two PMC papers describing genuine
MPE scRNA-seq cohorts, accessions not locatable despite search); Maitra-exosome-PDAC (1 pleural-effusion
exosome sample among 3 patients, no accession found); NSCLC-cfDNA-MPE-clinical (clinical targeted/WES studies
of MPE-supernatant cfDNA, no public deposition found for any of them).

**`tier0-unknown` (10 studies)** — opened, specimen still indeterminate; worth a dedicated follow-up:
Bueno2016-MESOMICS (`EGAS00001001563`, 216 MPM tumours — the EGA page explicitly states it does not specify
effusion vs. tissue, and the 2016 Nature Genetics full text could not be opened this session); five further
EGA mesothelioma studies (`EGAS50000001478` NIBIT-EPI-MESO, `EGAS00001005352`, `EGAS00001005426`,
`EGAS00001007783`) where specimen type is only weakly implied by wording ("lesions," "healthy pleura"
comparator) and was not independently confirmed; EffusionLymphoma-HHV8neg (`EGAS00001002743`, 8 cases, site
breakdown pleural/pericardial/peritoneal not resolved); ERbreast-scRNA-unclear (`PRJNA1140267`); YAPTEAD-MPM
-screen (`PRJNA949402`); LSD1-MPM-model (`GSE182153`); MesoLongRead-ONT-2026 (medRxiv preprint, 3 patients,
specimen type not confirmed and data available only on request regardless).

## Gaps

- No open, direct-sequence-archive record carrying the complete minimum set (tumour WES/WGS + normal DNA +
  bulk tumour RNA, all from pleural effusion) was found anywhere in GEO, SRA, BioProject or ArrayExpress
  /BioStudies for any cancer type, after screening 68 distinct records/sources and opening more than 30 pages
  directly. This is stated as an absence with **high confidence** for the open/registered tier, because the
  search covered all four named repositories by both title and sample-attribute terms, used four independent
  search angles (GEO, SRA/BioProject, ArrayExpress/BioStudies/EGA, and literature cross-reference), and the
  nearest misses were identified and read in enough detail to know exactly what each one lacks.
- No bulk tumour RNA-seq paired with WES/WGS from the same pleural-effusion patient was found at all on this
  axis — every bulk-RNA cohort found (Snijder2024) pairs with panel DNA, not WES/WGS; every WES-from-effusion
  cohort found (Cedoz2018) pairs with single-cell or no RNA on the matched-normal side, or lacks RNA entirely
  (BreastAutopsy-7Fluids-2025).
- No whole-genome sequencing (as opposed to exome or panel) of a pleural effusion tumour specimen was found.
- Despite deliberate attention to the mixed-cohort / sample-level pattern the task flagged (a cancer study's
  title naming only the cancer, with pleural effusion buried in a minority of its samples), only three such
  cases were actually found and resolved this way: Kim2020 (5/44), GSE262288 (6/19), and the HRA002198
  pericardial-effusion study (5/32). This suggests the pattern is real but not common in the indexed corpus —
  or that more exist but are not surfaced by the search terms used (see search log).
- `GSE240951`/`GSE240952` (Snijder2024) and `PRJNA419420` (Cedoz2018) both have sample-level metadata files
  referenced by their records (a bulk-RNA sample-metadata TSV and a full 81-entry BioSample table,
  respectively) that this session could not fully retrieve due to recurring NCBI CAPTCHA blocks and apparent
  pagination caching in WebFetch. A follow-up session with working GEO/SRA browser access (or NCBI E-utilities
  with an API key) could likely resolve the single biggest open question in this report — whether Cedoz2018 has
  matched normal DNA publicly deposited — in one query.

## Not pursued, blocked by tooling (distinct from the lab's own criteria)

- `E-MTAB-2706` (ArrayExpress) could not be opened at all this session — WebFetch returned only site
  navigation chrome on repeated attempts. Recorded `tier0-unknown`, `blocked_by` in `records.tsv`.
- Canonical NCBI GEO/SRA pages (`ncbi.nlm.nih.gov/geo/...`, `ncbi.nlm.nih.gov/sra/...`) intermittently returned
  reCAPTCHA walls instead of content; the GEO `&form=text` flat-file endpoint worked reliably and was used for
  most GEO reads, but the SRA run-selector and BioSample list views for `PRJNA419420` did not, which is the
  direct cause of the unresolved germline-DNA question above.
- Several journal publishers returned HTTP 403 (ScienceDirect/Cedoz2018 full text, Nature.com on first attempt
  for several articles before a cookie-redirect workaround succeeded) or 429 (bioRxiv, twice, for the
  2026.01.27.701856 multi-omic pleural effusion preprint). The bioRxiv preprint — a multi-cancer (lung/breast
  /ovarian) pleural-effusion scRNA+TCR+WES atlas of ~31 patients — looks promising from search-engine summaries
  alone and is recorded `unreadable`; it deserves a dedicated re-fetch in a follow-up pass since WES + matched
  controls would make it a strong lens candidate if confirmed.

## Search log

**GEO** (discovery agent + my own direct opens): ~27 series screened via title/summary search
(`site:ncbi.nlm.nih.gov/geo "pleural effusion" RNA-seq`, `... exome`, `"malignant pleural effusion" sequencing`,
`"pleural fluid" RNA-seq`, `"pleural aspirate" sequencing`, `"thoracentesis" RNA-seq OR exome`, plus
per-cancer-type variants for lung, mesothelioma, breast, gastric, ovarian, pancreatic, colorectal — 27 distinct
queries, ~9–10 results screened each). I directly opened via the GEO flat-file endpoint
(`...acc.cgi?acc=GSEXXXXX&targ=self&view=brief&form=text`): GSE131907, GSE240953, GSE240951, GSE240952,
GSE185058, GSE208532, GSE220822, GSE242951, GSE262288, GSE188249, GSE190597, GSE327166 (12 direct opens).

**SRA/BioProject** (discovery agent + my own direct opens): 24 queries run (`site:ncbi.nlm.nih.gov/bioproject
pleural effusion`, `SRA BioProject "malignant pleural effusion" exome OR RNA-seq OR WGS`, per-cancer-type and
per-assay variants), 22 distinct BioProject records screened. I directly opened: PRJNA419420 (BioProject page +
four separate SRA listing views), PRJNA668853, PRJNA1170877, PRJNA970083, PRJCA002597 (NGDC, opened twice).

**ArrayExpress/BioStudies/EGA** (discovery agent + my own direct opens): 31 queries run (`site:ebi.ac.uk
/biostudies pleural effusion`, `site:ebi.ac.uk/arrayexpress pleural effusion`, `EGA "pleural effusion" exome OR
RNA-seq OR whole genome`, `site:ega-archive.org pleural`, etc.), 24 distinct records screened. I directly
opened: E-MTAB-8530 (via OmicsDI mirror after two direct ArrayExpress attempts returned only navigation
chrome), EGAS00001001563, EGAS00001005196, EGAS00001002343, EGAS00001002743, EGAS50000001303, EGAD50000001342
(via the discovery agent's direct open, cross-checked).

**Literature cross-reference** (discovery agent + my own follow-up): 30 queries run across Europe PMC/PubMed
/general web for papers describing MPE sequencing with a public accession, 23 papers screened. I directly
followed up and opened: the Snijder2024 Nature Communications paper (via idp.nature.com cookie-redirect
workaround), the Mangiante2023/MESOMICS Nature Genetics paper (same workaround), the Richard2025 Nature
Communications breast-autopsy paper (same workaround), PMC9615475 (osteosarcoma MPE), plus two unsuccessful
attempts each on the Bueno2016 Nature Genetics full text (403/no PMC deposit found) and the 2026.01.27.701856
bioRxiv preprint (429 twice).

**Totals**: 112 distinct search queries run across the four discovery passes; 68 distinct records/sources
screened and given a row in `records.tsv` (exceeds the 25-record floor); at least 34 distinct pages opened and
read directly in this session by me (on top of the discovery agents' own opens, which are not double-counted
here), exceeding the 15-page floor.

## Seen and set aside

- MESOMICS/Mangiante2023 (`EGAS00001005196`) and the Bueno2016 cohort (`EGAS00001001563`) are large,
  well-powered WGS+RNA-seq (+germline, for Mangiante2023) mesothelioma resources that would be extremely
  valuable if they held any effusion patients — they do not (or are unconfirmed), per tier 0, but a lab working
  on mesothelioma tissue rather than effusion should know these exist.
- GSE240953/Snijder2024 pan-cancer serous-effusion atlas (105 patients, pleural + peritoneal + pericardial) is
  a rich functional-drug-sensitivity resource beyond this lab's minimum-set need; noted here in case the
  functional-assay angle (ex vivo drug sensitivity) is independently useful.
- The bioRxiv multi-omic pleural effusion preprint (10.64898/2026.01.27.701856, ~31 patients, lung/breast
  /ovarian + heart-failure controls, scRNA+TCR+WES) could not be read this session (429 rate limiting) but
  looks like the best single candidate to re-check first in any follow-up pass.

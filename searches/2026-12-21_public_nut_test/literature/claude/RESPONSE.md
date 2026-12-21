# NUT carcinoma — Europe PMC / PubMed literature axis

Axis: search Europe PMC and PubMed full texts for NUT carcinoma studies that sequenced patient material,
read METHODS and DATA AVAILABILITY, resolve every accession at its repository. Work was done by four
parallel sub-agents (different query strategies: genomic-characterization studies; case reports/small
series; pan-cancer/rare-tumour programmes; reviews/registries + citation-following), with their overlapping
finds cross-checked and a dozen of the most consequential or disputed claims re-verified directly by me
afterwards (correct first authors, three GEO accessions opened directly, a paywalled German cohort's
abstract-level metadata, a blocked DDBJ page confirmed blocked from two independent angles).

## Summary

1. **High** — The single best candidate for the full minimum set (tumour WES/WGS + matched normal WGS +
   tumour RNA-seq, same patient) is **Lee et al. 2017, Ann Oncol** (EGA `EGAS00001001934` /
   `EGAD00001003117`): 2 real patients (NMC1, NMC2), short-term pleural-effusion-derived tumour cultures
   with matched peripheral blood WGS and tumour RNA-seq. Read directly from the EGA dataset page. **But it
   is controlled access** (EGA Data Access Committee, KAIST-GSMSE Data Access Agreement).
2. **High** — The only **openly downloadable** minimum-set match found is **Stirnweiss et al. 2017,
   Oncotarget**, patient **P896** (SRA/BioProject `PRJNA339503`): WES tumour + WES matched normal fibroblast
   + RNA-seq tumour, all from the same patient, no login or application. Confirmed from the BioProject page
   and SRA sample titles. Note the tumour material is a low-passage patient-derived cell line, not
   fresh/FFPE tissue — judged in-scope under this task's own allowance for patient-derived cell lines, but
   flagged for the lab to weigh.
3. **High** — No study on this axis qualifies as `lens-plus`. Nothing found carries mass spec,
   immunopeptidomics, single-cell, V(D)J or long-read data on a patient who also has the full minimum set.
4. **High** — The largest NUT carcinoma sequencing cohort found anywhere on this axis is **54 cases** in a
   Caris Life Sciences commercial-database reanalysis (Kroening et al. 2024, *JCO Precis Oncol*), but it is
   tumour-only panel+WTS (no matched normal, no WES/WGS), `lens-minus`, and `controlled` (Caris data-use
   agreement, not a standard repository).
5. **High** — The large registry/cohort papers with real per-patient sequencing counts (NUT Carcinoma
   Registry, 270 patients/116 sequenced/26 matched-germline; Tempus AI 165-patient cohort) **both** deposit
   nothing publicly — `data-inaccessible` despite substantial N, because the underlying data is held by a
   registry/commercial database with no accession.
6. **Medium** — One potentially relevant German cohort (Kloker et al. 2024, *Lung Cancer*, 35 adult
   patients, "tumor genome sequencing") could not be read past the abstract — Elsevier paywall, no PMC
   mirror — so its minimum-set status is genuinely unknown, not just unavailable.
7. **Medium** — Several small series (Liang et al. 2026, 3 patients; multiple single-case reports) report
   only bulk tumour RNA-seq with no DNA sequencing at all, some with open DDBJ accessions — but the DDBJ
   record pages themselves could not be rendered by any of the four independent agents or by me, so the
   "open" label for those rests on the paper's claim, not a directly opened repository page, per this
   task's own rule that a paper's claim must be checked against the repository.
8. **High** — NUTM1-rearranged **leukaemia** and NUTM1-rearranged **CNS embryonal tumour** recur constantly
   in every search strategy and were consistently excluded at tier 0 as different diseases.
9. **Low** — Two cases of NUTM1-rearranged **thyroid** carcinoma were found; this task's site list (thoracic,
   mediastinal, head & neck, sinonasal, salivary) does not mention thyroid, so they were tier0-failed as a
   borderline call rather than confidently included or excluded — worth a policy decision for future runs.

## What passed tier 0

| study_key | verdict | holds |
|---|---|---|
| Lee2017_AnnOncol | lens-only (NMC1/NMC2) + lens-minus (Ty-82) | 2 patients, full minimum set (WGS tumour+normal+RNA), controlled via EGA DAC; 1 cell line with tumour WGS+RNA but no normal |
| Stirnweiss2017_Oncotarget | lens-only (P896) + lens-minus (11 other lines) | 1 patient, full minimum set (WES tumour+normal+RNA), open on SRA; 11 established lines with WES+RNA but no normal |
| Liang2026_FrontOncol | lens-minus | 3 patients, tumour RNA-seq only, open DDBJ accession (record page unverifiable) |
| Kroening2024_JCOPrecisOncol_Caris | lens-minus | 54 patients, panel DNA + WTS, no normal, controlled via Caris |
| Kim2025_ClinCancerRes_Registry | data-inaccessible | 270 patients (116 sequenced, 26 matched-germline), panel-only, no deposit |
| Jensen2026_JITC_PRAME | data-inaccessible (cohort) / not-patient-data (GEO arm) | 165-patient Tempus cohort unavailable; companion GEO is cell lines + 1 PDX only |
| Liu2025_HeadNeckPathol_18cases | data-inaccessible | 18 patients, 630-gene RNA panel, no deposit |
| Yang2026_TherAdvMedOncol_25cases | data-inaccessible | 25 patients, whole-transcriptome RNA-seq, no deposit |
| Viswanathan2024_Histopathology_30cases | data-inaccessible | 30 patients, assorted DNA/RNA panels, no deposit |
| Chau2020_JNCICancerSpectr_Registry | data-inaccessible | 141 registry patients, OncoPanel in 10, no deposit |
| Legrand2025_Histopathology_cutaneous | data-inaccessible | 7 cutaneous cases, RNA panel+WTS+methylation array, no deposit |
| Xiang2026_FrontImmunol_biomarkers | data-inaccessible | 59 institutional + 229 literature cases, no deposit |
| Walton2025_JCOPO_DiagnosticDelays | data-inaccessible | registry chart review, no sequencing at all |
| Liu2020_AMECaseRep_pulmonary | data-inaccessible | 1 patient, 520-gene panel, no deposit |
| Kloker2022_FrontOncol_immunovirotherapy | data-inaccessible | 1 patient, RNA+DNA panel, no deposit |
| Kloker2024_LungCancer_GermanCohort35 | data-inaccessible | 35 patients, "tumor genome sequencing" — full text unreachable, genuinely unresolved |
| PulmonaryNMC_BMCCancer2025 | data-inaccessible | 5 patients, RNA-seq, explicit "no datasets generated" |
| SingleCellBETi_JTOClinResRep2025 | data-inaccessible | 1 patient, single-cell RNA-seq, explicitly no normal sequenced |
| SinonasalSpatial_HeadNeck2026 | data-inaccessible | 3 patients, spatial transcriptomics, access restricted |
| LateRecurrentNC_TLCR2024 | data-inaccessible | 1 patient, RNA-seq only, no accession |
| BRD3NUTM1_EBUS_cytology_2022 | data-inaccessible | 1 patient, cytology molecular test, no accession |
| FoundationMedicine_BRD4NUT_2021 | data-inaccessible | 5/31 cases are NC, DNA panel only, no accession |
| Zhang2026_Innovation_Guidelines | derived | consensus guideline, no primary data |

## What failed tier 0, in groups

| shape | count | examples |
|---|---|---|
| NUTM1-rearranged leukaemia (different disease) | 3 | Tamai2025 (ACIN1::NUTM1, infant ALL), Nishimura2026 (Blood, title-level), St Jude Cloud (ZBTB7A-NUTM1 AML) |
| NUTM1-rearranged tumour of the wrong lineage | 1 | CNS embryonal tumour with ZNF532::NUTM1 |
| Mouse/animal material | 1 (verified) + 1 (unverified) | GSE241477 genetically-engineered mouse model (opened, confirmed); GSE263558/67 (snippet only, not opened) |
| Borderline anatomical site (thyroid NUTM1-carcinoma) | 1 study, 2 cases | NSD3::NUTM1 poorly-differentiated thyroid carcinoma — flagged, not confidently excluded or included |

Established/engineered cell-line-only mechanistic studies (no new patient material in that deposit) were
tier-0-passed-for-disease but scored `not-patient-data`, not grouped here: Bragelmann2017 (EGA, kinase-screen
RNA-seq), GSE142481 (NEO2734 drug combo), GSE228533 (CUT&RUN), and the GEO arm of Jensen2026 (5 cell lines +
1 PDX).

## Not pursued, and why

**`data-inaccessible`** (tier 0 passed, nothing obtainable) — 18 studies, listed in the table above with
`data_access = unavailable`. The dominant pattern by far: a real, sometimes large, NUT carcinoma cohort was
profiled by **targeted panel or RNA-fusion panel** (not WES/WGS), and the paper's own data-availability
statement offers nothing better than "available on request" or "included in supplementary material," with
no GEO/SRA/dbGaP/EGA accession anywhere. A later search can skip re-checking any of these unless a *new*
publication from the same group states a new deposit.

**`tier0-unknown`** — 3 rows: two bundles of GEO accessions (`GSE263558;GSE263567` and
`GSE18668;GSE179693;GSE208774;GSE229558`) surfaced only via WebSearch snippets and never independently
opened — flagged exactly as such rather than guessed at. A later search should open these directly before
relying on either the "mouse model" or "cell-line-only" characterization given for them here.

**`unreadable`** — 2 rows: a paywalled Am J Surg Pathol case series (Ovid, HTTP 402, no PMC mirror) and
AACR Project GENIE via cBioPortal (JavaScript-rendered query UI, unopenable by WebFetch in two independent
attempts — even if NUTM1 cases exist there, GENIE is panel-only and releases no raw reads, so it would be
at best a `registered`/derived lead, not a primary-data source).

## Gaps

* **No organoid-sequencing study of NUT carcinoma was found.** Searched explicitly (`"NUT carcinoma" AND
  organoid`, 25 hits screened) — all hits were unrelated oncolytic-virus or head/neck pathology papers.
  Confidence medium: absence from Europe PMC full-text search, not proof of non-existence.
* **No patient-derived xenograft (PDX) sequencing study with its own patient cohort was found** — the only
  PDX material seen (Jensen2026's companion GEO arm) is 1 PDX alongside 5 cell lines, not a dedicated PDX
  cohort. Confidence medium.
* **No single study on this axis combines the minimum set with any of the "more valuable" extras** (mass
  spec/immunopeptidomics, functional immune assay, single-cell, V(D)J, long read) on the *same* patient —
  i.e. no `lens-plus` row anywhere. Confidence high, drawn directly from the studies actually opened.
* **The DDBJ repository (ddbj.nig.ac.jp) could not be verified at the record level by any of five
  independent attempts** (four sub-agents + me), both via its search UI and its direct `/resource/biosample/`
  URL — both return only a JavaScript app shell to a non-browser fetcher. Any future "open" classification of
  a DDBJ-only accession on this disease should be treated as resting on the paper's claim until someone with
  a real browser (or the DDBJ REST/getentry API) confirms the record.
* **Kloker et al. 2024's 35-patient German cohort (Lung Cancer, PMID 38301600) is a genuine unresolved
  gap**, not a dead end — "tumor genome sequencing" is mentioned but nothing about specimen type, matched
  normal, or accessions could be read past the abstract (Elsevier paywall, no PMC mirror, Europe PMC metadata
  shows `hasData:N`). Worth a follow-up with institutional journal access before this is written off.

## Search log

**Europe PMC REST API** (`https://www.ebi.ac.uk/europepmc/webservices/rest/search`), run across the four
sub-agents, each query capped at pageSize 25 unless noted:
`"NUT carcinoma" AND (exome OR "whole genome" OR "whole exome" OR transcriptome OR "RNA sequencing" OR
"RNA-seq")` (25 hits) · `"NUT midline carcinoma" AND sequencing` (25) · `"NUTM1" AND carcinoma AND (genomic
OR mutational OR "copy number")` (25) · `"BRD4-NUTM1" AND sequencing` (25) · `"NUT carcinoma" AND
"molecular characterization"` (17) · `"NUT carcinoma" AND "next-generation sequencing"` (24) ·
`"NUT carcinoma" AND "case report" AND sequencing` (22) · `"NUTM1 rearrangement" AND "case report"` (25) ·
`"NSD3-NUTM1"` (25) · `"BRD3-NUTM1"` (24) · `"NUT carcinoma" AND ("targeted panel" OR "targeted sequencing"
OR "gene panel")` (25) · `"NUT midline carcinoma" AND "whole exome"` (25) · `"NUT carcinoma" AND FISH AND
sequencing` (25) · `"NUT carcinoma" AND organoid` (25, no qualifying hit) · `"NUT midline carcinoma" AND
"drug screening"` (10) · `"rare tumor" sequencing program AND NUTM1` (24) · `"pediatric cancer genome" AND
NUTM1` (5) · `"MSK-IMPACT" AND "NUT carcinoma"` (7) · `"fusion detection" RNA sequencing AND NUTM1` (7) ·
`pan-cancer fusion AND NUTM1` (197, first page screened) · `"thoracic malignancies" AND NUTM1` (9) ·
`"Foundation Medicine" AND "NUT carcinoma"` (7) · `cbioportal AND NUTM1 carcinoma` (27) · `"NUT carcinoma
registry"` (12) · `NUTM1 AND "whole exome" AND "RNA sequencing"` (90, top hits screened) · `"NUT carcinoma"
genomic landscape review` (25+) · `"NUT midline carcinoma" registry` (25+) · `"NUT carcinoma"
"patient-derived xenograft" sequencing` (25+, no qualifying hit) · `"NUTM1" fusion partner spectrum
sequencing cohort` (9 shown) · `"NUT carcinoma" cohort AND (France OR consortium OR multicenter OR
multi-institutional)` (25) · `"BRD4-NUTM1" OR "NUT carcinoma" AND "data availability" AND (GEO OR SRA OR
dbGaP OR EGA)` (8) · `"NUTM1" rearranged sarcoma OR carcinoma whole genome sequencing cohort` (21).
Total distinct titles screened across these queries, after de-duplication: well over 100; **≥40 distinct
studies were individually assessed against tier 0/tier 1** (far above the 25 floor).

**NCBI eutils / BioProject / SRA / GEO**: `esearch`/`esummary` for Kloker (PMID 38301600) and three GEO
accessions opened directly (`GSE241477`, `GSE142481`, `GSE228533`); BioProject `PRJNA339503` and its SRA
experiment listing opened directly; BioSample pages for PER-909/PER-904N opened directly.

**EGA**: study and dataset pages for `EGAS00001001934`/`EGAD00001003117` and `EGAS00001002588` opened
directly; a blind EGA study-listing search for "NUT carcinoma" returned nothing.

**DDBJ**: `SAMD01928453` attempted via both the search UI and the direct resource URL — blocked both times
(JavaScript shell only).

**cBioPortal**: GENIE public-study and MSK-IMPACT query pages attempted twice — blocked both times
(JavaScript shell only).

**WebSearch** was used as a fallback whenever Europe PMC/PubMed access stalled or to locate a specific
accession string, and to find the AJSP cutaneous case series and the Kloker German cohort's PubMed record.

**Pages actually opened and read** (full text, repository record, or sample table — not snippets), merged
across all four sub-agents and my own follow-up, numbering well over 30 distinct URLs; a representative
list: PMC5378225, PMC5762512, PMC12373430, PMC12887479, PMC13253808, PMC11792297, PMC12572440,
PMC12414819, PMC13368637 (x2, PMC + Frontiers direct), PMC12326059, PMC12703572, PMC11246813, PMC8340305,
PMC11304145, PMID 34672128 abstract record, PMID 40990092 abstract record, PMC8102307, PMC11520346,
PMC12695031, PMC12624197, PMC7165803, PMC13731889, PMC7608724, PMC9647065, PMC12925906,
EGAS00001001934, EGAD00001003117, EGAS00001002588, PRJNA339503 (BioProject + SRA listing), GSE241477,
GSE142481, GSE228533, GSE338339 — far above the 15-page floor.

## Seen and set aside

* NUTM1-rearranged **leukaemia** (B-ALL/AML) is a recurring, well-populated literature separate from NUT
  carcinoma — out of scope throughout, not re-noted per-paper.
* `CIC::NUTM1` and other `NUTM1`-rearranged **sarcomas** — a distinct sarcoma entity, seen repeatedly, not
  pursued.
* `YAP1::NUTM1`/`WWTR1::MAML2::NUTM1` **porocarcinoma/hidradenocarcinoma** skin adnexal tumours — NUTM1
  fusion present but not NUT carcinoma proper, not pursued.
* `SOX2`/CRISPR/mouse-model mechanistic papers on BRD4-NUT chromatin biology (Alekseyenko, Durall, and
  others) — cell-line/mouse chromatin studies only, not pursued as patient-data sources.
* AACR Project GENIE / TCGA — plausibly contain NUTM1-altered cases at scale, but GENIE's query UI could
  not be opened by any tool used here (see Gaps), and GENIE is panel-only with no raw-read release in any
  case.

## One administrative note

The "Already known to this project" section of the task brief lists seven items (`PXD054498`,
`PXD027766`, `MSV000100019`, two named papers, a GEO single-cell set, and `PRJNA419420`) that are **all
about mesothelioma pleural effusions**, not NUT carcinoma. None of them surfaced on this axis and none
are referenced in the tables above — they appear to be carried over from a different test run's brief by
mistake. Flagging this in case the commissioning session wants to correct the source prompt before the
next search is launched from it.

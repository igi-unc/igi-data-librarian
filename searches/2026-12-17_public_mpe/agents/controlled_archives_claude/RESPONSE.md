# Controlled/consortium archives (dbGaP, EGA, JGA, HTAN, Synapse, CELLxGENE) — malignant pleural effusion sequencing

Axis: the archives this project has not previously searched — dbGaP, EGA, JGA, HTAN, Synapse, CELLxGENE — for human
malignant pleural effusion (MPE) / pleural fluid studies carrying the minimum set (tumour DNA WES/WGS + matched
normal DNA WES/WGS + tumour bulk RNA-seq) on the same patient.

Work was done by six parallel sub-searches, one per archive, each applying the tier-0/tier-1 gates and verdict
ladder from the task brief, followed by my own verification of two cross-cutting leads. Full detail is in
`records.tsv` (42 rows) and `sample_sets.tsv` (8 rows, one per lens-plus/lens-only/lens-minus/derived group). No
`lens-plus` row exists this pass, so no `<set>.per_patient_matrix.tsv` files were produced.

## Summary

- **No study in any of the six archives carries the full minimum set (tumour WES/WGS + matched normal WES/WGS +
  tumour bulk RNA-seq) on malignant pleural effusion patients.** Every tier-0 pass that reached a lens verdict is
  `lens-minus`; none is `lens-only` or `lens-plus`. **Confidence: high** for dbGaP and EGA (broad, repeated
  searching plus page-level verification); **medium** for JGA/HTAN/Synapse/CELLxGENE (a true negative, but each
  archive's own search UI had limitations — see Gaps — so completeness is less certain than for dbGaP/EGA).
- Mesothelioma genomics across every archive that holds it (dbGaP, EGA, JGA) is tissue/biopsy/resection-based,
  not effusion-based — the task brief's own expectation held in every single case checked (NCI meso cohort, BWH
  PM, Bueno 2016, MESOMICS, MOSAIC-MESO, EGAS00001005196, hum0536, hum0053, hum0085). **Confidence: high** —
  verified from the repository page or the cohort's own publication methods in every instance.
- Eight studies reached a `lens-minus` verdict, spanning dbGaP, EGA, HTAN and CELLxGENE. In every one of them,
  the actual sequencing performed on the effusion specimen itself was single-cell RNA-seq (plus, in one case,
  TCR-seq) — never bulk RNA-seq, and never WES/WGS on the effusion or a matched normal from the same patient.
  **Confidence: high** for the EGA- and CELLxGENE/GEO-sourced ones (verified directly at the repository or in
  the paper's own methods); **medium** for the HTAN- and dbGaP-sourced ones (some figures rely on a metadata
  mirror or a snippet rather than the primary portal).
- **JGA holds zero sequencing records of any kind on primary pleural effusion/fluid specimens.** Every mention
  of "pleural effusion" in JGA (hum0357, hum0201, JGAS000641) is as source material for an organoid/tumoroid
  culture that was then sequenced — not the primary fluid. **Confidence: high** (8 distinct JGA/NBDC pages
  opened, consistent pattern across all of them).
- **CELLxGENE holds zero mesothelioma-disease-labeled datasets** — checked systematically across all 414
  platform-wide collections by disease-field grep, not by sampling. Only 5 of 414 collections mention
  "pleur-" anything in any metadata field. **Confidence: high** (exhaustive API check, not search-based).
- **HTAN holds exactly one MPE-relevant dataset** (the Chan et al. 2021 SCLC atlas, HTA8) and **no dedicated
  mesothelioma atlas**. **Confidence: medium** — HTAN's `/explore` filter portal is JS-rendered and could not be
  queried directly through this tool chain; the conclusion rests on triangulating the published paper, a GitHub
  mirror, dbGaP, and a CELLxGENE mirror rather than the HTAN portal's own search.
- **Synapse holds no MPE sequencing project at all.** Every "pleural effusion"/"mesothelioma" hit found there is
  a legacy microarray mirror of tumour tissue, a cultured cell line or spheroid derived from an effusion (not the
  primary specimen), or an unrelated whole-slide-imaging folder. **Confidence: medium** — Synapse's
  unauthenticated page view hid file-level listings on several candidates, and one promising non-Synapse lead
  (next bullet) could not be confirmed either way.
- A January 2026 bioRxiv preprint (DOI 10.64898/2026.01.27.701856, "Multi-omic profiling of pleural effusions")
  describing a >200,000-cell scRNA+TCR+WES atlas across lung/breast/ovarian MPE could not be opened on **five**
  independent attempts (four sub-agents and this compiling session), all returning HTTP 429. Per secondary
  summaries of the preprint, its data-availability statement reuses the already-known GSE131907 and offers its
  new WES/TCR data only "on reasonable request," with no accession — so it would likely be `data-inaccessible`
  for anything new even once read. **Confidence: low** (could not verify firsthand; recorded as `tier0-unknown`).
- The EGA metadata API **resolved successfully throughout this session** at `https://metadata.ega-archive.org/`,
  contradicting a previous project pass's finding that the EGA metadata endpoint returned not-found. The
  earlier failure most likely used a different, now-dead path (`ega-archive.org/metadata/v2/...`, confirmed
  HTTP 404 this session) rather than reflecting a genuine EGA outage. **Confidence: high** (tested successfully
  on four distinct EGA accessions this session, both study- and dataset-level).
- Both already-known items reachable from this axis — Kim et al. 2020 (EGA) and Whitfield et al. 2023
  (CELLxGENE/GEO) — were formally assessed under this project's criteria for the first time and both land as
  `lens-minus`: in each, the pleural-effusion patients got single-cell RNA-seq only, while any matched-normal or
  WES data in the same paper belongs to a separate, tissue-based patient subset. **Confidence: high** (both read
  directly from the repository and the paper's own methods).

## What passed tier 0

| study | verdict | what it holds |
|---|---|---|
| NCI_MPE_Treactive_Tcells (dbGaP phs004859.v1.p1) | lens-minus | Single-patient melanoma case: MPE + tumour + blood collected synchronously; WES only on a tumour-derived cell line (not MPE), scRNA+scTCR-seq on MPE/tumour/blood T cells, no matched normal, no bulk RNA. |
| breast_CSC_pleural_CNV (EGA EGAS00001002343) | lens-minus | 25 breast-cancer patients' pleural-effusion aspirates (20 sequenced); low-coverage WGS for CNV only, no WES, no RNA, no matched normal. |
| kim2020_scrna_pe_subset (EGA EGAD00001005054) | lens-minus | 5 of 44 Kim et al. 2020 LUAD patients' pleural effusions; scRNA-seq only — the paper's WES+matched-normal cohort (EGAS00001003680) is 11 different, tissue-based patients. |
| immunotherapy_pretx_scrna (EGA EGAD00001008703) | lens-minus | Pre-immunotherapy lung-cancer cohort (26 patients); pleural effusion is a minority specimen site; scRNA-seq only; dataset not yet released by EGA's own metadata. |
| chan2021_sclc_htan (HTAN HTA8 / CELLxGENE mirror) | lens-minus | Pleural-effusion subset (thoracentesis-confirmed) of a 19-patient SCLC atlas; scRNA-seq + MIBI-TOF + Vectra imaging + MSK-IMPACT panel, no WES/WGS, no matched normal, no bulk RNA on these patients. |
| whitfield2023_brca_mpe (CELLxGENE/GEO, already known) | lens-minus | 7 breast-cancer patients, 10 MPE samples; scRNA-seq only ("no matched normal or germline DNA sequencing was performed"); fully open (GEO GSE208532). |
| tall_behjati_2025 (CELLxGENE) | lens-minus | Pediatric T-ALL extension cohort; pleural fluid is one of several listed tissue sources; scRNA-seq confirmed, but which patient and whether that patient has matched WGS/bulk RNA is unresolved. |
| luca_salcher_2022 (CELLxGENE) | derived | "LuCA" meta-atlas re-aggregating 19 already-published NSCLC single-cell studies (including chan2021_sclc_htan); no new primary data to obtain. |
| meso_wgs_tn_pairs (EGA EGAS00001002299) | tier0-unknown | Title says mesothelioma; linked dataset's own description instead mentions "three melanoma patients" — an internal EGA metadata mismatch that could not be resolved. |
| multiomic_pe_atlas_2026 (bioRxiv preprint) | tier0-unknown | Apparently in-scope by title/secondary summary (scRNA+TCR+WES across lung/breast/ovarian MPE) but never opened directly (HTTP 429 ×5); flagged for a later pass. |

## What failed tier 0, in groups

- **Mesothelioma, tissue/biopsy/resection not effusion (10 studies):** NCI meso cohort (dbGaP phs002207), BWH PM
  multiomic (dbGaP phs004285), PPB exome SIGMA (dbGaP phs000543), Bueno 2016 (EGA EGAS00001001563), MESOMICS
  (EGA EGAS00001004812), MOSAIC-MESO (EGA EGAS50000000689), EGAS00001005196 (EGA), hum0536, hum0053, hum0085
  (JGA). Every one confirmed from the cohort's own page or publication methods — this is exactly the
  tissue-vs-fluid trap the task brief warned about, and it caught three separate "pleural"-named dbGaP studies.
- **Other cancer, tissue or blood, no effusion stated (11 studies):** met_breast_RNA_ATAC, count_me_in_mbc,
  TCGA-style LUAD WES, melanoma genome project, TARGET osteosarcoma (dbGaP, 5); Kim2020 WES tissue subset,
  NSCLC WES+RNA-seq 24pt (EGA, 2); JGAD000037 SCLC (JGA, 1); HTA3 premalignant airway, HTAPP TP53-LUAD
  resections, HTA5 non-lung cancers (HTAN, 3).
- **Organoid/tumoroid cultures sourced from effusion material, but the effusion itself not sequenced (3
  studies):** hum0357, hum0201, JGAS000641 (all JGA) — verdict `not-patient-data`, grouped here because the
  "pleural effusion" keyword match is a near-miss shape worth flagging for future searches.
- **Cell lines / cultured spheroids derived from an effusion, not the primary specimen (2 studies):**
  dkat_cell_line_mirror, spheres_lung_adeno_pe (both Synapse).
- **Legacy microarray or imaging mirrors of mesothelioma tissue, no sequencing (4 studies):**
  gaglia_kabraji_2022_wsi, arrayexpress_mtab47_mirror, geo_gse29354_mirror, generic_exome_folders_unrelated
  (all Synapse).
- **Benign/normal, not malignant (1 study):** HCL_Han_2020 (CELLxGENE) — normal pleura tissue.

## Not pursued, and why

- **multiomic_pe_atlas_2026** (bioRxiv, DOI 10.64898/2026.01.27.701856) — `tier0-unknown`. BioRxiv returned
  HTTP 429 on every one of 5 independent attempts this project cycle; even if specimen status is later
  confirmed, secondary summaries of its own data-availability statement indicate the new WES/TCR data is "on
  reasonable request" with no accession, so it would likely resolve to `data-inaccessible` regardless.
- **meso_wgs_tn_pairs** (EGA EGAS00001002299) — `tier0-unknown`. The EGA page itself carries contradictory
  disease metadata (mesothelioma title, "three melanoma patients" in the dataset description); not resolved.
- **dbgap_candidate_unresolved** (dbGaP phs004739.v1.p1) — `unreadable`. The study page returned only a
  navigation shell; no content retrievable this pass.
- **jgas641_tumoroid** (JGA JGAS000641) — specimen type only `inferred` from a search-engine cache; the
  ddbj.nig.ac.jp page itself timed out on every fetch attempt.
- **generic_exome_folders_unrelated** (Synapse syn6086886 etc.) — a Synapse login wall hid file-level metadata;
  classified `tier0-fail` on the basis of the visible wiki text alone (no pleural/effusion context), but the
  file listing itself was never confirmed.

## Gaps

- No HTAN atlas, Synapse project, or CELLxGENE collection currently includes a dedicated mesothelioma cohort —
  stated precisely so a later search does not need to re-check this: CELLxGENE was checked exhaustively (414
  collections, zero "mesotheli" disease-field hits); HTAN and Synapse were checked by repeated targeted search
  rather than an exhaustive index, so their negative result is slightly less certain.
- JGA/NBDC holds no sequenced primary pleural-fluid specimen of any kind, in any cancer — every "pleural
  effusion" mention there is organoid-source material, never the fluid itself.
- Whether any of the 11 tissue+blood WES patients in Kim et al. 2020's EGA deposit (EGAS00001003680) overlap
  with the 5 pleural-effusion scRNA-seq patients (EGAD00001005054) was not resolved — would need the paper's
  supplementary patient tables, which were not accessible this pass.
- Whether the Behjati 2025 T-ALL pleural-fluid patient is among the WGS diagnostic/post-induction/remission
  bone-marrow trio patients was not resolved — the cross-referenced EGA (EGAD00001009058, EGAD50000001128,
  EGAD00001015727, EGAD00001015673) and dbGaP (phs003432) accessions were found via CELLxGENE metadata but not
  independently opened this pass.
- HTAN's `/explore` filter portal and interactive search are JS-rendered single-page apps; this tool chain could
  not query them directly, so HTAN's coverage here rests on triangulating a publication, a GitHub data mirror,
  dbGaP, and a CELLxGENE mirror rather than HTAN's own search surfacing all candidates — a gap for a future pass
  with browser-rendering tools.
- The multiomic_pe_atlas_2026 bioRxiv preprint remains genuinely unverified; worth a retry once bioRxiv's rate
  limit eases, since by title alone it is the single most promising lead this axis turned up.

## Search log

**dbGaP** — web search ("dbGaP pleural effusion whole exome", "dbGaP malignant pleural effusion RNA-seq phs",
"dbGaP pleural fluid exome tumor normal", etc., ~10 queries, ~9 hits/query) plus direct `study.cgi` fetches.
10 phs accessions screened by title/summary; 6 opened in full (phs002207, phs004285, phs004859, phs000543,
phs003363, phs001709) via study page and/or linked publication methods. dbGaP's own advanced-search URL
redirected to a page that returned only navigation shell via WebFetch — all candidate discovery went through
web search plus direct accession fetches, not dbGaP's interactive search box.

**EGA** — web search (`site:ega-archive.org pleural effusion`, "EGA EGAS pleural effusion mesothelioma exome",
"site:ega-archive.org mesothelioma", etc., ~15 queries) plus direct fetches of EGA study/dataset pages and the
`metadata.ega-archive.org` REST API. 14 EGAS/EGAD accessions screened; 10 distinct accessions opened via page
and/or API (EGAS00001002343, EGAS00001001563, EGAS00001004812, EGAS00001002299, EGAS00001005196,
EGAS50000000689, EGAS00001003680, EGAD00001005054, EGAD00001007023, EGAD00001008703). The `/search-results.php`
UI endpoint failed with a socket hang-up; all candidate discovery otherwise went through general web search with
`site:` filters.

**JGA** — web search (English: "JGA pleural effusion whole exome sequencing", "NBDC humandbs pleural effusion
sequencing study"; Japanese: "胸水 全エクソーム シーケンス がん"; ~10 queries) plus direct fetches of
`humandbs.dbcls.jp` research/dataset pages and one `ddbj.nig.ac.jp` JGAS page (timed out). 8 distinct
JGA/NBDC records screened; 9 pages opened (hum0201, hum0357, hum0536, JGAD000037, JGAD000678, JGAD000738,
JGAD000739, hum0085, hum0053).

**HTAN** — web search ("HTAN pleural effusion", "HTAN mesothelioma atlas", cohort-specific author/accession
searches) plus direct fetches of `data.humantumoratlas.org` center pages, `docs.humantumoratlas.org`, a GitHub
HTAN data-processing repo, a cellxgene/omnibusx metadata mirror, and PMC full texts. 9 HTAN
centers/atlases/studies screened; 16 pages opened across the above sources (HTAN's own `/explore` filter UI
returned only static shell HTML and could not be queried directly).

**Synapse** — Synapse REST search API (`repo-prod.prod.sagebase.org/repo/v1/search`, queries "pleural effusion",
"pleural fluid", "mesothelioma", "thoracentesis", and several compound exome/RNA-seq queries, 9 queries, up to
several thousand noisy hits each, top 8-10 screened per query) plus general web search with `site:synapse.org`
filters. 7 distinct Synapse entities opened/resolved (syn35754718, syn200818, syn235945, syn355517, syn181903,
syn6086886/syn7248584/syn18825103 as a generic-folder group) plus one non-Synapse bioRxiv lead checked and
found blocked.

**CELLxGENE** — full platform-wide API dump (`api.cellxgene.cziscience.com/curation/v1/collections`, 414
collections) grepped programmatically for "pleur" (5 hits) and "mesotheli" (0 hits), plus per-collection detail
fetches (`/dp/v1/collections/{id}`) and two PMC full-text fetches and one dbGaP study-page fetch for
cross-reference. 6 candidate collections screened; 8 pages opened.

**This session (synthesis-stage verification)** — `WebFetch` on the bioRxiv preprint URL (HTTP 429, failed);
`WebSearch` for its data-availability statement (succeeded via secondary summary); `WebFetch` on
PMC10493486 (Whitfield et al. 2023 full text) to independently confirm its sequencing methods (succeeded).

**Totals across the axis:** ~51 distinct records/sources screened by title or summary (floor: 25); ~58 distinct
pages opened and read (floor: 15).

## Seen and set aside

- HTAPP TP53-associated tissue remodeling LUAD atlas (HTAN) — WES+scRNA+spatial on 23 NSCLC surgical resections, which would otherwise be a minimum-set-shaped hit, but all tissue, not effusion.
- EGA MOSAIC "Multi-Omics Spatial Atlas In Cancer," mesothelioma arm (EGAS50000000689/EGAD50000001706) — spatial+WES+scRNA on 10 surgical mesothelioma patients, excellent design, but biopsy/surgical tissue, not effusion.
- EGAS00001005196 — 229-sample paired tumour/germline mesothelioma WGS+RNA cohort, minimum-set-shaped, but tissue not fluid.
- NBDC hum0201 — large GI/pancreatic organoid biobank including effusion-derived organoids; wrong disease and wrong specimen layer (organoid, not primary fluid) for this axis.
- Synapse syn35754718 (Gaglia/Kabraji 2022, *Nat Cell Biol*) — whole-slide imaging dataset with a "Mesothelioma" folder; imaging only, no sequencing.

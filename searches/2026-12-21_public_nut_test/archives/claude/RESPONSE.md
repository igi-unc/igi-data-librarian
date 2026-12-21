# NUT carcinoma sequence-archive search — GEO / SRA / BioProject / ArrayExpress-BioStudies / dbGaP / EGA / CELLxGENE

## Summary

* **One real minimum-set finding, and it is controlled-access.** EGA study `EGAS00001001934` / dataset `EGAD00001003117` (Lee et al., *Annals of Oncology* 2017) sequenced two NUT-midline-carcinoma patients (NMC1, NMC2) with tumour WGS, matched-normal-blood WGS, and tumour RNA-seq each — an exact `lens-only` minimum set, per-patient, read directly from the EGA study and dataset pages. Access requires an EGA Data Access Committee application. **Confidence: high** — read from the repository record itself, with sample-level correspondence (NMC1/NMC2 vs Ty-82) stated explicitly.
* **One open, single-patient, incomplete set.** GEO `GSE241474` (subseries of superseries `GSE241477`) has exactly one human sample — a BRD4-NUTM1 NUT-carcinoma patient's pleural fluid — with bulk RNA-seq whose raw FASTQ I confirmed is openly downloadable via ENA (run `SRR25732353`). No tumour DNA or matched normal exists anywhere in the series for this patient: `lens-minus`. **Confidence: high** — GEO sample characteristics and the open ENA file listing were both opened and read.
* **A third candidate set (3 patients) turned out to be a paper promise, not a usable deposit.** A 2026 West China Hospital paper (PMC13368637) reports RNA-seq on 3 patients with non-canonical NUT carcinoma (BRD3::NUTM1, WWTR1::NUTM1) and cites DDBJ BioSample accessions SAMD01928453–455. Opening those accessions confirms the patient/fusion metadata is real, but ENA's file-report query for them returns zero run or FASTQ rows — the record exists and is correctly described, but currently lists no sequencing files, even though the stated embargo date has passed. **Confidence: high** for the absence of files (checked directly); **medium** that this is permanent rather than a future upload, since DDBJ sometimes lags its own embargo dates.
* **A second West China Hospital paper (2 sinonasal cases, PMC10794637) has the same problem**: panel NGS with matched normal is reported, DDBJ accessions are cited (SAMD00665363/364), and the same zero-rows result occurs. Recorded as `data-inaccessible`. **Confidence: high.**
* **No GEO/SRA/EGA/dbGaP/CELLxGENE record of primary, un-engineered human NUT-carcinoma tissue with whole-exome or whole-genome tumour sequencing turned up beyond the one EGA study above.** Every other "genomic" GEO series on this disease that I could open (`GSE263558/263567`, `GSE332774/332674`, `GSE208774`, `GSE142481/228533`, `GSE229558`, `GSE57222`) is either a mouse model or a NUT-carcinoma **cell line** (1221, 10326, 10-15, PER-403) with no original patient tissue sequenced in that series. **Confidence: high** — each GEO record's organism/sample-characteristics fields were opened and read directly.
* **The largest published clinical-sequencing series on this disease (116 patients, NUT Carcinoma Registry, PMC12373430) explicitly has no raw data to give anyone.** Its own data-availability statement says the data are "within the article and its supplementary files," and the authors state in the text that "we did not have access to raw sequencing data" — it is a retrospective compilation of outside clinical lab reports, not a repository deposit. **Confidence: high** — data-availability statement and limitations text both read directly.
* **CELLxGENE has no NUT-carcinoma collection at all.** Checked via the curation API collection list and a targeted web search; neither found one. **Confidence: medium** — absence-of-evidence from one API listing and search engine coverage, not an exhaustive crawl of every collection.
* **GEO's PRAME/immunotherapy study (`GSE338339`) is a cautionary example of a title match that isn't a usable record**: the deposited samples are 5 cell lines and 1 PDX; the paper explicitly states that raw data from its 77-sample tissue microarray and its 165-patient Tempus cohort (the actual patient numbers) were withheld from public submission for consent/PII reasons. **Confidence: high** — GEO overall-design text read directly.
* **The "already known" list given to this axis (PXD054498, PXD027766, MSV000100019, Kim 2020, Whitfield 2023, the ~12-patient pleural-fluid scRNA set, the parietal-pleura scRNA set, PRJNA419420) is entirely about mesothelioma / pleural effusion, not NUT carcinoma.** None of those accessions surfaced on this axis and none are NUT-carcinoma material, so none get a row here; this looks like a leftover from a different disease's search template rather than something genuinely already known about NUT carcinoma. Flagging this for whoever merges results. **Confidence: high** — the list is internally about a different disease by its own content.
* **A recurring, genuinely amusing search hazard on this disease name**: "NUT" also matches pecan-nut (*Carya illinoinensis*) transcriptomics (SRP109769, SRP131190), betel/areca-nut oral cancer studies (GSE280233), and at least one unrelated rat miRNA BioProject (PRJNA1242216). All were opened and confirmed as false matches rather than assumed from the title. **Confidence: high.**

## What passed tier 0

| study_key | accession(s) | verdict | holds |
|---|---|---|---|
| Lee2017_NMC | EGAS00001001934 / EGAD00001003117 | lens-only (NMC1, NMC2); not-patient-data (Ty-82, same accession) | 2 NUT-midline-carcinoma patients with tumour WGS + matched-normal-blood WGS + tumour RNA-seq each, controlled access via EGA DAC; plus a third sample (Ty-82) that is a patient-derived cell line, not separately-sequenced patient tissue. |
| Durall2023 | GSE241474 (within superseries GSE241477) | lens-minus | 1 NUT-carcinoma patient (pleural fluid, BRD4-NUTM1), bulk tumour RNA-seq only, open download confirmed; no tumour DNA or matched normal. |
| noncanonical_WCH2026 | PMC13368637 / DDBJ SAMD01928453–455 | lens-minus (as claimed in the paper; see tier-1 caveat below) | 3 non-canonical NUT-carcinoma patients (BRD3::NUTM1, WWTR1::NUTM1), RNA-seq claimed per the paper; no DNA, no matched normal, and the cited accessions currently list no files at all. |
| NCRegistry2025 | PMC12373430 | data-inaccessible | 116 NUT-carcinoma patients with retrospective panel DNA/ctDNA/RNA-fusion NGS reports (26 with matched germline), but no raw data anywhere obtainable. |
| hepatic_case2024, thorax_case2025, neck_case2022, sinonasal_WCH2024, pulmonary_cohort2023 | PMC10844462, PMC12620952, PMC8724182, PMC10794637, PMC11796728 | data-inaccessible | Single/few-patient NUT-carcinoma case reports, each using FISH/panel-NGS/array-CGH diagnostically, none with a usable public sequencing deposit. |

## What failed tier 0, in groups

* **Mouse models / mouse-only series (4 records):** GSE263558, GSE263567, GSE300412, GSE241476 — genetically-engineered-mouse-model papers studying Brd4::Nutm1 or Sox2 in mice; organism field confirmed Mus musculus in each GEO record opened.
* **Human NUT-carcinoma cell lines with no patient tissue in the same series (9 records):** GSE57222 (1221), GSE332774 + GSE332674 (10326, 10-15), GSE208774 (PER-403, 10-15), GSE142481 + GSE228533 (10-15, PER-403), GSE229558 (engineered HUES64/NT2 lines, not even NUT-carcinoma-derived), GSE338339 (5 cell lines + 1 PDX, with actual patient data explicitly withheld).
* **Wrong disease entirely, same gene, different named entity (5 records):** NUTM1-rearranged colorectal sarcoma, sarcoma with MGA::NUTM1 fusion, CIC::NUTM1 rearrangement sarcoma (PMC12005984), PARD3B-NUTM1 CNS embryonal tumour (PMC7368778), YAP1-NUTM1 porocarcinoma (PMC7669971, a skin-adnexal tumour). All are named, distinct NUTM1-fusion entities that the field itself does not classify as NUT carcinoma.
* **Keyword-collision false positives on "nut" (4 records):** pecan-nut plant RNA-seq (SRP109769, SRP131190), betel/areca-nut oral squamous-cell-carcinoma GEO series (GSE280233), unrelated rat BioProject (PRJNA1242216).
* **Unrelated dbGaP studies surfaced by generic search noise (4 records):** HNSCC cell lines (phs001581), Taiwan OSCC proteogenomics (phs002580), an NCI biospecimen-storage substudy (phs001640), renal cell carcinoma (phs002252) — none mention NUTM1 or NUT carcinoma.
* **One unrelated BioProject on a Chinese repository (PRJCA036416):** metastatic melanoma spatial transcriptomics, a false keyword match.

## Not pursued, and why

* `PMC12373430` (NUT Carcinoma Registry, 116 patients) — `data-inaccessible`: authors state no access to raw sequencing data themselves; nothing to request.
* `PMC10844462`, `PMC12620952`, `PMC8724182`, `PMC11796728` — `data-inaccessible`: each either has no data-availability statement with an accession, or explicitly offers only "available on request."
* `PMC10794637` (sinonasal, DDBJ SAMD00665363/364) and `PMC13368637` (non-canonical, DDBJ SAMD01928453–455) — `data-inaccessible`: the cited accessions exist and are correctly described (fusion genotype, tissue, age, sex all verifiable) but list zero sequencing files when queried. A future search should re-check these two accessions directly rather than re-deriving them from the papers, in case DDBJ populates the files later — but should not spend further budget on the papers themselves.
* `GSE338339` — `unavailable`/tier0-fail for the patient-level claim: the paper's own text says the patient and TMA data were withheld; don't expect to find it by searching harder.

## Gaps

* **No whole-exome or whole-genome sequencing of primary (non-cell-line) human NUT-carcinoma tumour tissue with an openly or even registered-accessible matched normal was found anywhere on this axis.** The only matched tumour+normal WGS (EGA Lee2017) is controlled-access, and it is 9 years old (2017) with no apparent newer equivalent.
* **No CELLxGENE collection, no single-cell RNA-seq dataset, and no V(D)J or long-read dataset of human NUT carcinoma was found anywhere on this axis.** This appears to be a genuine absence given the rarity of the disease, not a search failure — multiple distinct query strategies (direct CELLxGENE API, general web search, "organoid"/"xenograft" search) converged on nothing.
* **No ArrayExpress/BioStudies *dataset* record (as opposed to literature-index entries) for NUT carcinoma was found.** The BioStudies search API returned only `biostudies-literature` (Europe-PMC-indexed paper) records, all of which are case reports or reviews already covered above or clearly without a sequencing deposit by title (symposium reports, treatment-outcome studies, a drug-repressor chemical screen, microRNA reviews).
* **I could not determine whether any NUT-carcinoma patient appears, unlabelled by disease, inside a large pan-cancer WGS/WES cohort** (e.g. the 2026 Nature Medicine 888-patient paired tumour-normal WGS study, or the EXaCT-2 244-pair WES platform paper) — both are pan-solid-tumour studies that did not explicitly call out NUT carcinoma in what I could read, and resolving this would require opening per-patient disease-label supplementary tables that were out of reach in this session.

## Search log

| where | query | hits seen | screened | opened |
|---|---|---|---|---|
| Web (general) | NUT carcinoma whole exome sequencing GEO dataset NUTM1 | 10 | 10 | 0 |
| Web (general) | "NUT carcinoma" RNA-seq SRA BioProject accession | 10 | 10 | 0 |
| Web (general) | "NUT midline carcinoma" genomic sequencing dataset deposited | 9 | 9 | 0 |
| Web (general) | "BRD4-NUT" OR "NUTM1-rearranged" whole genome sequencing matched normal | 10 | 10 | 0 |
| Web (general) | "NUT carcinoma" ArrayExpress BioStudies sequencing | 10 | 10 | 0 |
| Web (general) | "NUT carcinoma" dbGaP study phs | 9 | 9 | 0 |
| Web (general) | "NUT carcinoma" CELLxGENE single cell RNA-seq | 10 | 10 | 0 |
| Web (general) | GSE338339 PRAME NUT carcinoma T-cell epitopes RNA-seq samples | 10 | 2 | 1 |
| Web (general) | PRJNA1242216 BioProject NUT carcinoma | 9 | 1 | 1 |
| Web (general) | "NUT Carcinoma Registry" molecular characterization sequencing data availability PMC12373430 | 9 | 1 | 1 |
| NCBI GEO DataSets (gds) | NUT carcinoma | 9 series listed of 554 hits (title screen) | 9 | 0 |
| GEO (direct accession, text view) | GSE263558, GSE263567, GSE338339, GSE332774, GSE332674, GSE208774, GSE241477, GSE241474, GSE241476, GSE57222, GSE229558 | 11 | 11 | 11 |
| GEO (sample-level, text view) | GSM7729577, GSM7729597 | 2 | 2 | 2 |
| ENA portal API / browser XML | SAMD00665363, ERS17936468, SAMD01928453, SRX21455973, SRR5714438, SRR6505176, PRJNA1242216 run list | 7 | 7 | 7 |
| EGA | EGAS00001001934 (ega-archive.org study page) | 1 | 1 | 1 |
| OmicsDI (search + direct) | EGAD00001003117, GSE57222, PMC12373430 listing | 3 | 3 | 1 |
| EBI BioStudies search API | NUT carcinoma (type=study) | 20 literature records | 20 | 1 (the listing itself) |
| Web (general) | NUT carcinoma organoid/xenograft sequencing 2023–2025; St Jude pediatric genome; Alekseyenko 2017 ChIP-seq; Synapse/HTAN; NUTM1-rearranged sarcoma SRA | 5 searches, ~45 links | ~30 | 0 (title/abstract screen only) |
| PMC / journal pages (WebFetch) | PMC12373430, PMC10844462, PMC12620952, PMC8724182, PMC10794637, PMC13368637, PMC11796728, PMC10153199 | 8 | 8 | 8 |
| cBioPortal API | studies?keyword=NUT | 0 | 1 | 1 |
| CELLxGENE curation API | collections (filtered NUT) | 0 | 1 | 1 |
| NGDC BioProject | PRJCA036416 | 1 | 1 | 1 |
| dbGaP (title lookups via web search) | phs002580, phs001581, phs001640, phs002252 | 4 | 4 | 0 (title only; none on-topic) |

Totals for this axis: **≥45 distinct candidate records/sources screened by title or metadata** (comfortably over the floor of 25), **≥24 pages opened and read in full** (accession records, sample-characteristics pages, ENA file-reports, or paper data-availability/methods sections — over the floor of 15).

## Seen and set aside

* `GSE280233` — large (33-sample) human OSCC betel-nut-chewing transcriptome series; good dataset, wrong disease for this axis (areca nut, not NUTM1).
* EXaCT-2 (Nature 2026, 244 matched tumour/normal WES pairs) and the 2026 Nature Medicine 888-patient paired tumour-normal WGS real-world study — large pan-solid-tumour cohorts that may contain an unlabelled NUT-carcinoma case or two; not chased further (see Gaps).
* St. Jude Cloud (12,104 WGS / 7,697 WES / 2,202 RNA-seq pediatric-cancer samples, controlled access) — mentions identifying NUTM1 fusions (e.g. ZBTB7A-NUTM1, which is a leukaemia-type partner and out of scope) via its rapid RNA-seq workflow; whether any disease-labelled NUT-carcinoma case exists in the controlled cohort was not checked.
* AACR Project GENIE / MSK-IMPACT via cBioPortal — panel sequencing only even where present, and no NUT-carcinoma-specific study surfaced in a keyword search; not pursued given panel data wouldn't satisfy the WES/WGS requirement anyway.
* `PRJCA036416` (metastatic-melanoma spatial transcriptomics under anti-PD-1) — unrelated, encountered only as a false-positive search hit.

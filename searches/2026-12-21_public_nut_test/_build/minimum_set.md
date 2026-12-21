## What counts as the minimum set being present

Judge it **per patient**, from sample-level metadata where the repository gives it (GEO sample lists, SRA run
tables, BioSample attributes, EGA/dbGaP sample counts, supplementary sample tables). The question is whether
the *same person* has all three, not whether the study deposited all three somewhere.

* **Matched normal DNA is the type most often missing and most often assumed.** Tumour-only exome sequencing
  is common. Do not count a normal unless you saw it: a normal/blood/germline sample for that patient in the
  sample list, or a methods sentence stating matched germline sequencing. Where a study has tumour DNA and
  tumour RNA but no demonstrable normal, that is `lens-minus`, and say so plainly.
* Panel sequencing is **not** whole-exome or whole-genome: record it, but it does not satisfy tumour DNA.
  Say which it was.
* Single-cell RNA does not satisfy tumour RNA (bulk). Record it in `has_single_cell` and say so.

Where the repository gives no sample-level metadata and the per-patient overlap cannot be established, say so
in `open_questions`, mark the matrix inferred, and give the evidence you do have. An honest "claimed but not
verifiable from the record" is worth more here than a confident number.

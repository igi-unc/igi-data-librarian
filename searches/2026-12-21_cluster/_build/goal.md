## What is being looked for, and why

This group runs an antigen-prediction pipeline that needs, per patient, three sequencing types on
the same person:

* **tumour DNA** — whole-exome or whole-genome sequencing of the tumour
* **matched normal DNA** — the same of normal tissue or blood from that person
* **tumour RNA** — bulk RNA sequencing of the tumour

Those three together are the **minimum set**. A great deal of data sits on this storage with no
record of what it holds, and the question this search answers is which of it carries that set, and
which carries more.

Anything beyond the minimum set — mass spectrometry or immunopeptidomics, functional immune assays
(ELISpot, MANAFEST, tetramer, cytokine release), single-cell gene expression, V(D)J or TCR
sequencing, long-read sequencing — makes a folder **more** valuable and is recorded in its own
column. **None of it is required.**

## Tier 0: the specimen gate. Apply it before anything else.

**A study is in scope only if the sequenced specimen is a malignant pleural effusion or pleural fluid.**

* **In scope:** pleural effusion, pleural fluid, thoracentesis or pleural drainage specimens, cells or cell
  pellets isolated from pleural fluid, from any cancer. Metastatic carcinoma effusions (lung, breast, ovarian,
  gastric, pancreatic, colorectal and others) and **malignant pleural mesothelioma sampled as effusion or
  pleural fluid** both count.
* **Out of scope:** pleural or pleural-based **tissue** — biopsy, resection, decortication, pleurectomy,
  autopsy tissue, tumour blocks — even for mesothelioma, and even when the paper is about pleural disease.
  Also out: lung tissue, primary tumour tissue at any other site, ascites, pericardial effusion,
  bronchoalveolar lavage, sputum, blood alone, cell lines derived from effusions where no patient effusion was
  itself sequenced, benign or non-malignant effusions, and animal material.

**How tier 0 is decided.** From the repository record's sample attributes or characteristics table, from a
sample metadata or supplementary table, or from the paper's own methods section describing where the specimens
came from. **Never from the study title, never from the disease name, never from a search-result snippet, and
never from your own expectation of how that disease is usually sampled.** Quote the sentence or field value you
read, and give the URL you read it on.

**Mesothelioma needs particular care**: most mesothelioma genomics is pleural tissue, not effusion, so the
default expectation for a mesothelioma study is that it fails tier 0. Establish the specimen explicitly rather
than assuming either way.

**Mixed cohorts.** Where a study sequenced effusion specimens alongside tissue specimens, it passes tier 0 for
the effusion patients only. Count, describe and matrix **only those patients**, and say in the reason how many
of the study's patients were excluded as tissue.

**A study that fails tier 0 gets one row and no further work.** Record it as `tier0-fail` with the sentence
that failed it, and stop. Do not read its full text, do not check its access, do not look up its sample
counts. The point of this gate is that no further reading is spent on the wrong disease or the wrong specimen.

Where you opened the record and the paper and still **cannot tell** what the specimen was, record
`tier0-unknown` with what you checked. That is not pursued in this pass, but it is recorded so that a later
search can go after those few deliberately rather than rediscovering them.

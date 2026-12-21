## What counts as the minimum set being present

Judge it **per patient**, from the manifest where one exists, and confirm it against the filesystem.

* **Disk wins.** Where a manifest names a library and no file for it can be found, the type does
  **not** count. Record the disagreement and let the verdict follow what is on disk.
* **Matched normal DNA is the type most often missing and most often assumed.** Tumour-only
  sequencing is common. Do not count a normal unless you saw it: a `nd`-prefixed run in the
  manifest, or files you located.
* Panel sequencing is **not** whole-exome or whole-genome. Record it; it does not satisfy tumour DNA.
* Single-cell RNA does not satisfy tumour RNA (bulk). Record it separately and say so.

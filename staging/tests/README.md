# staging/tests/ — the download test suite

```
python3 staging/tests/run_download_tests.py            # every fixture
python3 staging/tests/run_download_tests.py --offline  # only what needs no network
python3 staging/tests/run_download_tests.py --only ena_single_tiny
```

One small, real, public unit of data from each source a dataset might reasonably come from. **The
studies are irrelevant**: fixtures are chosen for being small, public and stable, so the suite
proves the machinery rather than the biology and can be run often.

## What it proves

* every source answers `resolve`, `fetch` and `capabilities` in the same shape
* checksums are reported honestly — `computed-only` where a source publishes none, which is correct
  and must never appear as `matched`
* layout comes from reading the files, not from believing the record
* a declared-but-unimplemented source says so **by name**, and neither crashes nor silently skips
* the working data is deleted afterwards, every time

## The fixtures

| key | source | why it is here |
|---|---|---|
| `ena_single_tiny` | ena | 18 KB, 283 reads. The fast end-to-end case. |
| `ena_multifile_454` | ena | Three FASTQ for one run on LS454. Multi-file handling and the non-Illumina advisory, which no Illumina fixture reaches. Reads measured at 28–750 bp. |
| `sra_aws_tiny` | sra_aws | The same run through the mirror: `.sra`, no published checksum, conversion-required rather than a guess at the reads. |
| `sra_aws_midsize` | sra_aws | 76 MB: enough to measure throughput honestly, small enough to stay a test. |
| `ega_controlled` | ega | A real controlled EGA dataset. |
| `dbgap_controlled` | dbgap | A real dbGaP study. |
| `geo_series` | geo | A real GEO series — reads are not deposited there, so it must be refused by name. |
| `pride_massspec` | pride | A real PRIDE deposit of pleural-effusion mass spectrometry: the highest-value data type, and no implemented source. |

## Transport problems are not failures

A `transport` result means the host did not cooperate; a `FAIL` means the code gave a wrong answer.
They are counted separately and the suite exits non-zero only on `FAIL`. Reading an unreachable host
as a verdict about the data is a mistake this project has made before — a 404 on one route and a 405
on another were both once taken as proof that a service was unusable, and neither was.

## What it measured, 2026-12-18

Both sources, same tiny run, plus a mid-size object:

| fixture | bytes | throughput |
|---|---|---|
| `ena_multifile_454` | 106 MB | 1.15 MB/s |
| `sra_aws_midsize` | 76 MB | 26.9 MB/s |

Consistent with the standalone measurement that set the registry's preference order, from a
different host on a different day — which is the point of having the suite report it.

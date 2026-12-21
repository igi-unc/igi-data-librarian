#!/usr/bin/env Rscript
# Build the small tables the public MPE search report renders, from the search's merged output.
#
#   Rscript prepare_report_data.R [--search_dir DIR] [--out_dir DIR]
#
# Reads records.tsv, sample_sets.tsv and the per-patient matrix written by the search, and writes one
# TSV per element of the report. Kept separate from the .qmd so the numbers can be checked without
# rendering, and so the report draws only what is here.
#
# COUNTING RULES. The report counts STUDIES, never observations. records.tsv holds one row per
# record screened, so a study two agents reached independently appears more than once, and a study
# split across repositories appears once per accession. Both are collapsed here:
#
#   * A study is a distinct accession where the record carries one, and a distinct study_key where
#     it does not. The resulting count tracks the search's distinct-accession count closely.
#   * Where observations of one study disagree, the study takes its BEST label by the order below.
#     Disagreements are few and are listed in the search's disagreements.tsv; the one that mattered
#     was checked by hand against the source and the better label was the correct one.
#   * Patients and samples are counted only for lens-plus and lens-only studies. For everything else
#     they are NA, never 0: nobody counted them, because a study that cannot be used does not need
#     a patient count.

# Labels, their order and the verdict mapping: defined once, in reports/labels.R.
local({
  here0 <- tryCatch(dirname(normalizePath(sub("^--file=", "",
            grep("^--file=", commandArgs(FALSE), value = TRUE)[1]))), error = function(e) ".")
  source(file.path(here0, "..", "labels.R"))
}, envir = globalenv())

suppressPackageStartupMessages({ library(data.table) })

args <- commandArgs(trailingOnly = TRUE)
arg <- function(flag, default) { i <- match(flag, args); if (is.na(i)) default else args[i + 1L] }
here <- tryCatch(dirname(normalizePath(sub("^--file=", "",
         grep("^--file=", commandArgs(FALSE), value = TRUE)[1]))), error = function(e) ".")
if (is.na(here) || !nzchar(here)) here <- "."
search_dir <- arg("--search_dir", file.path(here, "..", "..", "searches", "2026-12-17_public_mpe"))
out_dir    <- arg("--out_dir", file.path(here, "data"))
dir.create(out_dir, showWarnings = FALSE, recursive = TRUE)

# Clear the output folder's tables first. Without this, a table this script no longer writes stays
# behind and gets committed and rendered as though it were current; four such files survived a
# rewrite of this script before the check was added.
stale <- list.files(out_dir, pattern = "\\.tsv$", full.names = TRUE)
if (length(stale)) invisible(file.remove(stale))

rd <- function(p) {
  d <- fread(p, sep = "\t", quote = "", na.strings = c("", "NA"), colClasses = "character")
  for (j in names(d)) set(d, j = j, value = trimws(gsub('"+', "", d[[j]])))
  d
}
recs <- rd(file.path(search_dir, "records.tsv"))
sets <- rd(file.path(search_dir, "sample_sets.tsv"))
wr <- function(d, f) fwrite(d, file.path(out_dir, f), sep = "\t")

# ---- study identity -------------------------------------------------------------------------
# Resolved once at merge by search/bin/resolve_identity.py and carried in `_study_id`, so this
# report, the approval sheet and any other consumer group studies the same way. It used to be
# computed here and nowhere else, which meant the approval sheet grouped by study_key instead and
# drafted one study as two rows whenever two agents named it differently.
recs[, label := LABEL_OF[verdict]]
stopifnot(!any(is.na(recs$label)))   # a verdict with no label is a schema change, not a data error

# The bare accession is used for reporting whichever branch runs, so compute it unconditionally.
recs[, acc_key := fifelse(
  !accession %in% c("none", "NA") & !grepl("^NA |no accession", accession),
  sub(" *\\(.*$", "", accession), NA_character_)]

if ("_study_id" %in% names(recs)) {
  recs[, study := `_study_id`]
} else {
  # Fallback for a search merged before identity was resolved at merge: same rule, computed here.
  message("note: no _study_id column; resolving identity in the report. Re-run merge.sh to fix.")
  recs[, row_id := .I]
  parent <- seq_len(nrow(recs))
  findp <- function(i) { while (parent[i] != i) { parent[i] <<- parent[parent[i]]; i <- parent[i] }; i }
  unite <- function(a, b) { ra <- findp(a); rb <- findp(b); if (ra != rb) parent[ra] <<- rb }
  link_within <- function(idx) if (length(idx) > 1L) for (k in 2:length(idx)) unite(idx[1], idx[k])
  invisible(recs[!is.na(acc_key), link_within(row_id), by = acc_key])
  invisible(recs[!is.na(study_key) & study_key != "NA", link_within(row_id), by = .(`_source`, study_key)])
  recs[, study := as.character(vapply(row_id, findp, integer(1)))]
}

recs[, label_rank := match(label, LABELS)]
studies <- recs[order(label_rank), .(
  label        = label[1],
  label_rank   = label_rank[1],
  study_key    = study_key[1],
  accessions   = paste(unique(na.omit(acc_key)), collapse = ";"),
  observations = .N,
  seen_by      = uniqueN(`_source`)
), by = study]

# ---- headline: studies per label, with patients and samples where they matter --------------------
# Patients and samples are counted only for lens-plus and lens-only. For every other label they are
# NA, never 0: nobody counted them, because a study that cannot be used needs no patient count.
#
# Where a lens-plus set has a computed per-patient matrix, the matrix decides its patient count, not
# the set's stated figure. That is deliberate and removes a correction that would otherwise be made
# by hand every time: in this search the stated figure was 18 and the matrix gives 30 patients, 24 of
# them carrying the full minimum set.
sets[, label := LABEL_OF[verdict]]
int_or_na <- function(x) suppressWarnings(as.integer(trimws(x)))

# A computed matrix beside the search's tables outranks the set's own stated figure, whatever the
# per_patient_matrix column says. In this search the agent wrote "inferred: not resolvable from
# public metadata" there and a matrix was computed afterwards by hand; looking the file up by set
# name and by accession means that correction lands automatically next time instead of being
# re-argued. Convention: <set or accession>.per_patient_matrix.tsv beside the merged tables.
matrix_file <- function(stated, set_name, accessions) {
  cands <- character(0)
  if (!is.na(stated) && nzchar(stated) && !grepl("^inferred", stated)) cands <- c(cands, stated)
  stems <- c(set_name, trimws(strsplit(fifelse(is.na(accessions), "", accessions), ";")[[1]]))
  stems <- stems[nzchar(stems)]
  cands <- c(cands, paste0(sub(" *\\(.*$", "", stems), ".per_patient_matrix.tsv"))
  for (f in file.path(search_dir, cands)) if (file.exists(f)) return(rd(f))
  NULL
}
sets[, `:=`(n_patients = int_or_na(patients), n_full = NA_integer_, n_samples = int_or_na(samples))]
for (i in which(sets$label %in% COUNTED_LABELS)) {
  m <- matrix_file(sets$per_patient_matrix[i], sets$set[i], sets$source_accessions[i])
  if (!is.null(m) && "minimum_set" %in% names(m)) {
    set(sets, i, "n_patients", nrow(m))
    set(sets, i, "n_full", sum(m$minimum_set == "yes"))
  }
}

detail <- sets[label %in% COUNTED_LABELS, .(
  patients = sum(n_patients, na.rm = TRUE),
  full     = sum(fifelse(is.na(n_full), n_patients, n_full), na.rm = TRUE),
  samples  = if (all(is.na(n_samples))) NA_integer_ else sum(n_samples, na.rm = TRUE)
), by = label]

headline <- studies[, .(studies = .N), by = label]
headline <- merge(data.table(label = LABELS), headline, by = "label", all.x = TRUE)
headline[is.na(studies), studies := 0L]           # a label with no studies is a finding, not a gap
headline <- merge(headline, detail, by = "label", all.x = TRUE)
headline[, label := factor(label, levels = LABELS)]
setorder(headline, label)
wr(headline[, .(label, studies, patients, full, samples)], "headline.tsv")

# ---- coverage by axis: the question "was this pass thorough?" ------------------------------------
by_axis <- recs[, .(
  records = .N,
  studies = uniqueN(study),
  usable  = uniqueN(study[label %in% c(COUNTED_LABELS, "lens-minus")]),
  gated_out = uniqueN(study[label == "cancer unknown or not MPE"])
), by = .(axis = `_source`)]
by_axis[, cli := ifelse(grepl("codex$", axis), "codex", "claude")]
by_axis[, topic := sub("/.*$", "", axis)]
wr(by_axis[order(-records)], "by_axis.tsv")

# ---- the overlap between the two CLIs on the one shared axis -------------------------------------
pa <- unique(recs[`_source` == "seq_archives/claude", study])
pb <- unique(recs[`_source` == "seq_archives/codex",  study])
wr(data.table(cli = c("claude only", "both", "codex only"),
              studies = c(length(setdiff(pa, pb)), length(intersect(pa, pb)), length(setdiff(pb, pa)))),
   "cli_overlap.tsv")

# ---- the one candidate, and its per-patient matrix ------------------------------------------------
cand <- sets[verdict == "lens-plus"]
wr(cand, "candidate.tsv")

mfile <- list.files(search_dir, pattern = "per_patient_matrix\\.tsv$", full.names = TRUE)
if (length(mfile) == 1L) {
  m <- rd(mfile[1])
  wr(m, "candidate_matrix.tsv")
  combo <- m[, .(patients = .N), by = .(tumour_DNA_WXS, normal_DNA_WXS, tumour_RNA, minimum_set)]
  wr(combo[order(-patients)], "candidate_combos.tsv")
} else {
  message("note: expected exactly one per-patient matrix, found ", length(mfile))
}

# ---- numbers the README quotes, so prose and tables cannot drift apart ----------------------------
wr(data.table(
  measure = c("records screened", "studies assessed", "distinct accessions",
              "studies seen by more than one agent", "agents"),
  value = c(nrow(recs), nrow(studies),
            uniqueN(recs$acc_key[!is.na(recs$acc_key)]),
            studies[seen_by > 1, .N], uniqueN(recs$`_source`))
), "counts.tsv")

cat(sprintf("wrote %d tables to %s\n", length(list.files(out_dir, pattern = "\\.tsv$")), out_dir))
cat(sprintf("records %d -> studies %d | lens-plus %d | lens-only %d\n",
            nrow(recs), nrow(studies),
            studies[label == "lens-plus", .N], studies[label == "lens-only", .N]))
print(headline[, .(label, studies, patients, samples)])

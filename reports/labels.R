# The report labels: one definition, used by every report and by the code that prepares its tables.
#
# A search records fine-grained VERDICTS (search/schema/verdicts.md). A report shows a smaller set of
# LABELS, because a reader deciding what to pursue does not need the difference between "the data was
# withdrawn" and "it was never deposited" - both mean nothing to stage. This file is the only place
# that mapping lives, so a table, a figure and a legend cannot disagree about it.
#
# LABELS is also the display ORDER, everywhere: table rows, bar order, legend keys. Never re-sort a
# report by count; the order is the scale, and a reader who learns it once should not have to relearn
# it per figure.

LABELS <- c("lens-plus", "lens-only", "lens-minus", "not usable", "cancer unknown or not MPE")

# Every verdict in the schema maps to exactly one label. Adding a verdict to the schema without
# adding it here is caught at run time by the stopifnot in prepare_report_data.R.
LABEL_OF <- c(
  "lens-plus"         = "lens-plus",
  "lens-only"         = "lens-only",
  "lens-minus"        = "lens-minus",
  "derived"           = "not usable",
  "data-inaccessible" = "not usable",
  "not-patient-data"  = "not usable",
  "duplicate"         = "not usable",
  "unreadable"        = "not usable",
  "tier0-unknown"     = "cancer unknown or not MPE",
  "tier0-fail"        = "cancer unknown or not MPE"
)

# Labels for which patient and sample counts are gathered. For every other label the counts are
# blank in a report, never zero: nobody counted them.
COUNTED_LABELS <- c("lens-plus", "lens-only")

stopifnot(all(LABEL_OF %in% LABELS), all(COUNTED_LABELS %in% LABELS))

# Colours for the search reports (figures skill FIG-P05: a project's own palette, built on the
# generic ones, kept with the project rather than in the shared folder).
#
# Verdicts are an ordinal scale of completeness with two off-scale categories, so they take
# categorical hues from Okabe-Ito (FIG-C01) rather than a sequential ramp: `derived` and `other`
# are not "less complete than lens-minus", they are outside the scale.
#
# Colour-blind safety checked in R before first use (FIG-C11), with colorspace::deutan/protan/tritan
# and farver CIEDE2000 distances. Closest pairs, worst case over normal, deutan, protan and tritan
# vision:
#
#     lens-minus vs derived    11.1  (tritan)
#     lens-plus  vs lens-only  12.1  (tritan)
#     lens-only  vs derived    12.3  (protan)
#     lens-plus  vs lens-minus 17.9  (protan)
#
# The pair that matters most - lens-plus against lens-minus - is the best separated of the four.
#
# An earlier palette carried over from the cluster report (#1b7a46, #2f6b9a, #c0753f, #8c7fb3,
# #9c9792) was NOT reused: under protanopia its lens-plus and lens-minus fell to a distance of 7.2,
# and under tritanopia lens-plus and lens-only fell to 7.4. The two categories a reader most needs to
# tell apart were the two that collapsed. Checked and rejected 2026-12-18.

# Keyed on the report labels, defined once in labels.R along with their order and the verdicts that
# collapse onto them. SOURCE labels.R FIRST; the check below fails loudly if the two drift apart or
# if it was not sourced.
stopifnot(exists("LABELS"))

verdict_colors <- c(
  "lens-plus"                 = "#009E73",  # Okabe-Ito bluish green
  "lens-only"                 = "#0072B2",  # Okabe-Ito blue
  "lens-minus"                = "#E69F00",  # Okabe-Ito orange
  "not usable"                = "#CC79A7",  # Okabe-Ito reddish purple
  "cancer unknown or not MPE" = "#C9C9C9"   # neutral: the subject gate ended the assessment
)

# Order used on every axis and in every legend (FIG-L13: legend order follows plotted order).
verdict_levels <- LABELS
stopifnot(setequal(names(verdict_colors), LABELS))
verdict_colors <- verdict_colors[LABELS]

# Tier 1 access bands: an ordinal scale of how reachable the data is, so one hue with monotone
# lightness (FIG-C05), and a neutral grey for "tier 0 ended the row before access was checked".
access_colors <- c(
  "open"        = "#08519C",
  "registered"  = "#3182BD",
  "controlled"  = "#9ECAE1",
  "unavailable" = "#DEEBF7",
  "not-checked" = "#C9C9C9"
)
access_levels <- names(access_colors)

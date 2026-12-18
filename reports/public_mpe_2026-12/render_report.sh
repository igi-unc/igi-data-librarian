#!/usr/bin/env bash
# Build the public MPE search report as a PDF, start to finish, in one command.
#
#   bash reports/public_mpe_2026-12/render_report.sh [<image .img or .sif>]
#
# Prepares the report's tables from the search's merged output, then renders the Quarto document to
# PDF through Typst. Everything runs inside one container image holding R, Quarto, Typst and the
# plotting packages; nothing is loaded or exported by hand, and the report is never edited directly.
#
# The image and the shared plotting folder are machine-specific, so they come from search/config.sh
# (REPORT_IMAGE, PLOT_STYLE_DIR) or from the first argument. Without a style folder the report falls
# back to a documented plain theme, so it still renders.
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
cfg="$repo/search/config.sh"
# shellcheck disable=SC1090
[ -f "$cfg" ] && . "$cfg"

img=${1:-${REPORT_IMAGE:-}}
[ -n "$img" ] || { echo "No image: pass one, or set REPORT_IMAGE in $cfg" >&2; exit 2; }
[ -f "$img" ] || { echo "no such image: $img" >&2; exit 2; }
style_dir=${PLOT_STYLE_DIR:-}

# Bind only what the build reads: the repository itself, plus the style folder if it sits outside.
binds="$repo"
if [ -n "$style_dir" ] && [ -d "$style_dir" ]; then
  case "$(realpath "$style_dir")" in "$repo"/*) ;; *) binds="$binds,$(realpath "$style_dir")" ;; esac
fi

# apptainer-run AR-E02: keep the host's R library out; AR-E03: --pid so a cancelled run leaves nothing.
run() {
  apptainer exec --cleanenv --no-home --pid \
    --env R_LIBS_USER=/nonexistent,LANG=C.UTF-8,LC_ALL=C.UTF-8,HOME="$here",\
XDG_CACHE_HOME="$here/.cache",XDG_DATA_HOME="$here/.cache/share",IGI_PLOT_STYLE_DIR="$style_dir" \
    -B "$binds" --pwd "$here" "$img" bash -c "$1"
}

echo "== tables"
run 'Rscript prepare_report_data.R'

echo "== report"
# Quarto needs the QUARTO_* paths conda's activation scripts set; the fallback covers an image whose
# Dockerfile layer does not set them.
run '[ -n "${QUARTO_DENO:-}" ] || for f in /opt/conda/etc/conda/activate.d/{deno,deno_dom,quarto}.sh; do [ -f "$f" ] && . "$f"; done
     quarto render igi_public_mpe_report.qmd --to typst'

pdf="$here/igi_public_mpe_report.pdf"
[ -s "$pdf" ] || { echo "no PDF written" >&2; exit 1; }
echo
echo "wrote $pdf ($(du -h "$pdf" | cut -f1))"

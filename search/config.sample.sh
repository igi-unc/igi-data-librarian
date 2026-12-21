# Site configuration for search/bin/launch.sh. Copy to config.sh and fill in; config.sh is not
# tracked, because its values are paths on one particular machine.
#
#   cp search/config.sample.sh search/config.sh && ${EDITOR:-vi} search/config.sh
#
# Nothing here is a secret. The agent CLIs use their stored subscription logins, bound into the
# container by the launcher; no API key is passed and none belongs in this file.

# Host-side launcher that applies the container's confining flags. Reference implementation:
# agentic_downstream/agentic_run.sh in https://github.com/pirl-unc/singlecell_images
AGENTIC_LAUNCHER=/path/to/agentic_downstream/agentic_run.sh

# Container image holding the agent CLIs.
AGENTIC_IMAGE=/path/to/agentic-downstream-0.0.4.img

# Scheduler settings for one agent job.
SLURM_PARTITION=yourpartition
SLURM_CPUS=2
SLURM_MEM=4g
SLURM_TIME=4:00:00

# Model for claude agents. A source-gathering agent is run on Sonnet deliberately: it follows the
# prompt's minimums, opens sources and records what it read, and its claims are re-checked before
# use, so a stronger model buys little. Codex takes no value here and runs its own model.
CLAUDE_AGENT_MODEL=sonnet

# Optional. A file listing what the commissioning group already holds, injected into each prompt by
# gen_prompts.sh so agents do not spend budget rediscovering it. Format: one entry per line, free
# text, blank lines and # comments ignored. Keep it OUT of this repository when its contents would
# reveal private holdings: name a path outside the working tree.
KNOWN_HOLDINGS_FILE=

# Report rendering (reports/*/render_report.sh). The image needs R, Quarto, Typst and the plotting
# packages; the style folder holds the standard ggplot2 theme and palettes, and may be left empty,
# in which case the report falls back to a plain theme.
REPORT_IMAGE=/path/to/pirlyplots-uwot-stats-0.1.0.img
PLOT_STYLE_DIR=

# --- staging / downloads (staging/) ------------------------------------------------------------
# Where a probe or fetch writes data while it works. Data is deleted when the probe finishes, but
# while it exists it may be controlled-access material, so the RECOMMENDED setting is a path
# OUTSIDE this repository: a public repository is the wrong place for it even for a few minutes.
# Left empty, the default is a sibling of the repository: ../tmp_<search_key>
STAGING_TMP_ROOT=

# A local checkout of the analysis workflow, read by staging/capabilities/refresh.py to re-derive
# what the pipeline can actually handle. Not required to run a probe; required to refresh the
# capability matrix. Nothing is written to it.
WORKFLOW_CHECKOUT=

# The service's SQLite store (staging/store.py). It records destinations, which are filesystem
# paths, so it must live OUTSIDE this public repository. Default: a sibling of the checkout.
STORE_PATH=

# Folder holding each search's roots file (the starting points a search partitions among its
# agents). These are real filesystem paths, so they live OUTSIDE this public repository; a search
# names its file by a logical name in <search>/_build/roots.pointer, resolved as
# $SEARCH_ROOTS_DIR/<name>.tsv. Columns: topic, root, entry, note.
SEARCH_ROOTS_DIR=

# Extra terms for the pre-commit scan (search/bin/scan_staged.py): a lab name, a storage mount, a
# username, an identifier convention. One per line, or /a regex/. Kept OUTSIDE this repository
# because a scanner that listed the terms it protects would publish them.
SCAN_DENYLIST=

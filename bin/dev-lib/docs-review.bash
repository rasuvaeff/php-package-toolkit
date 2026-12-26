# docs-review.bash — semantic README.md ↔ README.ru.md drift review.
# Sourced by bin/dev; expects common.bash, POSARGS.
#
# Structural sync (heading levels, fences, URLs — the kind a translation must
# keep equal) is already enforced by package-audit's readme_sync_check. This
# command covers the second kind: a paragraph that translated an older version
# of the text, a section that lost an argument, examples that grew on the EN
# side. For every package with a README pair it pairs sections by position,
# flags signature gaps (words, fences, links), and renders the flagged pairs
# with the FULL text of both sides under a short instruction — a self-contained
# prompt for an LLM review (an agent session, or a human reading it).
#
# Output: one combined report on stdout. A package whose structural check
# fails is reported with a pointer to readme_sync_check instead of a section
# pairing — fix the structure first. Exit code is always 0: this is a review
# document, not a gate.

cmd_docs_review() {
  local -a pkgs
  mapfile -t pkgs < <(dev_expand_selector "${POSARGS[0]:-}")

  local have_pair=0 pkg
  for pkg in "${pkgs[@]}"; do
    [ -f "$WORKSPACE_ROOT/$pkg/README.md" ] && [ -f "$WORKSPACE_ROOT/$pkg/README.ru.md" ] && have_pair=1
  done

  if [ "$have_pair" -eq 0 ]; then
    dev_log "no package in the selector carries a README.md + README.ru.md pair"
    return 0
  fi

  local sep=""
  for pkg in "${pkgs[@]}"; do
    [ -f "$WORKSPACE_ROOT/$pkg/README.md" ] || continue
    [ -f "$WORKSPACE_ROOT/$pkg/README.ru.md" ] || continue

    printf '%s' "$sep"
    python3 "$DEV_BIN_DIR/docs_review.py" "$WORKSPACE_ROOT/$pkg"
    sep=$'\n\n'
  done
}

# Flattener to-do list

## Figure data extraction

- [ ] Recover numerical data from scientific plots. Start with line and scatter plots, including linear and logarithmic axes.
- [ ] Preserve the original crop and link each extracted series to its source. Flag uncertain readings for review.
- [ ] Test on synthetic plots with known coordinates before evaluating published figures.

## Equation parsing

- [ ] Improve PDF-to-LaTeX parsing so radicals end in the right place, subscripts and superscripts attach to the right symbols, and similar Greek and Latin letters stay distinct.
- [ ] Add regression tests for these errors using synthetic equations. Check equation numbering separately from the math.
- [ ] Test the verifier on unseen papers. Review the source crops before viewing predictions, then count missed errors and false alarms across both flagged and unflagged equations.
- [ ] Show verification flags in the full-paper reader alongside the original crop and raw transcription. Keep corrections separate until reviewed.

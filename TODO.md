# Flattener to-do list

## Equation parsing

- [ ] Improve PDF-to-LaTeX parsing so radicals end in the right place, subscripts and superscripts attach to the right symbols, and similar Greek and Latin letters stay distinct.
- [ ] Add regression tests for these errors using synthetic equations. Check equation numbering separately from the math.
- [ ] Test the verifier on unseen papers. Review the source crops before viewing predictions, then count missed errors and false alarms across both flagged and unflagged equations.
- [ ] Show verification flags in the full-paper reader alongside the original crop and raw transcription. Keep corrections separate until reviewed.

### Pilot results

The [local verification pilot](results/verify/index.html) flagged 10 of 65 equation regions. Visual review found 8 transcription errors and 2 false alarms among the flags, with no observed misses. The verifier was tuned on these same regions, so its performance on new papers remains open.

# F018: Interferon score by condition

## Scientific question

Is the interferon-response score higher in Drydux than RT_unexpanded after depth matching?

## Sources

- `A017` depth-matched T-cell artifact

## Population

T cells from Drydux and RT_unexpanded.

## Figure-local operations

- Filter to the two displayed experimental arms.
- No additional normalization.
- Density curves are descriptive views of the stored score.

## Input characterization

See `characterization/group_counts.tsv`.

## Reproduction

```bash
Rscript ../../scripts/19_interferon_figure.R
```

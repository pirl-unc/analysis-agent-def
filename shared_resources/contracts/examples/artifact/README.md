# A017: T-cell depth-matched expression

## Purpose

Create the depth-matched T-cell expression object used for cross-condition state comparisons.

## Inputs

- `A016_t_cells`
- `../../artifacts/A016_t_cells/data.rds`
- SHA-256: `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`

## What was done

Each retained T cell was randomly thinned to 3,000 total counts using a fixed seed.

## Why

Sequencing depth differs substantially between experimental groups. This artifact standardizes observed library depth before signature comparisons.

## Method status

Project-specific descriptive transformation.

The thinning operation itself is standard random subsampling, but its use here is an analysis choice rather than a canonical biological normalization method.

## Output

- `data.rds`
- 6,200 cells
- 30,000 features

## Characterization

See `characterization/summary.tsv`.

## Assumptions and limitations

- Thinning discards information.
- Equal observed counts do not remove all technical differences.
- This does not create biological replication.

## Reproduction

```bash
Rscript ../../scripts/17b_state_depth_control.R
```

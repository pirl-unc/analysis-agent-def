# A17b: Depth-matched T cells: thinned to 3,000 counts and rescored

Status: **candidate**. Contract version 0.1.41. Artifact type: data.

## Scientific purpose

The object on which the cross-arm comparisons of state composition, state-level expression and pathway activity are made (A20, A21 and A23's composition), because it holds detection constant across arms. DECISIONS.md 2026-09-14 requires depth matching for composition and state comparisons and allows per-gene contrasts and count-share measures at native depth, so A22's interferon and glycolysis ratios are computed on A17 at native depth and recomputed at thinning targets from 1,500 to 8,000, and A23's CD4/CD8 call and scFv share are made on all T cells at native depth.

## Inputs

- `A17` `../A17_t_states/data.rds`
  SHA-256 `e4a8e743d65894db1e84b49a5059104573fde05248188aca076e0c1ad23d875d`
- `A17` `../A17_t_states/signatures.rds`
  SHA-256 `86b980c7b73bac668089f8d322adbf82ca9f7214fe23d87ec7f305525c1b42ec`

## What was done

- Computed the Spearman correlation of each native signature score with log10 depth inside each arm.
- Kept the 5579 cells with at least 3000 counts and thinned every count of each cell binomially with probability 3000 / nCount_RNA (seed 20260914), so each cell's total is 3000 in expectation; realised totals run 2847 to 3170.
- Built the output as a new object from the thinned counts and the retained cells' A17 `colData` alone; A17's `logcounts`, `rowData` and `metadata()` are not carried (A17 has no reducedDims), and `metadata()$thinning` records the target, the seed and the per-arm cell tables before and after.
- `computeLibraryFactors` and `logNormCounts` on the thinned counts; UCell rescoring with the A17 gene sets.
- Compared mean scores and arm rankings, native against thinned, and reassigned the dominant state.

Parameters:

- `target_counts` = 3000
- `ucell_maxRank` = 1500
- `state_z_threshold` = 0.5
- `seed` = 20260914

Declared steps, in order (the manifest's `operation.steps`):

1. **filter** -- Keep T cells with nCount_RNA >= 3000: 5579 of 6596.
   axis: per cell
   parameters: rule = nCount_RNA >= 3000; remaining = 5579; removed = 1017
   consequential
2. **downsample** -- Every non-zero count of a kept cell is replaced by rbinom(1, count, 3000 / nCount_RNA), so the cell's expected total is 3000 (realised totals 2847 to 3170, median 3000); the original colData, including nCount_RNA, is kept unchanged.
   axis: per cell, each count independently
   parameters: target_counts = 3000; unit = expected total counts per cell; probability = 3000 / nCount_RNA; seed = 20260914; realised_range = 2847, 3170; invariants = every thinned count is at most its A17 count; the sum over a cell of (thinned count) has mean target and binomial spread
3. **extract** -- The output is built as a new SingleCellExperiment from two parts of A17 only: the thinned `counts` (rownames kept, all 30928 genes) and the retained cells' `colData` (every A17 column; `sizeFactor` is then replaced by the next step's library size factor). A17's `logcounts`, its `rowData` (feature_id, symbol, is_car_transgene, n_cells_detected, total_counts, n_cells_detected_postqc, sym) and its `metadata()` (trailmaker_reference, cd3_car_reference, gene_annotations, provenance, common_floor, qc, scDblFinder.threshold, doublets, structure, car_call, hvg, hvg_note, nPC) are not carried; A17 carries no reducedDims, so none is dropped. Nothing else is taken from A17.
   axis: whole object
   parameters: source = A17, retained cells; taken = counts (thinned, step 2), colData; not_carried = logcounts, rowData, metadata; a17_rowdata = feature_id, symbol, is_car_transgene, n_cells_detected, total_counts, n_cells_detected_postqc, sym; a17_metadata = trailmaker_reference, cd3_car_reference, gene_annotations, provenance, common_floor, qc, scDblFinder.threshold, doublets, structure, car_call, hvg, hvg_note, nPC; a17_reduceddims = none
4. **normalize** -- Divide each cell's thinned counts by its library size factor: total thinned counts over the mean total (scuttle::computeLibraryFactors), mean 1; stored as sizeFactors().
   axis: per cell
   parameters: size_factors = colSums(counts) / mean(colSums(counts)); method = scuttle::computeLibraryFactors
5. **log** -- logcounts = log2(normalized thinned count + 1).
   parameters: base = 2; pseudocount = 1
6. **score** -- Per cell, UCell score of each of the eight A17 sets (signatures.rds) on the thinned logcounts (maxRank 1500), as `thin_<set>` in [0, 1]; the native `sig_<set>` columns are kept for comparison.
   axis: per cell
   parameters: method = UCell::ScoreSignatures_UCell; input = thinned logcounts; maxRank = 1500; sets = A17 signatures.rds
7. **standardize** -- Intermediate, not stored: each of the six thinned state scores centred and scaled across the retained cells (base::scale, sd with n - 1).
   axis: per signature across cells
   parameters: sd = sample (n - 1); signatures = naive_stem, memory, activation, prolif, cytotoxic, exhaustion
8. **classify** -- `state_thin` = the state with the highest z among the six (ties to the first in the order above), or "mixed/low" when the highest z is below 0.5 (the same threshold as A17's `state`, with A17's reason: a half-standard-deviation margin, untuned, tabulated at 0.25, 0.5 and 1.0 in A22); agrees with the native `state` in 61.6% of cells. Like A17's `state`, `state_thin` is a coarse stratum for other analyses and is never reported as composition (DECISIONS.md 2026-09-14, overlapping axes); composition is A23.
   axis: per cell
   parameters: rule = argmax z (max.col ties.method = "first"); mixed/low if max z < 0.5; ties = first signature in the order naive_stem, memory, activation, prolif, cytotoxic, exhaustion; z_threshold = 0.5; counts = {naive_stem = 804, memory = 715, activation = 855, prolif = 1010, cytotoxic = 629, exhaustion = 754, mixed/low = 812}
   consequential
9. **other** -- A record of the thinning is stored under metadata()$thinning, the object's only metadata entry: `target` 3000, `seed` 20260914, and `cells_before` and `cells_after`, the per-arm cell tables of A17 and of this object (the same numbers as characterization/cells_per_arm.tsv). No assay, colData or rowData value is changed.
   axis: object metadata
   parameters: entry = metadata()$thinning; fields = target, seed, cells_before, cells_after; target = 3000; seed = 20260914
   expected invariant: names(metadata(A17b)) is "thinning"; metadata(A17b)$thinning$target is 3000 and $seed 20260914; $cells_before equals A17's table(condition) and $cells_after equals table(A17b$condition), both equal to characterization/cells_per_arm.tsv

## Why it was done

5 of 8 signature rankings change when depth is equalised (naive_stem, memory, prolif, ifn_alpha, ifn_gamma; `characterization/arm_ranking_native_vs_thinned.tsv`, column ranking_holds). Those orders rank all six arms, Input included at the 9 cells the thinning leaves it, though DECISIONS.md 2026-09-14 excludes Input from every depth-matched panel; over the five transduced arms alone (columns *_transduced) the ranking changes for 3 of 8 (naive_stem, prolif, ifn_gamma), so 2 of the six-arm changes are Input's move alone. Every comparison of state composition or state-level expression reported downstream is made on this object; the per-gene contrasts and count-share measures the decision allows at native depth (A22, A23) name their depth where they are reported. The target of 3,000 counts is the largest round number below the median depth of the shallowest manufactured arm (RT_expanded, 3,297.5), so that about half of that arm is kept (756 of 1298) while the floor stays about twice the QC floor of 1,469; a lower target would keep more of RT_expanded at the cost of detecting less of every gene set in every cell, and a higher one would leave RT_expanded resting on a small deep minority. A22 recomputes the interferon and glycolysis ratios at targets from 1,500 to 8,000, and the ratios hold, so the headline results do not depend on the choice. UCell (Andreatta and Carmona 2021) and scuttle (McCarthy et al. 2017) are cited below; the sets are A17's. RT_expanded is dominant-memory far more often than the other arms at thinned depth (225 of 756 cells, 29.8%, against 5.3% to 13.7% elsewhere; `characterization/dominant_state_thinned_by_condition.tsv`), consistent with the extra eight days of culture before its day-11 fixation.

## Method status

Method status: **nonstandard**.

Nonstandard as a whole, built from cited standard parts: binomial thinning is a standard depth-matching device, and the scoring and normalization it feeds are the cited UCell and scuttle methods; the use of the thinned object as the basis for every cross-arm comparison of state composition and state-level expression (per-gene contrasts and count-share measures are allowed at native depth, DECISIONS.md 2026-09-14, and A22 and A23 name their depth where they report them), the 3,000-count target, and the exclusive `state_thin` label kept for stratification only, are project choices, with their reasons under Why it was done.

Citations:

- Andreatta M, Carmona SJ. UCell: robust and scalable single-cell gene signature scoring. Computational and Structural Biotechnology Journal 2021;19:3796-3798. (the rescoring, step 6) doi:10.1016/j.csbj.2021.06.043
- McCarthy DJ, Campbell KR, Lun ATL, Wills QF. Scater: pre-processing, quality control, normalization and visualization of single-cell RNA-seq data in R. Bioinformatics 2017;33:1179-1186. (scuttle::computeLibraryFactors and logNormCounts, steps 4 and 5) doi:10.1093/bioinformatics/btw777

## Output

- `data.rds` (rds), SHA-256 `e25f8ae5718632d7b3ff330855e1a48d22543f3800683dca83d3a08df15ae5da`
- dimensions: 30,928 rows x 5,579 columns
A `SingleCellExperiment` of the retained cells that carries thinned `counts` and the `logcounts` recomputed from them, `colData` (every A17 column, `sizeFactor` replaced by the library size factor of the thinned counts, plus the eight `thin_*` scores and `state_thin`), and one `metadata()` entry, `thinning` (target, seed, per-arm cell tables before and after). It carries nothing else of A17 (step 3): no `rowData` (A17's symbol, is_car_transgene and sym are not carried; genes are identified by rownames, the feature ids), none of A17's `metadata()` (hvg, hvg_note, nPC, the QC record and the provenance stay in A17), and no reducedDims (A17 has none). `state_thin` is the exclusive highest-z label recomputed on the thinned scores (mixed/low below z = 0.5, as in A17); it exists as a coarse stratum for other analyses and is never reported as composition.

## Characterization

- `characterization/summary.tsv`
- `characterization/cells_per_arm.tsv`
- `characterization/score_depth_correlation_native.tsv`
- `characterization/arm_ranking_native_vs_thinned.tsv`
- `characterization/thinned_order_gaps.tsv`
- `characterization/dominant_state_thinned_by_condition.tsv`

`characterization/summary.tsv`: mean thinned score per signature per arm. `characterization/cells_per_arm.tsv`: cells before and after. `characterization/score_depth_correlation_native.tsv`: the within-arm depth correlations that motivated the thinning. `characterization/arm_ranking_native_vs_thinned.tsv`: the arm order by mean score, native against thinned, over all six arms (ranking_holds) and over the five transduced arms (ranking_holds_transduced). `characterization/thinned_order_gaps.tsv`: per signature, the smallest gap in mean thinned score between adjacent arms of each thinned order, with the arms concerned, beside whether the order holds. `characterization/dominant_state_thinned_by_condition.tsv`: the census of the `state_thin` strata per arm, a record of the stratification and not a composition result (composition is A23 and F23).

## Assumptions and limitations

Assumptions:

- Binomial thinning of counts is a fair model of sequencing a cell more shallowly.
- Cells above the target are representative of their arm after the shallower ones are dropped.

Limitations:

- Thinning discards cells: 1017 of 6596 T cells fall below 3000 counts, and RT_expanded and Input lose the most.
- Equal observed counts do not remove technical differences other than depth.
- Depth matching does not create biological replication.
- The thinned counts, and with them the thinned scores, the eight arm orders and the `state_thin` counts, are one binomial realisation of the thinning (seed 20260914), drawn once and not repeated; the arm-order comparison and the count of orders that change rest on that draw. How much a second draw could move an order depends on the gap between adjacent arms: over the five transduced arms the smallest gap in mean thinned score is 0.0001 (naive_stem, Drydux_ab_v_N > MASTER), and among the signatures whose five-arm order changes the smallest gap between adjacent arms is naive_stem 0.0001 (Drydux_ab_v_N > MASTER), prolif 0.0002 (MASTER > Drydux_ab_v_N), ifn_gamma 0.0030 (MASTER > Drydux_ab_v_N) (`characterization/thinned_order_gaps.tsv`). Whether one draw's spread covers gaps of that size was not measured here; A22 recomputes the interferon and glycolysis ratios at five thinning targets, each one draw, and those ratios hold across them.

## Reproduction

From the workspace root:

```bash
Rscript scripts/17b_state_depth_control.R
```

Seed: `20260914`.

Run in container `agent_r.sif` (/proj/bgvincentlab/users/dbortone/agent_resources/images/versions/v0.1.5/agent_r.sif) on c151406.ll.unc.edu, Linux 5.14.0-611.16.1.el9_7.x86_64, R version 4.4.1 (2024-06-14).

The manifest (`manifest.yaml`) carries the same provenance in machine-readable form.
`run_report.txt` is the console report the script printed while producing this artifact.

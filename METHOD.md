# ogmp-reconcile: method specification

Spec version 0.1 (draft). This document is the single source of truth for the calculations. The browser tool, the reference implementation in `reference/` and any future package must reproduce the shared test cases in `spec/test-cases/` within the stated tolerance.

## 1. Purpose and scope

The method supports the numeric part of reconciling a bottom-up (source-level) methane inventory with top-down (site-level) measurements. It is framed for the step from OGMP 2.0 Level 4 to Level 5 reporting, and it produces documentation that is useful for the comparison and reconciliation duties in Article 12 of the EU methane regulation.

It does three things:

1. Compares the inventory and the site-level result on the same spatial and temporal basis, with uncertainty.
2. Tracks the gap through a waterfall of explained adjustments and an unexplained residual.
3. Builds Level 5 candidate estimates, with uncertainty, for each reconciliation outcome in the OGMP pathway.

It does not do any of the following:

- It does not find the cause of a discrepancy. Reconciliation is an engineering investigation and this method only structures and records it.
- It is not verification, assurance or a statement of compliance.
- It does not convert measurements into emission rates. Site-level inputs are already methane rates in kg/h.

## 2. Framework and regulatory context

- OGMP 2.0 asks reporters to reconcile source-level (Level 4) estimates with site-level measurements before reporting at Level 5. The [OGMP 2.0 training material on reconciliation](https://www.ogmpartnership.org/sites/default/files/resources/2026-10/Understanding%20Reconciliation%20and%20Level%205%20Reporting_Final.pdf) describes the comparison at similar spatial and temporal scales, instantaneous and annualised reconciliation, the use of reconciliation units to avoid compensating errors, and three pathways:
  - Pathway 1: reasonable agreement.
  - Pathway 2: the discrepancy is explained, with outcomes a to d, each with its own Level 5 formula.
  - Pathway 3: the discrepancy is unresolved and the estimate stays at Level 4.
- That document is training material. Where approved OGMP guidance differs, such as the [uncertainty and reconciliation guidance](https://www.ogmpartnership.org/sites/default/files/2025-04/OGMP-2.0-UR-Guidance-document-SG-approved%20(1).pdf) and the [Level 5 verification guidance](https://www.ogmpartnership.org/sites/default/files/resources/2026-11/Oil%20and%20Gas%20Methane%20Partnership%202.0%20OGMP%202.0%20Level%205%20Verification%20Guidance.pdf), the approved guidance takes precedence.
- [Regulation (EU) 2024/1787](https://eur-lex.europa.eu/legal-content/EN/ALL/?uri=OJ:L_202401787), Article 12:
  - Paragraph 3 complements source-level reporting with site-level measurements.
  - Paragraph 6 requires the two to be compared. Statistically significant discrepancies must be notified to the competent authority without delay, before the end of the reporting period. The reconciliation is carried out as soon as possible and its results are reported no later than the next reporting period. It must address at least the accuracy and appropriateness of the technologies and methods and the data uncertainties, including extrapolation, and numerical adjustments must be implemented.
  - Reporting dates were amended in late 2026. This specification does not restate dates. Check the current text.

The regulation does not define "statistically significant" numerically. This method provides an indicator (section 5) and labels it as a tool convention.

## 3. Inputs

The machine-readable form is `spec/input.schema.json`. All masses are methane.

| Block | Field | Meaning |
|---|---|---|
| settings | `mode` | `annualized` (compare annual values) or `instantaneous` (compare rates during the survey) |
| settings | `confidence` | 0.90, 0.95 or 0.99 for the interval tests |
| settings | `correlation` | rho in 0..1, common pairwise correlation between source-level errors (default 0) |
| settings | `operating_hours` | hours per year used to annualise site-level rates (default 8760) |
| settings | `temporal_unc_pct` | 95 % expanded uncertainty from extrapolating snapshot rates to a year, percent of the annualised value |
| settings | `materiality_pct` | tool heuristic, default 30 (not an OGMP or EU threshold) |
| settings | `outcome` | `P1`, `P2a`, `P2b`, `P2c`, `P2d` or `P3` |
| settings | `l5_basis` | `site` selects the site-based estimate for P1. `difference` selects the L4 plus annualised difference for P2b. |
| sources | `annual_t` | annual emission, t CH4/yr, always required |
| sources | `rate_kgh` | rate during the survey, kg/h, required in instantaneous mode |
| sources | `unc_pct` | 95 % expanded uncertainty as a half-width, percent of the value |
| sources | `unit` | reconciliation unit (default `Site`) |
| sources | `in_scope` | false if the site-level method is not expected to see the source |
| readings | `unit`, `rate_kgh`, `unc_pct` | one site-level (or unit-level) measurement |
| adjustments | `cause`, `value`, `annual_t`, `unc_pct` | signed explained effect on the inventory |

`unc_pct` is always a 95 % expanded uncertainty, as in OGMP reporting, whatever `confidence` is set to.

## 4. Calculations

Notation: Z95 = 1.959963984540054. z is the two-sided normal quantile for the chosen confidence: 1.6448536269514722 (90 %), 1.959963984540054 (95 %) or 2.5758293035489004 (99 %).

### 4.1 Standard deviation and aggregation

For a value x with expanded uncertainty u (percent), sigma = |x| · u / 100 / Z95.

Source-level values are summed with a common correlation rho:

    total = sum(x_i)
    variance = (1 - rho) · sum(sigma_i^2) + rho · (sum(sigma_i))^2

rho = 0 gives independent errors (root-sum-of-squares) and rho = 1 gives fully correlated errors (linear sum of sigmas).

### 4.2 Site-level result per reconciliation unit

For a unit with n readings r_j (kg/h) and uncertainties sigma_j:

    mean m = sum(r_j) / n
    instrument variance = sum(sigma_j^2) / n^2
    sampling variance = s^2 / n  where s^2 is the sample variance (n-1); zero if n = 1
    sigma_rate^2 = instrument variance + sampling variance

With n = 1 the sampling variance cannot be estimated. It is set to zero and the flag `single_reading` is raised. With n of 2 or more, instrument noise is partly counted in both terms. This is deliberately conservative.

### 4.3 Annualisation

    B_ann = m · H / 1000                                   (t/yr, H = operating hours)
    sigma_ann^2 = (H/1000)^2 · sigma_rate^2 + (temporal_unc_pct/100 · B_ann / Z95)^2

Units are treated as independent, so unit variances add. Instantaneous mode compares m and sigma_rate directly, with no temporal term.

### 4.4 Compared set and omitted sources

- A source is compared when `in_scope` is true and its unit has at least one reading.
- All other sources are omitted, O in t/yr.
- Version 0.1 handles scope only by excluding sources from both sides of the comparison. Omitted sources are added back for Level 5 (section 8). OGMP requires Level 5 to include all sources, including those below detection, intermittent, abnormal or newly found.

### 4.5 Totals

- L4 = sum of all source `annual_t`, with sigma_L4 from 4.1.
- A_ann and sigma_A_ann are the same for the compared sources.
- B_ann = sum of the unit values, with sigma_B_ann the root of the summed unit variances.
- The comparison basis is annual (A_ann, B_ann) or, in instantaneous mode, A = sum of `rate_kgh` of the compared sources and B = sum of unit means.

## 5. Comparison and status

With A, sigma_A (inventory) and B, sigma_B (site-level) on the same basis:

    d = B - A
    sigma_d = sqrt(sigma_A^2 + sigma_B^2)
    band_A: |d| <= z · sigma_A    (site-level central estimate lies within the source-level band)
    band_B: |d| <= z · sigma_B    (inventory central estimate lies within the site-level band)

Agreement follows the OGMP wording: the central estimate of one result must lie within the uncertainty band of the other.

- If both sides are quantified (sigma > 0): `pass` if both bands hold, `partial` if one holds, `fail` if neither.
- If only one side is quantified: `pass` or `fail` on that band.
- If neither is quantified: `not_assessable`.

Further indicators:

- `rel_diff` = d / A (null if A = 0).
- `material` is true if |rel_diff| > `materiality_pct`. If A = 0, it is true when d is not zero.
- `z_stat` = d / sigma_d.
- `eu_significant` is true if |z_stat| > z. It is an indicator for the "statistically significant" wording in Article 12(6). It is not a legal test.

Status, in order of precedence:

| Status | Condition |
|---|---|
| `not_assessable` | agreement is `not_assessable` |
| `agreement` | `pass` and not material |
| `agreement_review` | `pass` but material: the intervals overlap because uncertainty is large, and the OGMP material says large uncertainty with a substantial difference should be investigated |
| `borderline` | `partial` |
| `discrepancy` | `fail` |

The site total and each unit are evaluated in the same way. A unit with no readings gets status `no_site_data`.

## 6. Flags

| Code | Raised when |
|---|---|
| `single_reading` | a unit has one reading (per unit) |
| `unit_no_site_data` | a unit has inventory sources but no readings (per unit) |
| `unit_no_inventory` | a unit has readings but no inventory sources (per unit) |
| `uncertainty_not_quantified` | the site status is `not_assessable` and readings exist |
| `no_site_readings` | there are no readings at all |
| `compensating_errors_possible` | the site status is `agreement` or `agreement_review` but at least one unit is a `discrepancy` |

The order of flags in the output is: per-reading-unit flags (`single_reading`), then `unit_no_site_data` per unit, then `unit_no_inventory`, then `uncertainty_not_quantified`, `no_site_readings`, `compensating_errors_possible`.

## 7. Adjustments and waterfall

Each adjustment is a signed `value` on the comparison basis (t/yr annualised, kg/h instantaneous). Then:

    explained = sum(value)
    residual = d - explained          (unexplained)

The waterfall list is: inventory A, each adjustment, residual, site-level B. In instantaneous mode, `annual_t` on each adjustment is needed to build the L4 plus adjustments estimate; without it that candidate is absent.

## 8. Level 5 candidates

All in t/yr with 1-sigma and U95 = Z95 · sigma / value · 100 (percent, null if value is not positive).

| Key | Value | Sigma |
|---|---|---|
| `L4_as_L5` | L4 | sigma_L4 |
| `site_based` | B_ann + O | sqrt(sigma_B_ann^2 + sigma_O^2) |
| `L4_plus_diff` | L4 + (B_ann - A_ann) | sqrt(sigma_L4^2 + sigma_A_ann^2 + sigma_B_ann^2), conservative: ignores covariance |
| `L4_plus_adj` | L4 + sum(annual adjustment) | sqrt(sigma_L4^2 + sum(sigma_adj^2)), only if every adjustment has an annual value |

Selection by `outcome`:

| Outcome | Meaning (OGMP) | Selected |
|---|---|---|
| P1 | reasonable agreement | `L4_as_L5`, or `site_based` if `l5_basis` is `site` |
| P2a | updated Level 4 after explained causes | `L4_plus_adj` |
| P2b | L4 plus correction, or L4 plus annual extrapolation of the difference | `L4_plus_diff` if `l5_basis` is `difference`, else `L4_plus_adj` |
| P2c | site-level extrapolation replaces the inventory | `site_based` |
| P2d | L4 kept as L5, discrepancy documented | `L4_as_L5` |
| P3 | unresolved | none (stays Level 4) |

`selected` is null if the chosen candidate is not available.

## 9. Conformance

Each file in `spec/test-cases/` has `input`, `expected` (the complete output of the reference implementation) and `tolerance`. An implementation conforms if, for every case, it produces the same structure as `expected`: strings, booleans and nulls equal; arrays equal in length and order; numbers equal within `abs(a - b) <= abs_tol + rel_tol · abs(b)`, with `rel` = `abs` = 1e-9.

Cases are regenerated with `python3 spec/build_cases.py`. When the method changes, bump the spec version, regenerate, and review the diffs.

## 10. Assumptions and limitations

- Normal approximation. Real emission distributions are skewed, and Monte Carlo or lognormal treatment is planned for a later version.
- No Student-t correction for small n; the sampling term with n = 2 or 3 is itself uncertain.
- Source-level errors share one rho. Top-down and bottom-up errors are assumed independent of each other.
- `materiality_pct` is a screening heuristic. OGMP does not set one.
- Statistical consistency is not proof that the inventory is right: low-resolution top-down results and wide uncertainties agree with many inventories.
- Results depend entirely on the quality of the inputs, in particular the matching of the survey period and sources to the inventory.

## 11. Roadmap

- v0.2: seeded Monte Carlo and lognormal option, t-quantiles for small n, scope handling by adding omitted sources to the site-level result, multi-year and multi-survey aggregation.
- Python package and CLI that run these cases in CI, plus synthetic sample facilities (clearly labelled as synthetic).
- Optional input feed from LDAR-Sim runs for the fugitive bucket.

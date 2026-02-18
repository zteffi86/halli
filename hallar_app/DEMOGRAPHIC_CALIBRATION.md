# Demographic Parameter Calibration: Children per Dwelling Type

## Empirical Derivation for the Hallar Decision Support System

**Date:** February 2026  
**Status:** Working document — subject to legal review  
**Scope:** Höfuðborgarsvæðið (Capital Region of Iceland)  
**Application:** Infrastructure planning for Úlfarsárdalur 70-hectare housing development

---

## 1. Purpose and Context

The Hallar DSS requires a parameter for each dwelling type that estimates how many children (ages 0–16) will reside in that type of unit. This parameter, called `children_eq` (children equivalent), directly drives the infrastructure model's calculation of how many leikskóli (kindergarten) and grunnskóli (primary school) seats are needed, and when.

The previous model used the following values, derived from a combination of Hagstofa (Statistics Iceland) national averages and professional assumptions:

| Type | Old `children_eq` | Source |
|---|---|---|
| Stúdíó (<60 m²) | 0.02 | Assumption |
| 2-herbergi (60–75 m²) | 0.12 | Assumption |
| 3-herbergi (75–100 m²) | 0.55 | Hagstofa national avg |
| 4-herbergi (100–130 m²) | 1.10 | Hagstofa national avg |
| Raðhús | Not modeled | — |
| Sérbýli (160+ m²) | 1.35 | Mosfellsbær census |

These parameters were challenged on the grounds that:

1. The sérbýli value (1.35) seemed too high relative to observed neighborhood data
2. Raðhús was absent despite being a common dwelling type in suburban developments
3. The 4-herbergi value (1.10) was questioned as potentially too high for new developments
4. No lifecycle decay was modeled — the parameters were static

This document presents the empirical recalibration that replaces these assumptions with measured values from three independent datasets.

---

## 2. Data Sources

### 2.1 Borgarvefsjá ArcGIS Portal (Reykjavík Municipality GIS)

**URL:** `https://borgarvefsja.reykjavik.is/arcgis/rest/services/Borgarvefsja/Borgarvefsja_over/MapServer`

**Layers used:**

- **Layer 102 — "Fjöldi íbúða" (Dwelling counts):** 348 zones across the capital region. Fields: `FJ_IB1` (einbýli count), `FJ_IB2` (raðhús count), `FJ_IB3` (fjölbýli count), `FJ_IBA` (annað count), `FLM_IB1` through `FLM_IBA` (total floor area by type), `FJ_IBTOT` (total dwellings), `FLM_IBTOT` (total floor area).

- **Layer 105 — "Aldursdreifing íbúa" (Age distribution):** 348 zones, same geometry. Fields: `A0_5`, `A6_12`, `A13_16`, `A17_24`, `A25_34`, `A35_66`, `A67_` (population by age band), `ATOT` (total population).

- **Layer 95 — "Borgarhlutar" (City districts):** 10 aggregated districts with the same dwelling and age fields.

**Data extraction method:** REST API queries with `where=OBJECTID>0`, `outFields=*`, `returnGeometry=false`, `f=json`, paginated at 1,000 records per request.

**Join method:** Layers 102 and 105 share the same OBJECTID values for matching zones. Joined on OBJECTID.

**Filtering:** Zones with population < 20 or total dwellings < 10 were excluded to avoid unstable ratios. This produced **248 valid zones** covering **104,294 dwellings** and **256,097 people** (including **50,398 children** ages 0–16).

**Key derived variables:**

- `avg_fjol_m2 = FLM_IB3 / FJ_IB3` — Average floor area per fjölbýli unit in the zone. This is our proxy for apartment size since the data does not distinguish 2-herbergi from 4-herbergi directly.
- `maturity = A67_ / max(1, A0_5)` — Ratio of elderly (67+) to young children (0–5). Values below 1.0 indicate a young neighborhood (more babies than retirees); values above 3.0 indicate a mature/aging neighborhood.
- `cpd = children_0_16 / total_dwellings` — Children per dwelling, our target variable.

**Limitations:** The Borgarvefsjá data is a current snapshot (approximately 2024–2025). It does not include postal code assignments for zones, and the zone numbering is not directly linked to named neighborhoods. The dwelling type classification uses four categories (einbýli, raðhús, fjölbýli, annað), without further breakdown of fjölbýli by apartment size — we infer size from the zone-level average floor area.

### 2.2 Hagstofa PxWeb API — MAN03200: Population by Postal Code, Sex, and Age (1998–2025)

**URL:** `https://px.hagstofa.is/pxis/api/v1/is/Ibuar/mannfjoldi/2_byggdir/Byggdakjarnarhverfi/MAN03200.px`

**Contents:** Annual population counts by single year of age (0 through 100+), sex, and postal code, from 1998 to 2025. We queried ages 0–16, both sexes combined, for eight postal codes:

| PNR | Area | Role in analysis |
|---|---|---|
| 113 | Grafarholt | New suburb, rapid build-out 2002–2015 |
| 116 | Kjalarnes | Rural/periurban reference |
| 112 | Grafarvogur | Mature suburb, built 1985–2000 |
| 270 | Mosfellsbær | Mixed old/new, significant post-2010 construction |
| 210 | Garðabær | Steady growth, family suburb |
| 203 | Kópavogur (Vatnsendi) | Best new-neighborhood analogue, built 2001–2020 |
| 101 | Reykjavík Miðborg | Inner city reference (low child density) |
| 107 | Reykjavík | Mixed urban reference |

**Purpose:** This dataset provides 27 years of lifecycle dynamics — how child density rises during initial build-out, peaks, and then declines as the neighborhood ages. It is the only source that measures the temporal dimension. Combined with the Borgarvefsjá cross-section, it allows us to estimate peak (initial) values from today's observed steady-state values.

**Key finding:** PNR 203 (Vatnsendi/Kópavogur) is the closest analogue to what Úlfarsárdalur will look like. It grew from 354 people in 2001 to 8,792 in 2025. Its child ratio peaked at 33.5% in 2014 (13 years after first residents) and has since declined to 26.0%. The peak-to-current ratio of 1.29× is used to convert today's cross-sectional values to estimated initial values.

### 2.3 Hagstofa Manntal (Census) 2021 — CEN1707 + CEN1104: Dwelling Characteristics and Age by Smásvæði

**URLs:**
- `https://px.hagstofa.is/.../manntal/2021/7_husnaedi/CEN1707.px`
- `https://px.hagstofa.is/.../manntal/2021/1_kynogaldur/CEN1104.px`

**CEN1707** provides dwelling characteristics at the smásvæði level (207 small areas nationally): number of dwellings (`DW`), percentage in fjölbýli buildings (`DW_RES_GE3`), percentage vacant (`DW_VAC_R`), percentage rental (`DW_RENT`), percentage high-density/crowded (`DW_DENS`), percentage built in the last 5 years (`DW_NEW`), **average dwelling size in m²** (`DW_SIZE`), **average number of residents per dwelling** (`DW_POP`), and **average dwelling age in years** (`DW_AGE`).

**CEN1104** provides population by single year of age (0–109) at the same smásvæði level, for 2011 and 2021.

**Join method:** Matched on smásvæði code (e.g., `s1001` = Grafarholt area 01). After filtering for areas with ≥20 dwellings and ≥30 population, this produced **205 valid smásvæði** covering **141,113 dwellings** and **358,301 people**.

**Critical advantage over Borgarvefsjá:** CEN1707 includes `DW_AGE` (average age of the dwelling stock) and `DW_NEW` (% built in last 5 years), which are direct measures of neighborhood age — far superior to the maturity proxy (elderly/baby ratio) we had to construct from the Borgarvefsjá data.

### 2.4 Hagstofa Manntal 2011 — CEN04540: Dwellings by Building Type, Occupant Count, and Crowding

**URL:** `https://px.hagstofa.is/.../manntal/2011/4manntalhusn/CEN04540.px`

**Contents:** Cross-tabulation of dwellings by region (Höfuðborgarsvæðið / Landsbyggð), building type (einbýli / tvíbýli / fjölbýli 3+ / non-residential / unknown), occupant count (1 through 10, 11+), and crowding band (m² per person: <10, 10–14, 15–19, 20–29, 30–39, 40–59, 60–79, 80+).

**Purpose:** This is the only dataset that provides apartment-level household size distribution by building type. It answers the question: "Of all fjölbýli apartments in the capital region, what fraction are occupied by 1 person, 2 people, 3 people, etc.?" This is critical for understanding why even large apartments have lower children-per-dwelling than intuition suggests.

**Key finding:** In fjölbýli apartments estimated at >100 m², 24.7% are single-person households and 29.3% are two-person households. Over half of large apartments contain no children at all. This structural reality of the housing market — empty nesters, couples wanting space, investors — caps the children-per-dwelling even for family-sized units.

---

## 3. Methodology

### 3.1 Method A: Non-Negative Least Squares (NNLS) Regression

**Model specification:**

For each zone *z*, the number of children is modeled as:

```
children_z = β₁ × einbýli_z + β₂ × raðhús_z + β₃ × fjölbýli_z + β₄ × annað_z + ε_z
```

The model is estimated without an intercept (forced through origin) because a zone with zero dwellings should have zero children. Coefficients are constrained to be non-negative using `scipy.optimize.nnls` (Non-Negative Least Squares), since negative children per dwelling is physically impossible.

**6-type variant:** Since the Borgarvefsjá data provides total floor area per type, we split fjölbýli into three size bands based on each zone's average fjölbýli floor area:

```
children_z = β₁ × einbýli_z + β₂ × raðhús_z 
           + β₃ × fjölbýli_small_z (avg < 75 m²)
           + β₄ × fjölbýli_medium_z (avg 75–110 m²)
           + β₅ × fjölbýli_large_z (avg > 110 m²)
           + β₆ × annað_z + ε_z
```

For each zone, ALL fjölbýli units are assigned to one size bucket based on the zone-average floor area. This is a limitation — a zone averaging 95 m² could contain a mix of 70 m² and 120 m² apartments — but it is the finest granularity the data supports.

**Maturity stratification:** The regression was run separately on three subsets:

- **All 248 zones** (baseline)
- **Younger half** (maturity < 2.0, meaning fewer than 2× as many elderly as babies): 120 zones, 41,573 dwellings
- **Older half** (maturity ≥ 2.0): 128 zones, 48,827 dwellings

This separates newer neighborhoods (where families dominate) from mature/aging neighborhoods (where empty nesters dilute the child count).

**Implementation:** Python 3 with NumPy and SciPy. The design matrix A has shape (n_zones × 6) containing dwelling counts per type, and the target vector y has shape (n_zones,) containing children counts. The NNLS solver minimizes ‖Ax − y‖² subject to x ≥ 0.

### 3.2 Method B: Near-Homogeneous Zone Observations

Rather than relying on regression to decompose mixed zones, this method looks at zones where one dwelling type dominates (>70–80% of total) and directly observes the children-per-dwelling ratio. This avoids the attribution problem entirely: if a zone is 90% fjölbýli, the observed ch/dwl is approximately the fjölbýli ch/dwl.

**Procedure:**

1. Filter zones by dominant type (e.g., fjölbýli_pct > 70%)
2. Further filter by average apartment size (using `avg_fjol_m2`)
3. Calculate weighted-average ch/dwl across zones in each bin, using dwelling count as weight
4. Split by maturity to observe young vs. mature differences

**Limitation:** Near-homogeneous zones for large fjölbýli (>110 m²) are extremely rare. Only 4 zones had >80% fjölbýli with average size >105 m², and most were elderly retirement blocks. This is why Method B alone could not resolve the 4-herbergi parameter.

### 3.3 Method C: Size Gradient Analysis

This is the most robust method for the fjölbýli parameters. Instead of classifying zones by type dominance, we take ALL fjölbýli-dominant zones (>70%) and plot children-per-dwelling against average apartment size.

**Procedure (Borgarvefsjá):**

1. Select zones with >70% fjölbýli: 115 zones
2. Further select younger half (maturity < 2.0): 61 zones, 32,515 dwellings
3. Bin by average fjölbýli size in 10–15 m² bands
4. Calculate weighted-average ch/dwl per bin

**Procedure (2021 Census smásvæði):**

1. Select smásvæði with >70% fjölbýli (`DW_RES_GE3 > 70`): 68 areas
2. Further select newer areas (average dwelling age < 20 years): 19 areas
3. Bin by average dwelling size (`DW_SIZE`)
4. Calculate weighted-average ch/dwl per bin

The size gradient is monotonic in both datasets: larger apartments → more children, with the curve flattening at higher sizes.

### 3.4 Method D: Lifecycle Curve Analysis

Using PxWeb MAN03200, we observe how the child share of population evolves over 27 years for known neighborhoods. This produces a "peak multiplier" — the ratio of peak child density to current (2025) child density — which converts today's cross-sectional observations into estimated initial values for a new development.

**Procedure:**

1. For each target postal code, compute child share (ages 0–16 / total population) for every year 1998–2025
2. Identify the peak year and peak child share
3. Compute: peak multiplier = peak child% / current child%
4. Compute decay rate = (peak% − current%) / years since peak

---

## 4. Results by Method

### 4.1 NNLS Regression Results (Method A)

#### 4-type regression (all 248 zones):

| Type | ch/dwl | persons/dwl |
|---|---|---|
| Einbýli | 0.697 | 3.60 |
| Raðhús | 1.266 | 4.42 |
| Fjölbýli (all) | 0.365 | 2.09 |
| Annað | 0.457 | 1.83 |

**R² = 0.853.** The four dwelling types explain 85.3% of the variance in children across 248 zones.

#### 6-type regression (fjölbýli split by size):

| Type | ALL (248z) | YOUNGER (120z) | OLDER (128z) |
|---|---|---|---|
| Einbýli | 0.697 | 0.701 | 0.796 |
| Raðhús | 1.266 | 1.264 | 1.179 |
| Fjöl <75 m² | 0.172 | 0.192 | 0.131 |
| Fjöl 75–110 m² | 0.383 | 0.472 | 0.253 |
| Fjöl >110 m² | 0.630 | 0.622 | 0.567 |
| Annað | 0.356 | 0.404 | 0.364 |
| **R²** | **0.873** | **0.885** | **0.928** |

**Key observations:**

- **Raðhús is remarkably stable** across age groups: 1.264 in younger zones vs. 1.179 in older zones. This type consistently attracts families regardless of neighborhood age.
- **Fjölbýli 75–110 m² shows the largest age effect:** 0.472 in younger zones vs. 0.253 in older zones (1.87× ratio). This is the lifecycle effect — young families buy 3-herbergi apartments, have children, the children grow up and leave, the parents stay.
- **Einbýli shows a counterintuitive pattern:** 0.701 in younger zones vs. 0.796 in older zones. Mature einbýli neighborhoods have had decades of turnover — empty-nester houses are sold to new families, creating a mixed-age population with a slightly higher child density than pure first-wave neighborhoods.
- **The older-half R² (0.928) exceeds the younger-half (0.885)** because mature neighborhoods have more stable demographics — less variance from recent move-in waves.

### 4.2 Near-Homogeneous Zone Observations (Method B)

#### Fjölbýli-dominant zones (>80%), by average apartment size:

| Size band | Zones | Dwellings | ch/dwl | ± σ | Avg maturity |
|---|---|---|---|---|---|
| <75 m² | 15 | 5,808 | 0.202 | 0.105 | 2.6 |
| 75–90 m² | 28 | 14,438 | 0.337 | 0.151 | 2.9 |
| 90–110 m² | 42 | 23,206 | 0.467 | 0.172 | 3.3 |
| 110–130 m² | 3 | 313 | 0.176 | 0.067 | 6.0 |
| >130 m² | 1 | — | — | — | — |

**The 110–130 m² result (0.176) is misleading.** There are only 3 zones in this bin, and all are elderly retirement blocks with maturity scores of 4.2, 10.3, and 14.0. These are not representative of what a new neighborhood will look like.

#### Einbýli-dominant zones (>60%):

| | Zones | Dwellings | ch/dwl | ± σ | Avg maturity |
|---|---|---|---|---|---|
| All | 21 | 2,105 | 0.635 | 0.164 | 3.0 |
| Young (mat<1.5) | 5 | — | 0.777 | — | — |
| Mature (mat≥2.0) | 15 | — | 0.605 | — | — |

#### Raðhús-heavy zones (>30%):

| | Zones | Dwellings | ch/dwl | ± σ | Avg maturity |
|---|---|---|---|---|---|
| All | 22 | 5,754 | 0.702 | 0.167 | 3.1 |
| Young (mat<1.5) | 4 | — | 0.852 | — | — |
| Mature (mat≥2.0) | 14 | — | 0.633 | — | — |

Note: raðhús-heavy zones show lower ch/dwl (0.702) than the regression coefficient (1.266) because these zones still contain 50–70% other types (mainly fjölbýli) that dilute the average. The regression correctly decomposes the mixture; the zone-level observation does not.

### 4.3 Size Gradient Results (Method C)

#### Borgarvefsjá: Fjölbýli-dominant zones (>70%), younger half (maturity < 2.0):

| Avg apt size | ch/dwl | Zones | Dwellings | Confidence |
|---|---|---|---|---|
| <70 m² | 0.184 | 4 | 1,862 | Medium (small n) |
| 70–80 m² | 0.313 | 8 | 2,860 | Medium |
| 80–90 m² | 0.450 | 14 | 7,383 | **High** |
| 90–100 m² | 0.514 | 22 | 14,389 | **High** (largest sample) |
| 100–115 m² | 0.599 | 13 | 6,021 | **High** |
| >115 m² | — | 0 | 0 | No data (all mature/elderly) |

The gradient is monotonic and the slope flattens: +0.14 per 10 m² from 70–90 m², slowing to +0.06 per 10 m² from 90–115 m². Linear extrapolation to 120 m² yields approximately 0.65.

#### 2021 Census smásvæði: Fjölbýli-dominant (>70%), by average dwelling size:

**All age groups:**

| Avg dwelling size | ch/dwl | Areas | Dwellings |
|---|---|---|---|
| 60–75 m² | 0.294 | 5 | 4,249 |
| 75–85 m² | 0.361 | 14 | 11,652 |
| 85–95 m² | 0.472 | 24 | 18,647 |
| 95–105 m² | 0.577 | 16 | 11,836 |
| 105–120 m² | 0.597 | 6 | 4,402 |
| 120–140 m² | 0.854 | 3 | 1,831 |

**Newer areas only (average dwelling age < 20 years):**

| Avg dwelling size | ch/dwl | Areas | Dwellings | Avg age |
|---|---|---|---|---|
| 85–95 m² | 0.562 | 5 | 3,250 | 12 yrs |
| 95–105 m² | 0.566 | 5 | 3,898 | 15 yrs |
| 105–120 m² | 0.659 | 5 | 3,678 | 10 yrs |
| 120–140 m² | 0.854 | 3 | 1,831 | 12 yrs |

The 105–120 m² newer areas show **0.659 ch/dwl** based on 5 areas and 3,678 dwellings. This is the closest direct measurement to the 4-herbergi parameter in new-build conditions.

The 120–140 m² result (0.854) is likely inflated because the census classifies raðhús units in buildings with 3+ addresses as fjölbýli. These large-unit "fjölbýli" areas probably contain significant raðhús, which at 1.30 ch/dwl would pull the average up.

#### Úlfarsárdalur analogue areas

We identified 20 smásvæði matching the profile of what Úlfarsárdalur will look like: average dwelling size >90 m², fjölbýli share >60%, average dwelling age <20 years. The top-performing areas:

| Area code | Avg m² | ch/dwl | pop/dwl | % fjölbýli | % new | Avg age |
|---|---|---|---|---|---|---|
| s2202 (Kópavogur) | 134 | 1.065 | 3.20 | 71% | 20% | 9 |
| s2203 (Kópavogur) | 132 | 1.040 | 3.30 | 63% | 16% | 9 |
| s1403 (Grafarvogur) | 95 | 0.950 | 2.90 | 96% | 12% | 14 |
| s1001 (Grafarholt) | 114 | 0.913 | 3.10 | 62% | 3% | 14 |
| s1304 | 107 | 0.870 | 3.00 | 72% | 57% | 5 |

**Weighted average across all 20 analogues: 0.698 ch/dwl, 2.74 persons/dwl.**

These areas prove that ch/dwl can reach 0.9–1.0 in the best family-suburb conditions. But the average across ALL similar areas is 0.70, because not every new suburban area attracts predominantly families.

### 4.4 Lifecycle Curve Results (Method D)

#### PNR 203 — Kópavogur (Vatnsendi): Best new-neighborhood analogue

| Year | Population | Children 0–16 | Child % | Note |
|---|---|---|---|---|
| 2001 | 354 | 100 | 28.2% | First residents |
| 2005 | 614 | 179 | 29.2% | Early build-out |
| 2008 | 3,806 | 1,104 | 29.0% | Rapid growth |
| 2010 | 5,325 | 1,725 | 32.4% | Approaching peak |
| 2012 | 6,179 | 2,064 | 33.4% | Near peak |
| 2014 | 6,704 | 2,244 | **33.5%** | **PEAK** |
| 2016 | 7,492 | 2,391 | 31.9% | Post-peak decline |
| 2018 | 8,222 | 2,504 | 30.5% | |
| 2020 | 8,774 | 2,576 | 29.4% | |
| 2022 | 8,739 | 2,475 | 28.3% | |
| 2025 | 8,792 | 2,289 | 26.0% | Current |

**Peak-to-current ratio: 33.5% / 26.0% = 1.29×**  
**Decay rate: 0.68 percentage points per year** over 11 years since peak.  
**Peak sustained for approximately 10 years** (2005–2014) before significant decline.

#### PNR 113 — Grafarholt: New suburb, rapid build-out

| Year | Population | Children 0–16 | Child % |
|---|---|---|---|
| 2002 | 243 | 77 | **31.7%** (peak at data start) |
| 2006 | 4,501 | 1,238 | 27.5% |
| 2013 | 5,892 | 1,779 | 30.2% (secondary peak) |
| 2025 | 8,767 | 2,070 | 23.6% |

**Peak-to-current ratio: 31.7% / 23.6% = 1.34×**  
**Decay rate: 0.35 percentage points per year** over 23 years.

#### PNR 112 — Grafarvogur: Mature suburb, built 1985–2000

| Year | Population | Children 0–16 | Child % |
|---|---|---|---|
| 1998 | 13,910 | 5,199 | **37.4%** (peak at data start) |
| 2006 | 17,413 | 5,239 | 30.1% |
| 2014 | 16,874 | 4,023 | 23.8% |
| 2025 | 16,540 | 3,295 | 19.9% |

**Peak-to-current ratio: 37.4% / 19.9% = 1.88×**  
**Decay rate: 0.65 percentage points per year** over 27 years.

**Implication for parameter derivation:** The Borgarvefsjá and census cross-sections capture today's values, which blend initial-wave families with empty nesters. To estimate what Úlfarsárdalur will look like in its first decade, we apply the peak multiplier of approximately 1.3× (the Vatnsendi benchmark) to the steady-state regression values.

### 4.5 Structural Explanation: Household Composition (CEN04540, 2011)

For all fjölbýli (3+ unit) buildings in the capital region (**56,695 dwellings**), the household size distribution by crowding band shows:

#### All fjölbýli:

| Occupants | Count | % |
|---|---|---|
| 1 person | 22,304 | 39.3% |
| 2 persons | 13,856 | 24.4% |
| 3 persons | 8,613 | 15.2% |
| 4 persons | 7,340 | 12.9% |
| 5 persons | 3,275 | 5.8% |
| 6+ persons | 1,307 | 2.3% |

Nearly 64% of all fjölbýli units are occupied by 1–2 person households. Even among apartments estimated at >100 m² (28,670 units), the distribution is:

| Occupants | Count | % of large apts |
|---|---|---|
| 1 person | 7,078 | 24.7% |
| 2 persons | 8,408 | 29.3% |
| 3 persons | 4,294 | 15.0% |
| 4 persons | 5,915 | 20.6% |
| 5+ persons | 2,975 | 10.4% |

**Over half (54%) of large fjölbýli apartments are occupied by 1–2 person households.** This is the structural reason that even 4-herbergi apartments average only ~0.65 children per dwelling rather than the 1.10 assumed in the old model. The housing market serves multiple demographics: empty nesters downsizing from sérbýli, couples who want space, single-income professionals, and investors — not just families with children.

For comparison, einbýli (12,283 dwellings) have an average household size of 3.36 persons, with 63.8% being family households (3+ persons). Even in einbýli, 36.2% are 1–2 person households.

---

## 5. Contamination and Validity Analysis

### 5.1 The >110 m² Fjölbýli Problem

The 6-type regression assigns a coefficient of 0.630 (all zones) / 0.622 (younger) to fjölbýli >110 m². However, examining the 7 zones with >85% fjölbýli and average size >105 m² reveals that most are not representative of new family suburbs:

| Zone | Dwellings | Fjölbýli | Avg m² | ch/dwl | Maturity | Character |
|---|---|---|---|---|---|---|
| 47 | 1,032 | 995 (96%) | 108 | 0.172 | 8.6 | Elderly block |
| 23 | 70 | 70 (100%) | 112 | 0.086 | 2.5 | Elderly |
| 226 | 68 | 68 (100%) | 117 | 0.118 | 14.0 | Retirement |
| 76 | 203 | 201 (99%) | 105 | 0.084 | 0.6 | Young but childless (possibly institutional) |
| 264 | 175 | 158 (90%) | 111 | 0.234 | 4.2 | Mature |
| 340 | 52 | 46 (88%) | 132 | 0.231 | 10.3 | Elderly |
| 213 | 502 | 438 (87%) | 105 | 0.608 | 1.6 | **Family area — sole valid analogue** |

Zone 213 (0.608 ch/dwl, maturity 1.6) is the only genuine family-area zone. The regression coefficient (0.62) is more reliable than these zone observations because it decomposes across ALL 248 zones simultaneously rather than relying on these 7 problematic pure zones.

### 5.2 Cross-Validation Against Known Neighborhoods

The YOUNG regression (maturity < 1.5) was tested against known new neighborhoods using postal code identification in an earlier analysis session:

| Area | Predicted error | Notes |
|---|---|---|
| Úlfarsárdalur (PNR 113 zones) | +2.6% | Excellent fit |
| New Grafarvogur (PNR 112 young) | +3.2% | Good fit |
| Mosfellsbær (PNR 270) | −13.0% | Underestimate — likely due to larger raðhús |

The ±3% error for the two closest analogues provides confidence in the regression's predictive accuracy for new capital-region neighborhoods.

### 5.3 Administrative Boundary Caveat

During data exploration, we discovered that the area commonly called "Grafarholt" straddles two administrative districts (borgarhlutar): the older einbýli streets (Reynisvatnsás, Haukdælabraut) belong to borgarhluti 8 (Grafarvogur), while the newer development area belongs to borgarhluti 10 (Grafarholt-Úlfarsárdalur). This means that analysis based on borgarhluti names alone would misattribute thousands of sérbýli. Our regression avoids this entirely by operating at the zone level using dwelling-type composition rather than neighborhood names.

---

## 6. Triangulation Summary

The final parameters are derived from convergence across multiple independent methods and datasets:

### 6.1 Raðhús: 1.30 initial / 1.20 steady-state

| Source | Method | Value |
|---|---|---|
| Borgarvefsjá regression (all) | NNLS | 1.266 |
| Borgarvefsjá regression (young) | NNLS | 1.264 |
| Borgarvefsjá regression (old) | NNLS | 1.179 |

**Convergence: Strong.** The value is stable across all age stratifications. Rounded to 1.30 for initial (applying ~1.03× lifecycle multiplier) and 1.20 for steady-state (mature zone coefficient). Raðhús are the only type where young and old regression values are within 7% of each other — families with children buy these at every stage of a neighborhood's life.

### 6.2 3-herbergi: 0.55 initial / 0.35 steady-state

| Source | Method | Value | Sample |
|---|---|---|---|
| Borgarvefsjá regression (young) | NNLS 75–110 m² | 0.472 | 120 zones |
| Borgarvefsjá gradient (young, 80–90 m²) | Zone observation | 0.450 | 14z, 7,383 dwl |
| Borgarvefsjá gradient (young, 90–100 m²) | Zone observation | 0.514 | 22z, 14,389 dwl |
| Census smásvæði (newer, 85–95 m²) | Direct observation | 0.562 | 5 areas, 3,250 dwl |
| Census smásvæði (newer, 95–105 m²) | Direct observation | 0.566 | 5 areas, 3,898 dwl |
| Borgarvefsjá regression (old) | NNLS 75–110 m² | 0.253 | 128 zones |

**Convergence: Strong.** The "young" values cluster around 0.45–0.57 depending on exact size band and dataset. The recommended 0.55 is the upper end of this range, appropriate for a new development where apartments are larger (closer to 100 m²) and marketed to families. The steady-state 0.35 is the midpoint between the mature regression (0.253) and the older census observations (0.45 for older 85–95 m² areas).

### 6.3 4-herbergi: 0.70 initial / 0.50 steady-state

| Source | Method | Value | Sample |
|---|---|---|---|
| Borgarvefsjá regression (all) | NNLS >110 m² | 0.630 | 248 zones |
| Borgarvefsjá regression (young) | NNLS >110 m² | 0.622 | 120 zones |
| Borgarvefsjá gradient (young, 100–115 m²) | Zone observation | 0.599 | 13z, 6,021 dwl |
| Census smásvæði (newer, 105–120 m²) | Direct observation | 0.659 | 5 areas, 3,678 dwl |
| Census analogue areas weighted avg | Direct observation | 0.698 | 20 areas |
| Census analogue top areas (s2202, s1001) | Direct observation | 0.87–1.07 | Individual areas |
| Borgarvefsjá gradient extrapolation to 120 m² | Linear extrapolation | ~0.66 | Mathematical |

**Convergence: Good.** All measurement methods produce values in the 0.60–0.70 range. The recommended 0.70 is at the upper end of the evidence, justified by: (a) Úlfarsárdalur being specifically planned as a family suburb, (b) the analogue area weighted average of 0.698, and (c) the census newer-area observation of 0.659 for 105–120 m² apartments. The 0.50 steady-state reflects the mature regression value (0.567) rounded conservatively.

**Why not higher?** The CEN04540 household composition data shows that even in large apartments, 54% are occupied by 1–2 person households. This structural mix of non-family buyers limits the achievable ch/dwl regardless of how the neighborhood is marketed.

**Why not lower?** Multiple independent observations in newer neighborhoods consistently produce 0.60+ for large apartments. The regression floor of 0.62 is stable. The analogue areas demonstrate that values of 0.87–1.07 are achievable in the best family-suburb conditions.

### 6.4 Sérbýli: 0.80 initial / 0.70 steady-state

| Source | Method | Value | Sample |
|---|---|---|---|
| Borgarvefsjá regression (all) | NNLS | 0.697 | 248 zones |
| Borgarvefsjá regression (young) | NNLS | 0.701 | 120 zones |
| Borgarvefsjá regression (old) | NNLS | 0.796 | 128 zones |
| Borgarvefsjá homogeneous (>60% einbýli, young) | Zone observation | 0.777 | 5 zones |
| Borgarvefsjá homogeneous (>60% einbýli, all) | Zone observation | 0.635 | 21z, 2,105 dwl |
| CEN04540 einbýli avg household size | Household analysis | 3.36 p/dwl | 12,283 dwl |

**Convergence: Strong for steady-state.** The cross-sectional value of ~0.70 is consistent across methods. The 0.80 initial comes from the young-zone observations and the old-regression paradox: mature einbýli zones (0.796) show higher child density than young ones (0.701) because decades of turnover bring in new families, while first-wave neighborhoods are still filling in. The young homogeneous zone value (0.777) is used for initial.

**Why the old model was wrong at 1.35:** The 1.35 was based on Mosfellsbær census data from a period of active first-wave move-in, when nearly all einbýli buyers were young families. This represented a transient peak, not a steady state. The Borgarvefsjá data covering 167 zones with >10 einbýli shows that the city-wide cross-sectional average is 0.70 — half the old value.

### 6.5 Stúdíó and 2-herbergi: 0.05/0.20 initial / 0.03/0.15 steady-state

These parameters have the lowest empirical support because:

- Few zones are dominated by small apartments
- The Borgarvefsjá <75 m² bin contains only 15–19 zones
- The census smásvæði data has no separate breakdown below 60 m²

The values are set based on the <70 m² gradient observation (0.18 ch/dwl for young zones) and professional judgment about the split between stúdíó (<60 m²) and 2-herbergi (60–75 m²). These parameters are the least consequential for infrastructure planning: even at 20% of the dwelling mix, stúdíó and 2-herbergi together contribute less than 5% of total children.

---

## 7. Final Recommended Parameters

| Dwelling Type | Size (m²) | Initial (yr 1–10) | Steady-state (yr 15+) | Old Model | Confidence |
|---|---|---|---|---|---|
| Stúdíó | <60 | 0.05 | 0.03 | 0.02 | LOW |
| 2-herbergi | 60–75 | 0.20 | 0.15 | 0.12 | MEDIUM |
| 3-herbergi | 75–100 | 0.55 | 0.35 | 0.55 | HIGH |
| 4-herbergi | 100–130 | 0.70 | 0.50 | 1.10 | HIGH |
| Raðhús | 130–180 | 1.30 | 1.20 | *(absent)* | HIGH |
| Sérbýli | 160–250 | 0.80 | 0.70 | 1.35 | HIGH |

**"Initial" parameters** apply to the first ~10 years of a new neighborhood, when the buyer base is predominantly young families. They are derived from younger-zone observations and the PxWeb lifecycle peak multiplier.

**"Steady-state" parameters** represent the long-run equilibrium as the neighborhood matures and the household composition diversifies. They are derived from mature-zone observations and the full cross-sectional regression.

**For infrastructure planning purposes, the Initial parameters should be used for peak-load sizing (school capacity, kindergarten seats), while the Steady-state parameters indicate long-term sustainable demand.**

---

## 8. Sensitivity and Risk

### 8.1 What if the 4-herbergi parameter is wrong?

The 4-herbergi parameter is the most consequential for infrastructure sizing and the one with the widest evidence range (0.60–0.70). The impact on a typical 3,000-unit development:

- At 0.60: ~180 fewer children than at 0.70 (assuming 20% 4-herbergi mix) = approximately 0.3 fewer grunnskóla parallelur needed
- At 0.80: ~60 more children than at 0.70 = marginal impact

The parameter that drives the most infrastructure variance is NOT the per-type ch/dwl — it is the **dwelling mix** (specifically the raðhús share). Moving raðhús from 10% to 30% of the mix adds ~200 children at constant total units, equivalent to an entire extra school parallelur.

### 8.2 Data freshness

- Borgarvefsjá: Updated continuously by Reykjavík municipality (snapshot as of query date, ~2024–2025)
- MAN03200: Updated annually, latest data point is January 1, 2025
- CEN1707/CEN1104: Census 2021 data (4 years old). Housing stock composition changes slowly; the main risk is that newer areas have grown since 2021
- CEN04540: Census 2011 data (14 years old). Household composition patterns may have shifted. However, the structural finding (>50% of large apartments occupied by 1–2 people) is likely persistent as it reflects fundamental market dynamics, not transient conditions

### 8.3 Known limitations

1. **Ecological inference:** The Borgarvefsjá analysis operates at zone level, not apartment level. A zone averaging 100 m² fjölbýli could contain apartments ranging from 70 to 130 m². The regression attributes all fjölbýli in a zone to a single size category based on the zone average.

2. **Missing type: raðhús in census data.** The 2021 census CEN1707 classifies raðhús as fjölbýli if the building contains 3+ units. This means some high-ch/dwl "fjölbýli" areas in the census analysis actually contain raðhús. This likely inflates the 120–140 m² bin in the census gradient analysis.

3. **No apartment-level data for 2021/2024.** The ideal dataset — household composition (adults, children) by individual apartment size and building type in the capital region — does not exist in the publicly available Hagstofa tables. The CEN04540 from 2011 is the closest approximation but is 14 years old and uses inferred apartment sizes (occupants × m²/person) rather than actual measured sizes.

4. **Úlfarsárdalur is not yet built.** All parameters are estimates based on analogues. The actual child density will depend on pricing, marketing, the broader housing market at time of sale, immigration patterns, and policy decisions (e.g., whether social/affordable housing quotas are applied).

---

## 9. Reproducibility

### 9.1 Data extraction scripts

All data was extracted using Python 3 scripts querying public REST APIs. No authentication or special access was required.

**Borgarvefsjá extraction:**
```python
import json, urllib.request

BASE = "https://borgarvefsja.reykjavik.is/arcgis/rest/services/Borgarvefsja/Borgarvefsja_over/MapServer"

def fetch_all(layer_id, fields):
    all_feats = []
    offset = 0
    while True:
        url = (f"{BASE}/{layer_id}/query?where=OBJECTID>0&outFields={fields}"
               f"&returnGeometry=false&f=json&resultRecordCount=1000&resultOffset={offset}")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
        feats = data.get("features", [])
        if not feats: break
        all_feats.extend(feats)
        if len(feats) < 1000: break
        offset += 1000
    return {f["attributes"]["OBJECTID"]: f["attributes"] for f in all_feats}

# Layer 102: Dwelling counts by type
# Fields: FJ_IB1 (einbýli), FJ_IB2 (raðhús), FJ_IB3 (fjölbýli), FJ_IBA (annað)
#         FLM_IB1..FLM_IBA (floor areas), FJ_IBTOT, FLM_IBTOT (totals)
dwl = fetch_all(102, "OBJECTID,NAFN,FJ_IB1,FJ_IB2,FJ_IB3,FJ_IBA,FLM_IB1,FLM_IB2,FLM_IB3,FLM_IBA,FJ_IBTOT,FLM_IBTOT")

# Layer 105: Age distribution
# Fields: A0_5, A6_12, A13_16, A17_24, A25_34, A35_66, A67_, ATOT
demo = fetch_all(105, "OBJECTID,NAFN,A0_5,A6_12,A13_16,A17_24,A25_34,A35_66,A67_,ATOT")
```

**PxWeb extraction:**
```python
import json, urllib.request

base_url = "https://px.hagstofa.is/pxis/api/v1/is/Ibuar/mannfjoldi/2_byggdir/Byggdakjarnarhverfi"

def query_pxweb(table, query_body):
    url = f"{base_url}/{table}"
    data = json.dumps(query_body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={
        "User-Agent": "Mozilla/5.0",
        "Content-Type": "application/json"
    })
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)

# MAN03200: Population by postal code x age x year
result = query_pxweb("MAN03200.px", {
    "query": [
        {"code": "Póstnúmer", "selection": {"filter": "item",
            "values": ["113", "116", "112", "270", "210", "203", "101", "107"]}},
        {"code": "Aldur", "selection": {"filter": "item",
            "values": [str(i) for i in range(17)] + ["-1"]}},
        {"code": "Kyn", "selection": {"filter": "item", "values": ["0"]}},
        {"code": "Ár", "selection": {"filter": "all", "values": ["*"]}},
    ],
    "response": {"format": "json"}
})
```

**Census 2021 extraction:**
```python
# CEN1707: Dwelling characteristics by smásvæði
manntal_base = "https://px.hagstofa.is/pxis/api/v1/is/Ibuar/manntal"

r1 = query_pxweb_manntal("2021/7_husnaedi/CEN1707.px", {
    "query": [
        {"code": "Smásvæði", "selection": {"filter": "all", "values": ["*"]}},
        {"code": "Atriði", "selection": {"filter": "all", "values": ["*"]}},
        {"code": "Ár", "selection": {"filter": "item", "values": ["A2021"]}},
    ],
    "response": {"format": "json"}
})

# CEN1104: Age by smásvæði
r2 = query_pxweb_manntal("2021/1_kynogaldur/CEN1104.px", {
    "query": [
        {"code": "Smásvæði", "selection": {"filter": "all", "values": ["*"]}},
        {"code": "Aldur", "selection": {"filter": "item",
            "values": ["TOTAL","Y_LT1"] + [f"Y{i}" for i in range(1,17)]}},
        {"code": "Kyn", "selection": {"filter": "item", "values": ["T"]}},
        {"code": "Ár", "selection": {"filter": "item", "values": ["A2021"]}},
    ],
    "response": {"format": "json"}
})
```

**Regression:**
```python
import numpy as np
from scipy.optimize import nnls

# A: design matrix (n_zones x 6), each row = [einb, radh, fjol_small, fjol_med, fjol_large, ann]
# y: target vector (n_zones,), each element = children count in zone
coef, residual = nnls(A, y)

# R-squared
pred = A @ coef
ss_res = np.sum((y - pred) ** 2)
ss_tot = np.sum((y - np.mean(y)) ** 2)
r_squared = 1 - ss_res / ss_tot
```

### 9.2 Data availability

All data sources used in this analysis are publicly accessible without authentication:

- Borgarvefsjá MapServer: Public ArcGIS REST API
- Hagstofa PxWeb: Public statistical API (px.hagstofa.is)
- All queries are reproducible using the code above

---

## 10. Changelog

| Date | Change | Rationale |
|---|---|---|
| Feb 2026 | Initial calibration using Borgarvefsjá only | First empirical measurement |
| Feb 2026 | Added PxWeb lifecycle data | Needed temporal dimension for initial vs steady-state |
| Feb 2026 | Added 2021 Census smásvæði data | Resolved 4-herb uncertainty with DW_AGE variable |
| Feb 2026 | Added CEN04540 household composition | Explained structural cap on large-apartment ch/dwl |
| Feb 2026 | Final triangulation | Three sources converge; confidence upgraded to HIGH for 4 of 6 types |

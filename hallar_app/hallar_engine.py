"""
Hallar DSS v2 — Shared engine: constants, apartment types, infrastructure calculator.
Imported by all pages.
"""
import math
import numpy as np

APT_TYPES = {
    # children_eq: calibrated initial (yr 1–10) values.
    # Source: DEMOGRAPHIC_CALIBRATION.md — triangulated from Borgarvefsjá NNLS,
    # Census 2021 smásvæði, PxWeb lifecycle curves, CEN04540 household composition.
    # Steady-state (yr 15+) values: 0.03 / 0.15 / 0.35 / 0.50 / 1.20 / 0.70
    "studio": {"name": "Stúdíó / 1 herb.", "sqm": 50, "residents": 1.20, "children": 0.05},
    "2bed":   {"name": "2 herbergi",        "sqm": 70, "residents": 1.95, "children": 0.20},
    "3bed":   {"name": "3 herbergi",        "sqm": 90, "residents": 2.75, "children": 0.55},
    "4bed":   {"name": "4 herbergi",        "sqm": 115,"residents": 3.35, "children": 0.70},
    "radhus": {"name": "Raðhús",            "sqm": 150,"residents": 3.80, "children": 1.30},
    "serbyli":{"name": "Sérbýli",           "sqm": 160,"residents": 3.55, "children": 0.80},
}

KG_SHARE = 0.350

# ── School size & cost parameters ──
# Source: EFLA 103209-MIN-004-V03 (03.02.2026), Jan 2026 prices, incl. VSK.
# Keldnaland frumkostnaðarmat for 12,500 íbúar / 5,800 íbúðir / 117 ha.
#
# Leikskóli: 10.5 m²/barn, base 1,150–1,310 þ.kr/m², +25% ófyrirséð → 1,440–1,640
# Grunnskóli: 12 m²/nemandi, base 990–1,100 þ.kr/m², +25% ófyrirséð → 1,235–1,390
# Útisvæði GS: 30 m² brúttó/nemandi (land allocation, not costed separately)
# Gatnagerð/veitukerfi: 17% hönnun + 40% ófyrirséð (AACE Class 5)
# Húsnæði: 25% ófyrirséð
# No íþróttahús in Hallar (excluded from GS cost).

KG_SQM_PER_CHILD = 10.5      # m² per barn (EFLA V03)
KG_COST_PER_SQM  = 1_540     # þ.kr/m² (mid 1,230 × 1.25 ófyrirséð)
GS_SQM_PER_CHILD = 12.0      # m² per nemandi (EFLA V03)
GS_COST_PER_SQM  = 1_310     # þ.kr/m² (mid 1,045 × 1.25 ófyrirséð)
GS_OUTDOOR_SQM   = 30.0      # m² útisvæði per nemandi (brúttó, EFLA V03)

# ── EFLA V03 Keldnaland benchmark totals (M ISK, 12,500 íbúar / 5,800 íbúðir) ──
# Cross-reference only — NOT used in calculations. For validating model output.
EFLA_REF = {
    "source": "103209-MIN-004-V03 (03.02.2026)",
    "ibuar": 12_500, "ibudir": 5_800, "hectares": 117,
    "gatnagerd_m": 23_200,          # incl. götulýsing 1,400 M
    "husnaedi_gs_m": 23_000,        # 3 GS, incl. 25% ófyrirséð
    "husnaedi_kg_m": 11_500,        # 5 KG, incl. 25% ófyrirséð
    "husnaedi_ithrottahus_m": 4_300, # 3 íþróttahús (excluded from Hallar)
    "veitumiðlar_m": 11_100,        # 32% of gatnagerð+húsnæði
    "heild_m": 74_500,              # total infrastructure
    "heild_per_ibud_m": 12.84,      # M ISK per íbúð
    "aace_class": 5,                # -20%/+30% to +50% uncertainty
    "ofyrirsed_gatnagerd": 0.40,
    "ofyrirsed_husnaedi": 0.25,
    "honnun_umsjón": 0.17,          # 17% design/supervision (gatnagerð only)
}

# Note on EFLA demographic ratios: they use flat 0.25 GS + 0.125 KG = 0.375
# children/íbúð. We reject this for Hallar — new-build areas have much higher
# child density in family apartments. Our per-type model is more accurate.

SCHOOL_SIZES = {
    "kg": {
        # Deild = 15 börn (Rvk standard). EFLA Keldnaland plan: 8-12 deildir per KG.
        # Average ~143 children (1,500 m² / 10.5 m²/barn). Range 120-180.
        "S": {"label": "Lítill leikskóli",  "children": 60,  "deildir": 4},
        "M": {"label": "Meðal leikskóli",   "children": 120, "deildir": 8},
        "L": {"label": "Stór leikskóli",    "children": 180, "deildir": 12},
    },
    "gs": {
        # Parallelur: bekkir per árgang × 25 nem × 10 árgangar
        "S": {"label": "1-parallelur",  "children": 250, "parallelur": 1},
        "M": {"label": "2-parallelur",  "children": 500, "parallelur": 2},
        "L": {"label": "3-parallelur",  "children": 750, "parallelur": 3},
    },
}

def school_cost(school_type, size_key):
    """Cost in M ISK for a school of given type and size.
    No íþróttahús included — Hallar does not plan for one."""
    sz = SCHOOL_SIZES[school_type][size_key]
    children = sz["children"]
    if school_type == "kg":
        sqm = children * KG_SQM_PER_CHILD
        return round(sqm * KG_COST_PER_SQM / 1000)  # þ.kr → M ISK
    else:  # gs
        sqm = children * GS_SQM_PER_CHILD
        return round(sqm * GS_COST_PER_SQM / 1000)


def school_floor_area(school_type, size_key):
    """Floor area in m² for a school of given type and size."""
    sz = SCHOOL_SIZES[school_type][size_key]
    if school_type == "kg":
        return sz["children"] * KG_SQM_PER_CHILD
    else:
        return sz["children"] * GS_SQM_PER_CHILD


def school_land_area(school_type, size_key):
    """Total land requirement in m² (building footprint + útisvæði).
    GS: 2 hæðir → footprint = floor_area/2, plus 30 m²/nem outdoor.
    KG: 1 hæð → footprint = floor_area, plus ~15 m²/barn outdoor (est.)."""
    sz = SCHOOL_SIZES[school_type][size_key]
    children = sz["children"]
    if school_type == "kg":
        building_footprint = children * KG_SQM_PER_CHILD  # 1-storey
        outdoor = children * 15  # conservative estimate
    else:
        building_footprint = children * GS_SQM_PER_CHILD / 2  # 2-storey
        outdoor = children * GS_OUTDOOR_SQM
    return building_footprint + outdoor


# ═══════════════════════════════════════════════════════════════════
#  SCHOOL PLAN OPTIMIZER
#
#  Enumerates all valid school configurations (continuous sizing
#  snapped to deildir/bekkir), tries all opening orderings,
#  scores on (cost, deficit), returns Pareto front with
#  recommended knee point.
# ═══════════════════════════════════════════════════════════════════

from itertools import combinations_with_replacement, permutations

SCHOOL_CONSTRAINTS = {
    "kg": {
        "min_size": 60,    # 4 deildir (operational minimum)
        "max_size": 180,   # 12 deildir (EFLA Keldnaland max)
        "snap_unit": 15,   # deild = 15 children
        "max_schools": 6,
        "sqm_child": KG_SQM_PER_CHILD,
        "cost_sqm": KG_COST_PER_SQM,
    },
    "gs": {
        "min_size": 200,   # ~8 bekkir (near 1-parallelur)
        "max_size": 750,   # 3-parallelur ceiling
        "snap_unit": 25,   # bekk = 25 children
        "max_schools": 4,
        "sqm_child": GS_SQM_PER_CHILD,
        "cost_sqm": GS_COST_PER_SQM,
    },
}


def school_cost_by_size(school_type, children):
    """Cost in M ISK for a school of arbitrary size."""
    c = SCHOOL_CONSTRAINTS[school_type]
    sqm = children * c["sqm_child"]
    return round(sqm * c["cost_sqm"] / 1000)


def _snap(raw, school_type):
    c = SCHOOL_CONSTRAINTS[school_type]
    clamped = max(c["min_size"], min(c["max_size"], raw))
    return round(clamped / c["snap_unit"]) * c["snap_unit"]


def enumerate_configs(target_cap, school_type, max_overcap_pct=110):
    """All valid ways to partition target capacity into schools.

    Each school is within [min_size, max_size], snapped to snap_unit.
    Total capacity ∈ [target, target × max_overcap_pct/100].

    Returns list of tuples of school sizes (sorted ascending).
    """
    c = SCHOOL_CONSTRAINTS[school_type]
    sizes = list(range(c["min_size"], c["max_size"] + 1, c["snap_unit"]))
    max_cap = target_cap * max_overcap_pct / 100
    max_n = c["max_schools"]

    # Handle edge case: target < min_size → build minimum
    if target_cap < c["min_size"]:
        return [(c["min_size"],)]

    configs = []
    for n in range(1, max_n + 1):
        for combo in combinations_with_replacement(sizes, n):
            total = sum(combo)
            if target_cap <= total <= max_cap:
                configs.append(tuple(combo))

    # If nothing feasible, try relaxing upward (1 school at max)
    if not configs:
        single = min(c["max_size"], max(c["min_size"], _snap(target_cap, school_type)))
        configs.append((single,))

    return configs


def find_timing(sizes_in_order, demand_curve,
                first_util=0.50, fill_pct=0.80, min_overflow_pct=0.20):
    """Given ordered school sizes and demand curve, find opening years.

    first_util: first school opens when demand ≥ this × school_size
    fill_pct: subsequent schools open when demand ≥ this × current_cap
    min_overflow_pct: subsequent schools only open when overflow demand
        (demand - current_cap) ≥ this × new_school_size

    Returns list of 0-indexed year for each school.
    """
    n_years = len(demand_curve)
    placed_years = []
    current_cap = 0

    for i, size in enumerate(sizes_in_order):
        open_yr = n_years - 1  # fallback: open at end

        if i == 0:
            threshold = size * first_util
            for yr in range(n_years):
                if demand_curve[yr] >= threshold:
                    open_yr = yr
                    break
        else:
            # Current schools must be nearly full AND overflow must
            # justify the new school (at least min_overflow_pct utilized)
            cap_threshold = current_cap * fill_pct
            overflow_min = size * min_overflow_pct
            for yr in range(n_years):
                if (demand_curve[yr] >= cap_threshold and
                        demand_curve[yr] - current_cap >= overflow_min):
                    open_yr = yr
                    break

        placed_years.append(open_yr)
        current_cap += size

    return placed_years


def refine_timing(sizes, heuristic_years, demand_curve, school_type,
                  search_radius=3, horizon=None, net_discount=0.0,
                  fixed_annual_ops=0):
    """Local search around heuristic timing to find Pareto-improving timings.
    """
    n = len(sizes)
    n_years = len(demand_curve)

    best_deficit = float('inf')
    best_npv = float('inf')
    best_years = list(heuristic_years)

    # Score heuristic first
    heur_score = score_plan(sizes, heuristic_years, demand_curve,
                            school_type, horizon, net_discount,
                            fixed_annual_ops)
    best_deficit = heur_score["deficit"]
    best_npv = heur_score["cost_npv"]

    shifts = range(-search_radius, search_radius + 1)
    for deltas in _product_iter(shifts, n):
        candidate = [max(0, min(n_years - 1, heuristic_years[i] + deltas[i]))
                     for i in range(n)]
        # Schools must open in non-decreasing order
        if any(candidate[i] > candidate[i + 1] for i in range(n - 1)):
            continue

        # Utilization gate: demand / cumulative capacity at each opening
        min_util = effective_min_util(net_discount)
        cum_cap = 0
        util_ok = True
        for sz, yr in zip(sizes, candidate):
            cum_cap += sz
            if yr < n_years and cum_cap > 0:
                util = demand_curve[yr] / cum_cap
                if util < min_util:
                    util_ok = False
                    break
        if not util_ok:
            continue

        p = score_plan(sizes, candidate, demand_curve, school_type,
                       horizon, net_discount, fixed_annual_ops)
        # Accept if: strictly less deficit, OR same deficit with lower NPV
        if (p["deficit"] < best_deficit or
                (p["deficit"] == best_deficit and p["cost_npv"] < best_npv)):
            best_deficit = p["deficit"]
            best_npv = p["cost_npv"]
            best_years = candidate[:]

    return best_years


def _product_iter(values, n):
    """itertools.product replacement to avoid import at module level."""
    if n == 0:
        yield ()
        return
    for v in values:
        for rest in _product_iter(values, n - 1):
            yield (v,) + rest


def score_plan(sizes, years, demand_curve, school_type, horizon=None,
               net_discount=0.0, fixed_annual_ops=0):
    """Score a school plan on cost (nominal + NPV) and deficit.

    Args:
        sizes: list of school sizes (children)
        years: list of 0-indexed opening years
        demand_curve: yearly demand array
        school_type: 'kg' or 'gs'
        horizon: score up to this year (default: full curve)
        net_discount: effective annual discount rate net of construction
            cost escalation. 0.0 = escalation equals discount rate.
        fixed_annual_ops: annual fixed operational overhead per school
            (M ISK/yr). Capitalized over OPS_HORIZON years and added
            per school. Penalizes plans with more schools.

    Returns dict with cost (nominal), cost_npv, deficit_child_years,
    schools list, capacity curve.
    """
    if horizon is None:
        horizon = len(demand_curve)
    n = min(horizon, len(demand_curve))

    # Build capacity curve
    cap = [0] * n
    for sz, yr in zip(sizes, years):
        for t in range(min(yr, n), n):
            cap[t] += sz

    # Construction cost
    build_cost = sum(school_cost_by_size(school_type, sz) for sz in sizes)
    build_npv = sum(school_cost_by_size(school_type, sz)
                    / (1 + net_discount) ** yr if net_discount != 0.0
                    else school_cost_by_size(school_type, sz)
                    for sz, yr in zip(sizes, years))

    # Operational overhead: fixed annual cost × OPS_HORIZON per school
    ops_per_school = fixed_annual_ops * OPS_HORIZON
    total_ops = len(sizes) * ops_per_school

    cost = build_cost + total_ops
    cost_npv = build_npv + total_ops  # Neutral: ops escalation = discount rate

    deficit = sum(max(0, demand_curve[t] - cap[t]) for t in range(n))
    overcap = sum(max(0, cap[t] - demand_curve[t]) for t in range(n))

    # Utilization at opening for each school
    util_at_open = []
    for sz, yr in zip(sizes, years):
        if yr < n:
            util_at_open.append(demand_curve[yr] / cap[yr] if cap[yr] > 0 else 0)
        else:
            util_at_open.append(0)

    schools = [
        {"year": yr + 1, "size": sz,  # 1-indexed year for display
         "cost_m": school_cost_by_size(school_type, sz),
         "cost_npv_m": round(school_cost_by_size(school_type, sz)
                             / (1 + net_discount) ** yr) if net_discount != 0.0
                       else school_cost_by_size(school_type, sz),
         "ops_m": ops_per_school,
         "util_at_open": u}
        for sz, yr, u in zip(sizes, years, util_at_open)
    ]

    return dict(
        cost=cost, cost_npv=cost_npv, deficit=deficit, overcap=overcap,
        build_cost=build_cost, ops_cost=total_ops,
        schools=schools, capacity=cap,
        total_cap=sum(sizes), n_schools=len(sizes),
        min_opening_util=min(util_at_open) if util_at_open else 1.0,
    )


def _pareto_2d(points):
    """Indices of Pareto-optimal points in (cost, deficit) space.
    Lower is better on both axes."""
    n = len(points)
    is_pareto = [True] * n
    for i in range(n):
        if not is_pareto[i]:
            continue
        for j in range(n):
            if i == j or not is_pareto[j]:
                continue
            if (points[j][0] <= points[i][0] and points[j][1] <= points[i][1]
                    and (points[j][0] < points[i][0] or points[j][1] < points[i][1])):
                is_pareto[i] = False
                break
    return [i for i in range(n) if is_pareto[i]]


def _knee_point(plans, pareto_idx):
    """Pick the knee of the Pareto front (max distance from endpoints line).
    Operates in (cost_npv, deficit) space."""
    if len(pareto_idx) <= 1:
        return pareto_idx[0] if pareto_idx else 0

    pts = sorted(pareto_idx, key=lambda i: plans[i]["cost_npv"])
    costs = [plans[i]["cost_npv"] for i in pts]
    defs = [plans[i]["deficit"] for i in pts]

    c_range = max(costs) - min(costs) if max(costs) > min(costs) else 1
    d_range = max(defs) - min(defs) if max(defs) > min(defs) else 1
    cn = [(c - min(costs)) / c_range for c in costs]
    dn = [(d - min(defs)) / d_range for d in defs]

    x0, y0 = cn[0], dn[0]
    x1, y1 = cn[-1], dn[-1]
    line_len = math.sqrt((x1 - x0)**2 + (y1 - y0)**2)
    if line_len < 1e-10:
        return pts[0]

    best_dist, best = -1, 0
    for k in range(len(pts)):
        dist = abs((y1 - y0)*cn[k] - (x1 - x0)*dn[k] + x1*y0 - y1*x0) / line_len
        if dist > best_dist:
            best_dist = dist
            best = k
    return pts[best]


def optimize_one_type(demand_curve, peak_demand, school_type,
                      obligation_pct, max_overcap_pct=110, horizon=None,
                      net_discount=0.0, fixed_annual_ops=0):
    """Optimize school plan for one type (KG or GS).

    Two-pass approach:
      1. Heuristic pass: find_timing for all config permutations → Pareto front
      2. Refinement pass: refine_timing on Pareto-optimal plans only

    obligation_pct is applied to PEAK demand (not equilibrium).
    net_discount: effective discount rate net of construction cost escalation.
    fixed_annual_ops: annual fixed overhead per school (M ISK/yr).

    Returns dict with recommended plan, all plans, Pareto indices.
    """
    target = peak_demand * obligation_pct / 100
    configs = enumerate_configs(target, school_type, max_overcap_pct)

    # ── Pass 1: heuristic timing for all configs ──
    all_plans = []
    plan_meta = []  # (sizes, years) for refinement
    for config in configs:
        # Try all orderings for ≤6 schools (KG max=6, GS max=4)
        if len(config) <= 6:
            orderings = set(permutations(config))
        else:
            orderings = {tuple(sorted(config)), tuple(sorted(config, reverse=True))}

        for order in orderings:
            heur_years = find_timing(list(order), demand_curve)
            plan = score_plan(list(order), heur_years, demand_curve,
                              school_type, horizon, net_discount,
                              fixed_annual_ops)
            all_plans.append(plan)
            plan_meta.append((list(order), heur_years))

    if not all_plans:
        return {"recommended": None, "all": [], "pareto_idx": []}

    # Filter out plans with absurdly low utilization at opening
    min_util = effective_min_util(net_discount)
    filtered_idx = [i for i, p in enumerate(all_plans)
                    if p["min_opening_util"] >= min_util]
    if not filtered_idx:
        filtered_idx = list(range(len(all_plans)))
    all_plans_f = [all_plans[i] for i in filtered_idx]
    plan_meta_f = [plan_meta[i] for i in filtered_idx]

    # De-duplicate: same (cost_npv, deficit) → keep first
    seen = set()
    unique_idx = []
    for i, p in enumerate(all_plans_f):
        key = (round(p["cost_npv"]), round(p["deficit"], 1))
        if key not in seen:
            seen.add(key)
            unique_idx.append(i)
    all_plans_dedup = [all_plans_f[i] for i in unique_idx]
    meta_dedup = [plan_meta_f[i] for i in unique_idx]

    points = [(p["cost_npv"], p["deficit"]) for p in all_plans_dedup]
    pareto_idx = _pareto_2d(points)
    if not pareto_idx:
        pareto_idx = [0]

    # ── Pass 2: refine timing on Pareto-optimal plans only ──
    refined_any = False
    for pi in pareto_idx:
        sizes, heur_years = meta_dedup[pi]
        radius = 2 if len(sizes) >= 5 else 3
        refined_years = refine_timing(sizes, heur_years, demand_curve,
                                      school_type, search_radius=radius,
                                      horizon=horizon, net_discount=net_discount,
                                      fixed_annual_ops=fixed_annual_ops)
        if refined_years != heur_years:
            refined_plan = score_plan(sizes, refined_years, demand_curve,
                                      school_type, horizon, net_discount,
                                      fixed_annual_ops)
            all_plans_dedup[pi] = refined_plan
            refined_any = True

    # Recompute Pareto if any plan improved
    if refined_any:
        points = [(p["cost_npv"], p["deficit"]) for p in all_plans_dedup]
        pareto_idx = _pareto_2d(points)
        if not pareto_idx:
            pareto_idx = [0]

    knee = _knee_point(all_plans_dedup, pareto_idx)
    return {
        "recommended": all_plans_dedup[knee],
        "all": all_plans_dedup,
        "pareto_idx": pareto_idx,
        "knee_idx": knee,
    }


def optimize_school_plan(cohort, eq, obligation_pct, max_overcap_pct=110,
                         kg_obl=None, gs_obl=None, net_discount=0.0,
                         fixed_ops_per_school=0):
    """Full school plan optimizer for both KG and GS.

    Args:
        cohort: output from run_cohort_model (with kg_demand, gs_demand)
        eq: dict with kg_peak, gs_peak (and other equilibrium stats)
        obligation_pct: default % of PEAK demand (used if kg_obl/gs_obl not set)
        max_overcap_pct: max total capacity as % of target (default 110)
        kg_obl: optional separate obligation % for KG
        gs_obl: optional separate obligation % for GS
        net_discount: effective discount rate net of construction cost
            escalation. 0.0 = neutral (NPV = nominal).
        fixed_ops_per_school: annual fixed overhead per school (M ISK/yr),
            applied equally to KG and GS.

    Returns dict with kg and gs results, combined stats.
    """
    horizon = len(cohort["kg_demand"])
    _kg_obl = kg_obl if kg_obl is not None else obligation_pct
    _gs_obl = gs_obl if gs_obl is not None else obligation_pct

    kg_result = optimize_one_type(
        cohort["kg_demand"], eq["kg_peak"], "kg",
        _kg_obl, max_overcap_pct, horizon, net_discount, fixed_ops_per_school)
    gs_result = optimize_one_type(
        cohort["gs_demand"], eq["gs_peak"], "gs",
        _gs_obl, max_overcap_pct, horizon, net_discount, fixed_ops_per_school)

    kg_rec = kg_result["recommended"]
    gs_rec = gs_result["recommended"]

    total_cost = (kg_rec["cost"] if kg_rec else 0) + (gs_rec["cost"] if gs_rec else 0)
    total_cost_npv = (kg_rec["cost_npv"] if kg_rec else 0) + (gs_rec["cost_npv"] if gs_rec else 0)
    total_deficit = (kg_rec["deficit"] if kg_rec else 0) + (gs_rec["deficit"] if gs_rec else 0)
    total_build = ((kg_rec["build_cost"] if kg_rec else 0) +
                   (gs_rec["build_cost"] if gs_rec else 0))
    total_ops = ((kg_rec["ops_cost"] if kg_rec else 0) +
                 (gs_rec["ops_cost"] if gs_rec else 0))

    return {
        "kg": kg_result,
        "gs": gs_result,
        "total_cost": total_cost,
        "total_cost_npv": total_cost_npv,
        "total_deficit": total_deficit,
        "total_build": total_build,
        "total_ops": total_ops,
        "obligation_pct": obligation_pct,
    }


# ── Backward compatibility ──
# Existing pages reference these; map to medium sizes
KG_CAP   = SCHOOL_SIZES["kg"]["M"]["children"]  # 120
PS_CAP   = SCHOOL_SIZES["gs"]["M"]["children"]   # 500

MIX_PRESETS = {
    "Þéttbýli": {
        "desc": "Þétt fjölbýli — Borgarlínu-svæði, ~0.38 börn/íbúð, 83 m²",
        "mix": {"studio": 30, "2bed": 34, "3bed": 14, "4bed": 5, "radhus": 9, "serbyli": 8},
    },
    "Blandað hverfi": {
        "desc": "Jafnvægi allra tegunda — ~0.55 börn/íbúð, 101 m²",
        "mix": {"studio": 15, "2bed": 25, "3bed": 20, "4bed": 10, "radhus": 15, "serbyli": 15},
    },
    "Úlfarsárdalur": {
        "desc": "Byggður hluti Úlfarsárdals — 24% sérbýli, 16% raðhús, ~0.68 börn/íbúð, 115 m²",
        "mix": {"studio": 5, "2bed": 15, "3bed": 25, "4bed": 15, "radhus": 16, "serbyli": 24},
    },
    "Fjölskylduhverfi": {
        "desc": "Enn fjölskylduþyngra en núverandi Úlfarsárdalur — ~0.79 börn/íbúð, 125 m²",
        "mix": {"studio": 2, "2bed": 8, "3bed": 20, "4bed": 20, "radhus": 25, "serbyli": 25},
    },
}

MIX_DEFAULTS = {"studio": 20, "2bed": 30, "3bed": 25, "4bed": 10, "radhus": 10, "serbyli": 5}

# ── Legacy cost constants (use school_cost() for size-specific) ──
KG_COST = school_cost("kg", "M")   # ~1,940 M for 120-child KG
PS_COST = school_cost("gs", "M")   # ~7,860 M for 500-child GS (no íþróttahús)
OS_COST = 3000                     # M ISK — other shared infra (roads, utilities, public space)
# Gatnagerðargjöld — Regulation 191/2025 (Sept 2025 index = 125.8)
# A-gjald + B-gjald (viðbótargjald = same amount) = 2× base rate
GATN_FJOLBYLI  = 62_500   # kr/m² — multi-family housing (2 × 31,250)
GATN_SERBYLI   = 93_748   # kr/m² — all other residential (2 × 46,874)
GATN_ATVINNUH  = 81_248   # kr/m² — commercial / other (2 × 40,624)
SNS     = 0.63
COM_SHARE = 0.15
BRC     = 50000
DISCOUNT_RATE = 0.035  # Real discount rate for NPV (Icelandic municipal cost of capital)
MIN_UTIL_AT_OPEN = 0.50  # Base minimum utilization at neutral escalation
MIN_UTIL_FLOOR = 0.25   # Absolute floor even at extreme escalation
OPS_HORIZON = 30         # Years of operational cost to capitalize
LEAD_TIME = {"kg": 1.5, "gs": 2.5}  # Years from decision to doors open


def effective_min_util(net_discount):
    """Minimum utilization threshold responsive to cost escalation.

    At neutral (net_discount=0): 50% — schools open when half full.
    As net_discount goes negative (sooner is cheaper): floor drops
    linearly toward 25%, reaching it at net_discount = -0.05.
    As net_discount goes positive (later is cheaper): stays at 50%.
    """
    if net_discount >= 0:
        return MIN_UTIL_AT_OPEN
    # Linear interpolation: 0 → 50%, -0.05 → 25%
    t = min(1.0, abs(net_discount) / 0.05)
    return MIN_UTIL_AT_OPEN - t * (MIN_UTIL_AT_OPEN - MIN_UTIL_FLOOR)

SHARED_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:ital,wght@0,400;0,500;0,600;0,700&display=swap');

    /* ── Global ── */
    html, body, [data-testid="stAppViewContainer"],
    section[data-testid="stMain"], [data-testid="stHeader"] {
        background: #fafbfc !important; }
    section[data-testid="stMain"] .block-container {
        background: #fafbfc !important; }
    * { font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif !important; }

    /* ── Sidebar: light, professional ── */
    [data-testid="stSidebar"] {
        background: #f0f2f5 !important;
        border-right: 1px solid #e2e5ea !important; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] span { color: #3d4654 !important; }
    [data-testid="stSidebar"] .stSlider label { font-size: 0.82rem !important; color: #4a5568 !important; }

    /* ── Main text ── */
    section[data-testid="stMain"] [data-testid="stMarkdownContainer"],
    section[data-testid="stMain"] [data-testid="stMarkdownContainer"] *,
    section[data-testid="stMain"] label,
    section[data-testid="stMain"] p,
    section[data-testid="stMain"] span,
    section[data-testid="stMain"] h1,
    section[data-testid="stMain"] h2,
    section[data-testid="stMain"] h3 { color: #1a202c !important; }

    /* ── Buttons: main area ── */
    section[data-testid="stMain"] button[kind="secondary"],
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] {
        background: #ffffff !important;
        color: #1a202c !important;
        border: 1px solid #e2e5ea !important;
        border-radius: 8px !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04) !important;
        transition: all 0.15s ease !important;
        font-weight: 500 !important; }
    section[data-testid="stMain"] button[kind="secondary"]:hover,
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"]:hover {
        background: #f7f8fa !important;
        border-color: #3b82f6 !important;
        box-shadow: 0 2px 8px rgba(59,130,246,0.12) !important; }
    section[data-testid="stMain"] button[kind="secondary"] p,
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] p,
    section[data-testid="stMain"] button[kind="secondary"] span,
    section[data-testid="stMain"] button[data-testid="stBaseButton-secondary"] span {
        color: #1a202c !important; }

    /* ── Dialog ── */
    [data-testid="stModal"] > div > div,
    [data-testid="stModal"] [data-testid="stModalBody"] { background: #ffffff !important; }
    [data-testid="stModal"] [data-testid="stMarkdownContainer"] *,
    [data-testid="stModal"] label,
    [data-testid="stModal"] p,
    [data-testid="stModal"] span { color: #1a202c !important; }

    /* ── Alert ── */
    section[data-testid="stMain"] [data-testid="stAlert"] {
        background: #f7f8fa !important; color: #1a202c !important; }

    /* ── Layout ── */
    .block-container { padding-top: 1rem !important; padding-bottom: 0 !important; max-width: 1400px; }
    [data-testid="stVerticalBlock"] > div { gap: 0.25rem !important; }
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div { gap: 0.1rem !important; }
    #MainMenu, footer, header { visibility: hidden; }
    [data-testid="stAlert"] { padding: 4px 12px !important; margin: 0 !important; }

    /* ═══ Custom component classes ═══ */

    .page-title {
        font-size: 1.6rem; font-weight: 700; color: #1a202c;
        letter-spacing: -0.02em; margin: 0 0 2px 0; }

    .nav-active {
        text-align: center; padding: 10px 0 8px;
        border-bottom: 3px solid #3b82f6;
        font-weight: 600; font-size: 0.88rem; color: #1a202c;
        letter-spacing: 0.01em; }

    .intro-card {
        background: #ffffff; border: 1px solid #e8ebef;
        border-radius: 10px; padding: 16px 20px; margin: 8px 0 12px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        color: #3d4654; font-size: 0.92rem; line-height: 1.55; }
    .intro-card strong { color: #1a202c; }

    .preset-label {
        font-size: 0.85rem; font-weight: 500; color: #6b7280;
        text-transform: uppercase; letter-spacing: 0.05em;
        margin: 4px 0 6px; }

    .results-hero {
        background: #1e3a5f;
        border-radius: 10px; padding: 14px 22px; margin: 8px 0;
        box-shadow: 0 4px 12px rgba(30,58,95,0.18);
        display: flex; align-items: baseline; flex-wrap: wrap; gap: 6px 4px;
        color: #ffffff !important; }
    .results-hero span,
    .results-hero .big-num,
    .results-hero .detail,
    .results-hero .school-count { color: #ffffff !important; }
    div.results-hero span.big-num {
        font-size: 1.6rem; font-weight: 700; color: #ffffff !important; }
    div.results-hero span.detail { font-size: 0.9rem; color: #ffffff !important; }
    div.results-hero span.school-count {
        font-weight: 600; font-size: 0.88rem; color: #ffffff !important;
        background: rgba(255,255,255,0.2); border-radius: 5px;
        padding: 2px 10px; margin-left: 4px; }
    div.results-hero span.caveat {
        font-size: 0.78rem; color: #cbd5e1 !important; font-style: italic;
        width: 100%; margin-top: 2px; }

    .chart-info {
        background: #ffffff; border: 1px solid #e8ebef; border-radius: 8px;
        padding: 10px 16px; margin-bottom: 6px; color: #5a6577;
        font-size: 0.84rem; line-height: 1.5;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03); }
    .chart-info * { color: #5a6577 !important; }
    .chart-info strong { color: #3d4654 !important; }

    .ref-card {
        background: #ffffff; border: 1px solid #e8ebef; border-radius: 8px;
        padding: 8px 16px; margin-top: 6px; font-size: 0.82rem; color: #6b7280;
        line-height: 1.5; box-shadow: 0 1px 2px rgba(0,0,0,0.03); }
    .ref-card * { color: #6b7280 !important; }
    .ref-card strong { color: #4a5568 !important; }

    .insight-card {
        background: #f0f7ff; border: 1px solid #d0e3ff; border-radius: 8px;
        padding: 12px 16px; margin: 6px 0; color: #1e3a5f; font-size: 0.88rem; }
    .insight-card * { color: #1e3a5f !important; }

    .section-divider { border-top: 1px solid #e8ebef; margin: 12px 0; }

    .footer-note {
        font-size: 0.8rem; color: #94a3b8; margin-top: 4px; }
    .footer-note * { color: #94a3b8 !important; }

    .landing-hero {
        background: #ffffff; border: 1px solid #e8ebef; border-radius: 12px;
        padding: 24px 28px; margin: 16px 0 20px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04); }

    .step-card {
        background: #ffffff; border: 1px solid #e8ebef; border-radius: 10px;
        padding: 20px; height: 100%;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
    .step-num {
        display: inline-block; width: 28px; height: 28px; line-height: 28px;
        text-align: center; border-radius: 50%;
        background: #1e3a5f; color: #ffffff; font-weight: 700;
        font-size: 0.85rem; margin-bottom: 8px; }
    .step-title {
        font-size: 1.05rem; font-weight: 600; color: #1a202c;
        margin-bottom: 6px; }
    .step-body {
        font-size: 0.84rem; color: #5a6577; line-height: 1.5; }

    .landing-note {
        font-size: 0.78rem; color: #94a3b8; text-align: center;
        margin-top: 12px; }
</style>
"""


def compute_weighted(shares):
    total = sum(shares.values())
    if total == 0:
        return 80, 0.4, 2.3
    avg_sqm = sum(shares[t] / total * APT_TYPES[t]["sqm"] for t in shares)
    ch = sum(shares[t] / total * APT_TYPES[t]["children"] for t in shares)
    res = sum(shares[t] / total * APT_TYPES[t]["residents"] for t in shares)
    return avg_sqm, ch, res


def _optimal_school_combo(school_type, n_children):
    """Find cheapest combination of S/M/L schools covering n_children.

    Returns dict with keys 'combo' ({S:n, M:n, L:n}), 'cost', 'count',
    'capacity', 'label'.
    """
    sizes = SCHOOL_SIZES[school_type]
    caps = [(s, sizes[s]["children"], school_cost(school_type, s)) for s in ["S", "M", "L"]]

    if n_children <= 0:
        return {"combo": {"S": 0, "M": 0, "L": 0}, "cost": 0, "count": 0,
                "capacity": 0, "label": "—"}

    max_each = 8
    best = None
    best_cost = float('inf')

    for n_s in range(max_each + 1):
        for n_m in range(max_each + 1):
            for n_l in range(max_each + 1):
                if n_s + n_m + n_l == 0:
                    continue
                total_cap = n_s * caps[0][1] + n_m * caps[1][1] + n_l * caps[2][1]
                if total_cap < n_children:
                    continue
                total_cost = n_s * caps[0][2] + n_m * caps[1][2] + n_l * caps[2][2]
                if total_cost < best_cost:
                    best_cost = total_cost
                    best = {"S": n_s, "M": n_m, "L": n_l}
                    best_cap = total_cap

    parts = []
    for sz in ["S", "M", "L"]:
        if best[sz] > 0:
            parts.append(f"{best[sz]}×{sizes[sz]['label']}")
    label = " + ".join(parts) if parts else "—"

    return {"combo": best, "cost": best_cost, "count": sum(best.values()),
            "capacity": best_cap, "label": label}


def compute_infra(n_apts, ch_per_apt, kg_share=KG_SHARE):
    total_ch = n_apts * ch_per_apt
    lk_kids = total_ch * kg_share
    gs_kids = total_ch * (1 - kg_share)

    kg = _optimal_school_combo("kg", lk_kids)
    gs = _optimal_school_combo("gs", gs_kids)

    infra = kg["cost"] + gs["cost"]
    front = school_cost("kg", "M") + school_cost("gs", "S")
    return kg["count"], gs["count"], infra, front


def calc_full(area, nyt, mx, brr, kg_share=KG_SHARE):
    sqm, ch, res = compute_weighted(mx)
    fl = area * SNS * nyt * 10_000
    na = int(fl / sqm) if sqm > 0 else 0
    nk, np_, inf, front = compute_infra(na, ch, kg_share)
    # BR is charged on granted floor area (building rights allocation),
    # not on apartment count. fl × brr is the correct model.
    br_r = fl * brr / 1e6
    br_c = area * COM_SHARE * 10_000 * BRC / 1e6
    br_t = br_r + br_c
    g = br_t - inf
    abv = sqm * brr / 1e6
    sur = g / abv if abv > 0 else 0
    return dict(
        sqm=sqm, ch=ch, res=res, floor=fl, apts=na,
        nk=nk, np_=np_, infra=inf, front=front,
        br_res=br_r, br_com=br_c, br_total=br_t,
        gap=g, abv=abv, surplus=sur, feasible=g >= 0,
        total_ch=na * ch, total_res=na * res,
    )


def infra_key(n_kg, n_ps):
    return f"{n_kg} leikskólar + {n_ps} grunnskóli" if n_ps == 1 \
        else f"{n_kg} leikskólar + {n_ps} grunnskólar"


# ═══════════════════════════════════════════════════════════════════
#  PHASE FINANCIAL TABLE
#
#  Framing: building rights are the PAYMENT MECHANISM.
#  Each phase, the municipality gives developers building rights
#  in exchange for building infrastructure. The question is:
#  how much BR is consumed by infrastructure, and how much remains?
# ═══════════════════════════════════════════════════════════════════

def calc_phase_table(r, brr, area, phase_pcts, phase_years,
                     kg_open_years, ps_open_years):
    """Per-phase financial breakdown.

    Key outputs per phase:
      - br_total:     total building rights generated by this phase
      - infra_cost:   infrastructure to be built (schools only)
      - br_for_infra: BR given to developer to pay for infrastructure
      - br_remaining: BR the municipality keeps (= br_total - infra_cost)
    """
    n_phases = len(phase_pcts)
    total_apts = r["apts"]
    # Commercial BR distributed proportionally across phases
    br_com_total = area * COM_SHARE * 10_000 * BRC / 1e6

    # Largest-remainder allocation (no rounding loss)
    raw = [total_apts * pct / 100 for pct in phase_pcts]
    floored = [int(x) for x in raw]
    remainder = total_apts - sum(floored)
    fracs = [(raw[i] - floored[i], i) for i in range(n_phases)]
    fracs.sort(reverse=True)
    for k in range(remainder):
        floored[fracs[k][1]] += 1
    phase_apts = floored

    results = []
    cum_apts = 0
    cum_infra = 0.0
    cum_br = 0.0

    for i, pct in enumerate(phase_pcts):
        added = phase_apts[i]
        cum_apts += added

        yr_start = sum(phase_years[:i]) + 1
        yr_end = sum(phase_years[:i + 1])

        # ── Schools built in this phase ──
        nk_prev = sum(1 for y in kg_open_years if y < yr_start)
        np_prev = sum(1 for y in ps_open_years if y < yr_start)
        nk_end = sum(1 for y in kg_open_years if y <= yr_end)
        np_end = sum(1 for y in ps_open_years if y <= yr_end)
        new_kg = nk_end - nk_prev
        new_ps = np_end - np_prev

        # ── Infrastructure cost this phase ──
        school_cost = new_kg * KG_COST + new_ps * PS_COST
        infra_cost = school_cost

        # ── Building rights generated this phase ──
        br_residential = added * r["sqm"] * brr / 1e6
        br_commercial = br_com_total * pct / 100
        br_total = br_residential + br_commercial

        # ── What's left after paying for infrastructure ──
        br_for_infra = infra_cost  # BR handed to developer
        br_remaining = br_total - br_for_infra

        cum_infra += infra_cost
        cum_br += br_total

        results.append({
            "phase": i + 1, "pct": pct, "added": added,
            "cum_apts": cum_apts,
            "nk_end": nk_end, "np_end": np_end,
            "new_kg": new_kg, "new_ps": new_ps,
            "school_cost": school_cost,
            "infra_cost": infra_cost,
            "br_total": br_total,
            "br_for_infra": br_for_infra,
            "br_remaining": br_remaining,
            "cum_infra": cum_infra,
            "cum_br": cum_br,
            "cum_remaining": cum_br - cum_infra,
            "yr_start": yr_start, "yr_end": yr_end,
        })

    return results


def render_nav(current_page: str):
    """Render horizontal page navigation."""
    import streamlit as st
    pages = [
        ("forsendur", "Forsendur", "pages/forsendur.py"),
        ("aaetlun",   "Áfangaskipting", "pages/aaetlun.py"),
        ("fjargreining", "Fjárhagsgreining", "pages/samningsgerd.py"),
        ("ardsemi",   "Arðsemisgreining", "pages/ardsemisgreining.py"),
        ("adili",     "Aðilagreining", "pages/adilagreining.py"),
        ("prof",      "Næmnigreining", "pages/prof.py"),
    ]
    cols = st.columns(len(pages))
    for col, (pid, label, path) in zip(cols, pages):
        if pid == current_page:
            col.markdown(f'<div class="nav-active">{label}</div>',
                         unsafe_allow_html=True)
        else:
            if col.button(label, key=f"nav_{pid}", use_container_width=True):
                st.switch_page(path)


# ═══════════════════════════════════════════════════════════════════
#  SCHOOL SIZING OPTIMIZER
#  Multi-objective optimization: Pareto frontier + TOPSIS ranking.
#
#  Three objectives:
#    O1 — Lifetime cost (construction + 30yr operations). MINIMIZE.
#    O2 — Phasing flexibility (more schools = more build steps). MAXIMIZE.
#    O3 — Educational quality (size–quality curve per type). MAXIMIZE.
#
#  Pipeline: enumerate feasible combos → score → Pareto filter → TOPSIS.
# ═══════════════════════════════════════════════════════════════════

# ── Annual operating cost per school (M ISK / year) ──
# Fixed overhead only: administration, kitchen, maintenance, utilities.
# Teacher salaries scale with child count (identical across combos)
# and are therefore excluded — they don't affect the comparison.
#
# Sources: Reykjavík municipal budget, comparable schools.
# KG S (80): 1 skólastjóri, small kitchen, 840 m² maintenance
# KG M (120): 1 skólastjóri + 1 aðstoðar, full kitchen, 1,260 m²
# KG L (160): 1 skólastjóri + 1.5 aðstoðar, full kitchen, 1,680 m²
# GS S (250): 1 skólastjóri + 1 aðstoðar, full kitchen, 3,000 m²
# GS M (500): 1 skólastjóri + 2 aðstoðar, full kitchen, 6,000 m²
# GS L (750): 1 skólastjóri + 3 aðstoðar, large kitchen, 9,000 m²
ANNUAL_OPS = {
    "kg": {"S": 40, "M": 55, "L": 66},
    "gs": {"S": 65, "M": 92, "L": 115},
}

OPS_HORIZON = 30      # years of operation for lifetime cost
OPS_DISCOUNT = 0.03   # real discount rate for NPV

# ── Educational quality scores (0–1) ──
# KG: smaller is better. Personal environment, skólastjóri knows
#     every child and family. Nordic research supports this.
# GS: inverted-U. Very small (1-parallelur) lacks breadth — fewer
#     specialist teachers, limited extracurriculars, small peer pool.
#     Very large (3-parallelur, 750) becomes impersonal. Sweet spot
#     is ~400-550 (2-parallelur), matching Dalskóli at 487.
QUALITY_SCORES = {
    "kg": {"S": 1.00, "M": 0.85, "L": 0.70},
    "gs": {"S": 0.75, "M": 1.00, "L": 0.80},
}


def _ops_npv(school_type, size_key):
    """30-year NPV of fixed operating cost for one school (M ISK)."""
    annual = ANNUAL_OPS[school_type][size_key]
    factor = sum(1 / (1 + OPS_DISCOUNT) ** t for t in range(OPS_HORIZON))
    return annual * factor


def enumerate_school_combos(demand, school_type,
                            coverage_pct=90, max_overcap_pct=130,
                            max_schools=None):
    """All feasible (n_S, n_M, n_L) for one school type.

    Args:
        demand: total children needing this school type
        school_type: 'kg' or 'gs'
        coverage_pct: capacity must cover this % of demand (95% allows
            slight underage since we're already at equilibrium, not peak)
        max_overcap_pct: capacity must not exceed this % of demand
        max_schools: maximum number of schools (scaled from EFLA reference)

    Returns:
        list of {'S': n, 'M': n, 'L': n}
    """
    target = demand * coverage_pct / 100
    cap_max = demand * max_overcap_pct / 100

    if target <= 0:
        return [{"S": 0, "M": 0, "L": 0}]

    # Default max schools from EFLA reference:
    # Keldnaland 5,800 apts → 5 KG, 3 GS
    # Scale linearly by apartment count, floor 1
    if max_schools is None:
        max_schools = {"kg": 5, "gs": 3}[school_type]

    sizes = SCHOOL_SIZES[school_type]
    cap = {k: sizes[k]["children"] for k in ["S", "M", "L"]}

    combos = []
    for nS in range(max_schools + 1):
        for nM in range(max_schools + 1 - nS):
            for nL in range(max_schools + 1 - nS - nM):
                n_total = nS + nM + nL
                if n_total == 0 or n_total > max_schools:
                    continue
                total_cap = nS * cap["S"] + nM * cap["M"] + nL * cap["L"]
                if target <= total_cap <= cap_max:
                    combos.append({"S": nS, "M": nM, "L": nL})
    return combos


def score_combo(combo, school_type):
    """Score a single-type combo on the three objectives.

    Returns:
        (lifetime_cost_M, flexibility_score, quality_score)

    Flexibility is phasing granularity: what fraction of total capacity
    is the smallest school? Lower = more granular phasing. Scored 0-1
    where 1 = finest granularity (smallest school is small relative to
    total), 0 = coarsest (single school, no phasing possible).
    """
    build = sum(combo[k] * school_cost(school_type, k)
                for k in ["S", "M", "L"])
    ops = sum(combo[k] * _ops_npv(school_type, k)
              for k in ["S", "M", "L"])
    lifetime = build + ops

    n_schools = sum(combo[k] for k in ["S", "M", "L"])

    sizes = SCHOOL_SIZES[school_type]
    total_cap = 0
    qual_sum = 0.0
    school_caps = []
    for k in ["S", "M", "L"]:
        if combo[k] > 0:
            ch = sizes[k]["children"]
            total_cap += combo[k] * ch
            qual_sum += combo[k] * ch * QUALITY_SCORES[school_type][k]
            school_caps.extend([ch] * combo[k])
    quality = qual_sum / total_cap if total_cap > 0 else 0

    # Flexibility: granularity of phasing
    # n_schools=1 → flex=0 (no phasing possible)
    # n_schools>1 → flex based on how small the smallest increment is
    if n_schools <= 1:
        flexibility = 0.0
    else:
        min_cap = min(school_caps)
        # Normalize: 1 - (min_school / total_cap). More schools with
        # small increments → higher score. Bounded 0-1.
        flexibility = 1.0 - (min_cap / total_cap) if total_cap > 0 else 0

    return lifetime, flexibility, quality


def combo_to_school_list(combo, school_type):
    """Expand combo dict to sorted list of individual school capacities.

    Example: {'S': 2, 'M': 1, 'L': 0} → [80, 80, 120]
    Sorted small → large (natural phasing order: open smallest first).
    """
    sizes = SCHOOL_SIZES[school_type]
    schools = []
    for k in ["S", "M", "L"]:
        schools.extend([sizes[k]["children"]] * combo[k])
    return sorted(schools)


def build_sizing_solutions(kg_demand, gs_demand,
                           coverage_pct=90, max_overcap_pct=130,
                           max_kg=5, max_gs=3):
    """Enumerate all feasible KG × GS combinations, scored.

    Returns list of solution dicts with metrics.
    """
    kg_combos = enumerate_school_combos(
        kg_demand, "kg", coverage_pct, max_overcap_pct, max_kg)
    gs_combos = enumerate_school_combos(
        gs_demand, "gs", coverage_pct, max_overcap_pct, max_gs)

    solutions = []
    for kc in kg_combos:
        kg_cost, kg_flex, kg_qual = score_combo(kc, "kg")
        kg_cap = sum(kc[k] * SCHOOL_SIZES["kg"][k]["children"]
                     for k in ["S", "M", "L"])
        kg_build = sum(kc[k] * school_cost("kg", k)
                       for k in ["S", "M", "L"])
        kg_ops_yr = sum(kc[k] * ANNUAL_OPS["kg"][k]
                        for k in ["S", "M", "L"])
        kg_n = sum(kc[k] for k in ["S", "M", "L"])

        for gc in gs_combos:
            gs_cost, gs_flex, gs_qual = score_combo(gc, "gs")
            gs_cap = sum(gc[k] * SCHOOL_SIZES["gs"][k]["children"]
                         for k in ["S", "M", "L"])
            gs_build = sum(gc[k] * school_cost("gs", k)
                           for k in ["S", "M", "L"])
            gs_ops_yr = sum(gc[k] * ANNUAL_OPS["gs"][k]
                            for k in ["S", "M", "L"])
            gs_n = sum(gc[k] for k in ["S", "M", "L"])

            total_cost = kg_cost + gs_cost
            total_n = kg_n + gs_n
            total_ch = kg_cap + gs_cap

            # Weighted average flexibility and quality by capacity
            flexibility = ((kg_flex * kg_cap + gs_flex * gs_cap) / total_ch
                          if total_ch > 0 else 0)
            quality = ((kg_qual * kg_cap + gs_qual * gs_cap) / total_ch
                       if total_ch > 0 else 0)

            solutions.append({
                "kg_combo": dict(kc),
                "gs_combo": dict(gc),
                "cost": total_cost,
                "flexibility": flexibility,
                "quality": quality,
                "kg_schools": combo_to_school_list(kc, "kg"),
                "gs_schools": combo_to_school_list(gc, "gs"),
                "kg_cap": kg_cap,
                "gs_cap": gs_cap,
                "kg_build_cost": kg_build,
                "gs_build_cost": gs_build,
                "total_build_cost": kg_build + gs_build,
                "kg_ops_annual": kg_ops_yr,
                "gs_ops_annual": gs_ops_yr,
                "n_schools": total_n,
            })

    return solutions


def pareto_frontier(solutions):
    """Non-dominated sorting. Returns indices of Pareto-optimal solutions.

    A dominates B iff A.cost ≤ B.cost AND A.flex ≥ B.flex AND
    A.quality ≥ B.quality, with at least one strict inequality.
    """
    n = len(solutions)
    dominated = [False] * n

    for i in range(n):
        if dominated[i]:
            continue
        for j in range(n):
            if i == j or dominated[j]:
                continue
            j_dom = (solutions[j]["cost"] <= solutions[i]["cost"]
                     and solutions[j]["flexibility"] >= solutions[i]["flexibility"]
                     and solutions[j]["quality"] >= solutions[i]["quality"])
            j_strict = (solutions[j]["cost"] < solutions[i]["cost"]
                        or solutions[j]["flexibility"] > solutions[i]["flexibility"]
                        or solutions[j]["quality"] > solutions[i]["quality"])
            if j_dom and j_strict:
                dominated[i] = True
                break

    return [i for i in range(n) if not dominated[i]]


def topsis_rank(solutions, indices, weights):
    """TOPSIS (Technique for Order Preference by Similarity to Ideal Solution).

    Proper MCDM method:
      1. Vector-normalize the decision matrix
      2. Apply weights
      3. Find ideal (best) and anti-ideal (worst) points
      4. Rank by closeness coefficient: CC = d⁻ / (d⁺ + d⁻)

    Args:
        solutions: full solution list
        indices: which solutions to rank (typically Pareto set)
        weights: (w_cost, w_flexibility, w_quality), will be normalized

    Returns:
        list of (solution_index, closeness_coefficient), best first
    """
    if not indices:
        return []
    if len(indices) == 1:
        return [(indices[0], 1.0)]

    n = len(indices)
    matrix = np.zeros((n, 3))
    for i, idx in enumerate(indices):
        s = solutions[idx]
        matrix[i, 0] = s["cost"]
        matrix[i, 1] = s["flexibility"]
        matrix[i, 2] = s["quality"]

    # Step 1: vector normalization
    norms = np.linalg.norm(matrix, axis=0)
    norms[norms == 0] = 1
    norm_m = matrix / norms

    # Step 2: weighted normalized matrix
    w = np.array(weights, dtype=float)
    w = w / w.sum()
    weighted = norm_m * w

    # Step 3: ideal and anti-ideal
    # Cost → minimize: ideal = min, anti = max
    # Flex, Quality → maximize: ideal = max, anti = min
    ideal = np.array([weighted[:, 0].min(),
                      weighted[:, 1].max(),
                      weighted[:, 2].max()])
    anti = np.array([weighted[:, 0].max(),
                     weighted[:, 1].min(),
                     weighted[:, 2].min()])

    # Step 4: Euclidean distances
    d_plus = np.sqrt(((weighted - ideal) ** 2).sum(axis=1))
    d_minus = np.sqrt(((weighted - anti) ** 2).sum(axis=1))

    # Step 5: closeness coefficient
    cc = d_minus / (d_plus + d_minus + 1e-10)

    ranked = sorted(range(n), key=lambda i: cc[i], reverse=True)
    return [(indices[r], float(cc[r])) for r in ranked]


def optimize_sizing(kg_demand, gs_demand, coverage_pct=90,
                    weights=(0.40, 0.30, 0.30),
                    max_overcap_pct=130,
                    max_kg=5, max_gs=3):
    """Full sizing optimization pipeline.

    Returns:
        solutions: all feasible combinations with metrics
        pareto_idx: indices of Pareto-optimal solutions
        ranked: TOPSIS-ranked list of (index, closeness_coeff)
    """
    solutions = build_sizing_solutions(
        kg_demand, gs_demand, coverage_pct, max_overcap_pct,
        max_kg, max_gs)
    if not solutions:
        return [], [], []

    pareto_idx = pareto_frontier(solutions)
    ranked = topsis_rank(solutions, pareto_idx, weights)
    return solutions, pareto_idx, ranked


def describe_combo(combo, school_type):
    """Human-readable combo description.

    Example: {'S': 2, 'M': 1, 'L': 0} → '2 litlir + 1 meðal'
    """
    labels = {
        "kg": {"S": "lítill", "M": "meðal", "L": "stór"},
        "gs": {"S": "1-par.", "M": "2-par.", "L": "3-par."},
    }
    caps = {
        "kg": {"S": 80, "M": 120, "L": 160},
        "gs": {"S": 250, "M": 500, "L": 750},
    }
    parts = []
    for k in ["S", "M", "L"]:
        if combo[k] > 0:
            parts.append(f"{combo[k]}× {labels[school_type][k]} "
                         f"({caps[school_type][k]})")
    return " + ".join(parts) if parts else "—"
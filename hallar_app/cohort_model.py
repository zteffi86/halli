"""
Cohort-based demographic model for Hallar DSS.

Iceland school system:
  - Leikskóli: ages 1-5 (preschool, non-compulsory)
  - Grunnskóli: ages 6-15 (compulsory, 10 grades)
  - At 16: leave for menntaskóli (upper secondary)

Design principle:
  Forsendur provides the EQUILIBRIUM children-per-apartment (0.5027).
  This model provides TIMING — when KG vs GS demand peaks during
  buildout. The model is calibrated so that its long-run steady state
  converges to the Forsendur value.

Calibration:
  birth_rate and turnover_rate are jointly calibrated so that a
  neighborhood delivered in one year converges to ch_per_apt within
  50 years. At turnover=3%, birth_rate≈0.025 achieves this.
"""
import math
import numpy as np

KG_MIN, KG_MAX = 1, 5
GS_MIN, GS_MAX = 6, 15
MAX_AGE = 16
N_AGES = MAX_AGE + 1


def default_move_in_dist():
    """Age distribution of children when family moves into NEW apartment.

    EMPIRICAL: derived from Hagstofan MAN03270 data for Grafarholt-
    Úlfarsárdalur (hverfi #10) during the 2002-2006 rapid growth phase.
    Delta in child population by single-year-of-age used as proxy for
    the age profile of arriving families.

    Key finding: much flatter than assumed. 46% KG age (1-5),
    44% GS age (6-15). Previous assumption had 73% KG — a major
    overestimate of the leikskóli wave relative to grunnskóli.
    """
    raw = np.array([
        0.108, 0.109, 0.094, 0.089, 0.081, 0.082,   # ages 0-5
        0.065, 0.065, 0.044, 0.050, 0.035, 0.037,   # ages 6-11
        0.034, 0.042, 0.030, 0.034, 0.000            # ages 12-16
    ])
    return raw / raw.sum()


def make_move_in_dist(kg_pct=0.46):
    """Create move-in age distribution with adjustable KG/GS split.

    kg_pct: fraction of school-age arrivals (ages 1-15) in KG age (1-5).
    Default 0.46 matches Grafarholt 2002-2006 empirical data.
    Range: 0.35 to 0.55 reasonable.

    The within-group age shape is preserved from empirical data.
    Only the relative weight of KG vs GS group is adjusted.
    """
    base = np.array([
        0.108,                                      # age 0 (not in school)
        0.109, 0.094, 0.089, 0.081, 0.082,        # ages 1-5 (KG)
        0.065, 0.065, 0.044, 0.050, 0.035, 0.037, # ages 6-11 (GS)
        0.034, 0.042, 0.030, 0.034,                # ages 12-15 (GS)
        0.000                                       # age 16
    ])
    kg_base = base[1:6].sum()
    gs_base = base[6:16].sum()
    school_total = kg_base + gs_base

    result = base.copy()
    result[1:6] = base[1:6] / kg_base * (school_total * kg_pct)
    result[6:16] = base[6:16] / gs_base * (school_total * (1 - kg_pct))
    return result / result.sum()


# Default calibrated birth rate at 3% turnover.
# Yields steady-state convergence to ~0.50 ch/apt.
DEFAULT_BIRTH_RATE = 0.025
DEFAULT_TURNOVER_RATE = 0.03


def run_cohort_model(total_apts, ch_per_apt, phase_pcts, phase_years,
                     move_in_dist=None,
                     turnover_rate=DEFAULT_TURNOVER_RATE,
                     birth_rate=DEFAULT_BIRTH_RATE,
                     horizon=None):
    """Year-by-year cohort simulation with aging, turnover, sibling births.

    Args:
        total_apts: total apartments at full buildout.
        ch_per_apt: children per apartment (Forsendur equilibrium).
        phase_pcts: list of % of apartments per phase (sum=100).
        phase_years: list of years per phase.
        move_in_dist: age distribution for arriving children (len=17).
        turnover_rate: fraction of existing apartments that cycle per year.
        birth_rate: fraction of all occupied apartments producing a
            newborn per year (calibrated to match ch_per_apt at
            steady state with given turnover_rate).
        horizon: total simulation years. If > buildout, extra years
            continue with no new apartments. Default: buildout length.

    Returns:
        dict with years, kg_demand, gs_demand, total_children,
        cum_apts, phase_labels, phase_start_years, cohort_matrix,
        buildout_years.
    """
    if move_in_dist is None:
        move_in_dist = default_move_in_dist()

    n_phases = len(phase_pcts)
    yearly_new_apts = []
    phase_labels = []
    phase_start_years = []

    y = 0
    for i in range(n_phases):
        phase_start_years.append(y)
        apts_in_phase = total_apts * phase_pcts[i] / 100
        for j in range(phase_years[i]):
            yearly_new_apts.append(apts_in_phase / phase_years[i])
            phase_labels.append(i + 1)
        y += phase_years[i]

    buildout_years = sum(phase_years)
    if horizon is None or horizon < buildout_years:
        horizon = buildout_years

    # Pad with zero-delivery years beyond buildout
    extra = horizon - len(yearly_new_apts)
    for _ in range(extra):
        yearly_new_apts.append(0.0)
        phase_labels.append(n_phases)

    n_years = len(yearly_new_apts)
    children = np.zeros(N_AGES)
    occupied_apts = 0.0

    years, cum_apts = [], []
    kg_demand, gs_demand, total_ch = [], [], []
    cohort_matrix = np.zeros((n_years, N_AGES))

    for yi in range(n_years):
        # 1) Age everyone: shift right, age 16+ exits to menntaskóli
        aged = np.zeros(N_AGES)
        for a in range(1, N_AGES):
            aged[a] = children[a - 1]
        children = aged

        # 2) Sibling births in existing apartments
        if occupied_apts > 0 and birth_rate > 0:
            children[0] += occupied_apts * birth_rate

        # 3) New apartments → new families with young children
        new_apts = yearly_new_apts[yi]
        children += move_in_dist * (new_apts * ch_per_apt)
        occupied_apts += new_apts

        # 4) Turnover: departing families out, new young families in
        #    Departing families take a PROPORTIONAL share of the
        #    neighborhood's current children (not a fixed ch_per_apt).
        #    Arriving families bring children per the move-in dist.
        if occupied_apts > new_apts and turnover_rate > 0:
            existing = occupied_apts - new_apts
            turning = existing * turnover_rate
            # Departure: proportional removal
            depart_frac = turning / occupied_apts
            children *= (1.0 - depart_frac)
            # Arrival: young families
            children += move_in_dist * (turning * ch_per_apt)

        children = np.maximum(children, 0)
        years.append(yi + 1)
        cum_apts.append(occupied_apts)
        kg = float(children[KG_MIN:KG_MAX + 1].sum())
        gs = float(children[GS_MIN:GS_MAX + 1].sum())
        kg_demand.append(kg)
        gs_demand.append(gs)
        total_ch.append(float(children.sum()))
        cohort_matrix[yi] = children.copy()

    return dict(
        years=years, kg_demand=kg_demand, gs_demand=gs_demand,
        total_children=total_ch, cum_apts=cum_apts,
        phase_labels=phase_labels,
        phase_start_years=phase_start_years,
        cohort_matrix=cohort_matrix,
        buildout_years=buildout_years,
    )


def calibrate_birth_rate(target_ch, turnover_rate, n_apts=2615, tol=0.0005,
                        move_in_dist=None):
    """Find birth_rate that yields target ch/apt at steady state.

    When turnover_rate changes, birth_rate must be recalibrated so
    that the long-run children-per-apartment matches the Forsendur
    equilibrium value. Uses bisection — reliable, ~20 iterations.
    """
    lo, hi = 0.0, 0.10
    for _ in range(50):
        mid = (lo + hi) / 2
        r = run_cohort_model(n_apts, target_ch, [100], [1],
                             move_in_dist=move_in_dist,
                             turnover_rate=turnover_rate,
                             birth_rate=mid, horizon=60)
        ss = r['total_children'][59] / n_apts
        if ss < target_ch:
            lo = mid
        else:
            hi = mid
        if abs(ss - target_ch) < tol:
            break
    return mid


def compute_equilibrium(total_apts, ch_per_apt, phase_pcts, phase_years,
                        turnover_rate=DEFAULT_TURNOVER_RATE,
                        move_in_dist=None,
                        horizon=45, eq_window=(30, 45)):
    """Compute peak demands, equilibrium demands, and recommended coverage %.

    Returns dict with:
        kg_peak, gs_peak: maximum demand during buildout wave
        kg_peak_yr, gs_peak_yr: year of peak
        kg_eq, gs_eq: mean demand in equilibrium window
        kg_eq_pct, gs_eq_pct: equilibrium as % of peak (= recommended %)
        kg_surge_end, gs_surge_end: year when demand drops to equilibrium
        birth_rate: calibrated birth rate for this turnover
        turnover_rate: the input turnover rate
    """
    birth_rate = calibrate_birth_rate(ch_per_apt, turnover_rate,
                                      n_apts=total_apts,
                                      move_in_dist=move_in_dist)
    r = run_cohort_model(total_apts, ch_per_apt, phase_pcts, phase_years,
                         move_in_dist=move_in_dist,
                         turnover_rate=turnover_rate,
                         birth_rate=birth_rate, horizon=horizon)

    buildout = sum(phase_years)

    kg_peak = max(r['kg_demand'])
    gs_peak = max(r['gs_demand'])
    kg_peak_yr = r['kg_demand'].index(kg_peak) + 1
    gs_peak_yr = r['gs_demand'].index(gs_peak) + 1

    # Equilibrium: mean of window well after buildout
    w0, w1 = eq_window
    w0 = min(w0, len(r['kg_demand']))
    w1 = min(w1, len(r['kg_demand']))
    if w1 > w0:
        kg_eq = float(np.mean(r['kg_demand'][w0:w1]))
        gs_eq = float(np.mean(r['gs_demand'][w0:w1]))
    else:
        # Fallback: use last 5 years of available data
        fallback = max(1, len(r['kg_demand']) - 5)
        kg_eq = float(np.mean(r['kg_demand'][fallback:]))
        gs_eq = float(np.mean(r['gs_demand'][fallback:]))

    kg_eq_pct = kg_eq / kg_peak * 100 if kg_peak > 0 else 100
    gs_eq_pct = gs_eq / gs_peak * 100 if gs_peak > 0 else 100

    # Surge end: first year AFTER peak where demand drops to within 1%
    # of equilibrium. This is the meaningful "how long does the wave last."
    tol = 0.01  # 1% tolerance
    kg_surge_end = None
    for i in range(kg_peak_yr, len(r['kg_demand'])):
        if r['kg_demand'][i] <= kg_eq * (1 + tol):
            kg_surge_end = i + 1
            break

    gs_surge_end = None
    for i in range(gs_peak_yr, len(r['gs_demand'])):
        if r['gs_demand'][i] <= gs_eq * (1 + tol):
            gs_surge_end = i + 1
            break

    # Surge duration: years from buildout end to equilibrium
    kg_surge_yrs = (kg_surge_end - buildout) if kg_surge_end else None
    gs_surge_yrs = (gs_surge_end - buildout) if gs_surge_end else None

    return dict(
        kg_peak=kg_peak, gs_peak=gs_peak,
        kg_peak_yr=kg_peak_yr, gs_peak_yr=gs_peak_yr,
        kg_eq=kg_eq, gs_eq=gs_eq,
        kg_eq_pct=kg_eq_pct, gs_eq_pct=gs_eq_pct,
        kg_surge_end=kg_surge_end, gs_surge_end=gs_surge_end,
        kg_surge_yrs=kg_surge_yrs, gs_surge_yrs=gs_surge_yrs,
        birth_rate=birth_rate, turnover_rate=turnover_rate,
        cohort=r,
    )


if __name__ == "__main__":
    total_apts = 2615
    ch = 0.5027

    # ── Calibration check ──
    print("=== STEADY-STATE CALIBRATION ===")
    print("All apts delivered year 1, tracking convergence:")
    r = run_cohort_model(total_apts, ch, [100], [1], horizon=60)
    for yr in [1, 5, 10, 20, 30, 40, 50, 60]:
        i = yr - 1
        ss = r['total_children'][i] / total_apts
        print(f"  Year {yr:2d}: ch/apt = {ss:.4f}  "
              f"(target {ch:.4f}, err = {ss - ch:+.4f})")

    # ── Buildout scenario ──
    pcts = [34, 33, 33]
    yrs_p = [4, 4, 4]
    print(f"\n=== 12yr BUILDOUT (BR={DEFAULT_BIRTH_RATE}, "
          f"turnover={DEFAULT_TURNOVER_RATE}) ===")
    print(f"{'Yr':>3} {'Apts':>6} {'KG':>6} {'GS':>6} "
          f"{'Tot':>6} {'ch/apt':>7}")
    r = run_cohort_model(total_apts, ch, pcts, yrs_p, horizon=30)
    for i in range(30):
        yr = r['years'][i]
        t = r['total_children'][i]
        if yr in [1, 4, 6, 8, 12, 15, 20, 25, 30]:
            print(f"{yr:3d} {r['cum_apts'][i]:6.0f} "
                  f"{r['kg_demand'][i]:6.0f} {r['gs_demand'][i]:6.0f} "
                  f"{t:6.0f} {t / r['cum_apts'][i]:7.4f}")
#!/usr/bin/env python3
"""Reproducible mean-phase and calendar arithmetic; not a numerical ephemeris."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / "parameters.json").read_text(encoding="utf-8"))
C, A, W = (P[x] for x in ("civil_calendar_candidate", "astronomy", "civil_week"))
planet = json.loads((ROOT / A["planet_parameters_path"]).read_text(encoding="utf-8"))
orbit = A["comparison_orbital_period_days"]
year = C["assumed_mean_tropical_year_days"]
big, small = [next(m for m in planet["moons"] if m["id"] == k) for k in ("outer", "inner")]

def synodic(t): return 1/(1/t-1/orbit)
def moon(m):
    t = m["mean_sidereal_period_days_finer10k"]
    s = synodic(t)
    return {"sidereal_period_days": t, "synodic_period_days": s,
            "new_to_full_days": s/2, "cycles_per_mean_tropical_year": year/s,
            "nominal_angular_diameter_deg": math.degrees(2*math.atan((m["diameter_km_approx_same_density"]/2)/m["initial_jacobi_semimajor_axis_km"]))}
outer, inner = moon(big), moon(small)
s1, s2 = outer["synodic_period_days"], inner["synodic_period_days"]
# Independent uniform phases for near-full time fraction; pair count from constant-period model.
tol = A["full_moon_pair_tolerance_days"]
years = A["pair_statistics_years"]
duration = year*years
pair_count = 0
for k in range(math.ceil(duration/s1)):
    t = (k+0.5)*s1  # both start at new moon
    if t >= duration: break
    offset = abs(t % s2 - s2/2)  # distance to nearest inner full
    if offset <= tol: pair_count += 1
width = math.acos(2*A["near_full_illumination_fraction"]-1)/math.pi

# The calendar structure is agreed. Date offsets do not require an absolute epoch.
def leap(y):
    assert y >= 1
    return y%4 == 0 and (y%100 != 0 or y%400 == 0)
regular = C["regular_month_count"]*C["regular_month_days"]
def year_days(y):
    return regular + (C["leap_year_end_days"] if leap(y) else C["common_year_end_days"])
def before_year(y):
    n=y-1
    return (regular+C["common_year_end_days"])*n+n//4-n//100+n//400
def date_to_index(y, month, day):
    """Relative day from hypothetical year 1, month 1, day 1. month 0 = year-end."""
    if month == 0:
        if not 1 <= day <= year_days(y)-regular: raise ValueError("invalid year-end day")
        return before_year(y)+regular+day-1
    if not 1 <= month <= C["regular_month_count"] or not 1 <= day <= C["regular_month_days"]:
        raise ValueError("invalid date")
    return before_year(y)+(month-1)*C["regular_month_days"]+day-1
def index_to_date(index):
    if index < 0: raise ValueError("model only covers positive civil years")
    lo,hi=1,index//365+2
    while lo+1<hi:
        mid=(lo+hi)//2
        if before_year(mid)<=index: lo=mid
        else: hi=mid
    delta=index-before_year(lo)
    if delta>=regular: return (lo,0,delta-regular+1)
    return (lo,delta//C["regular_month_days"]+1,delta%C["regular_month_days"]+1)
cycle = before_year(401)
assert cycle==146097 and cycle%W["days"]==0
for d in range(cycle):
    assert date_to_index(*index_to_date(d))==d
assert leap(2460) and not leap(2500) and leap(2800)
assert date_to_index(2,1,1)-date_to_index(1,0,5)==1
assert date_to_index(5,1,1)-date_to_index(4,0,6)==1
result = {
    "status": "mean_period_model_and_agreed_calendar_structure",
    "astronomy": {"outer":outer,"inner":inner,
                  "mean_mutual_longitude_conjunction_days":1/abs(1/s2-1/s1),
                  "twelve_outer_lunations_days":12*s1,
                  "twelve_outer_lunations_minus_tropical_year_days":12*s1-year,
                  "inner_half_period_days":s2/2,
                  "outer_quarter_period_days":s1/4,
                  "near_simultaneous_full_events_in_example":pair_count,
                  "example_year_count":years,
                  "near_simultaneous_full_events_per_year":pair_count/years,
                  "both_near_full_fraction_independent_phase_approx":width**2,
                  "both_near_full_days_per_year_independent_phase_approx":year*width**2},
    "calendar_candidate": {"common_year_days":year_days(1),"leap_year_days":year_days(4),
                           "leap_days_per_400_years":sum(leap(y) for y in range(1,401)),
                           "days_per_400_years":cycle,"mean_calendar_year_days":cycle/400,
                           "mean_drift_days_per_year":cycle/400-year,
                           "mean_drift_days_per_1000_years":1000*(cycle/400-year),
                           "week_cycle_repeats_after_400_years":cycle%W["days"]==0,
                           "round_trip_dates_tested":cycle,
                           "present_year_candidate_is_leap":leap(C["present_year_candidate"])}
}
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    path=ROOT/"results.json"
    data=json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    if args.check: assert path.read_text(encoding="utf-8")==data,"results.json stale"
    else: path.write_text(data,encoding="utf-8")
    print("400-year date round-trip and uninterrupted week checks passed")
    print(f"Moon periods: {s1:.5f}, {s2:.5f} days; near-full pairs/year: {pair_count/years:.3f}")
if __name__=="__main__": main()

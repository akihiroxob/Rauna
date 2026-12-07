#!/usr/bin/env python3
"""Illustrative daylight and Ela local-exposure accounting, not global climate modeling."""
import argparse, json, math
from pathlib import Path
root=Path(__file__).resolve().parent
p=json.loads((root/"parameters.json").read_text(encoding="utf-8"))
planet=json.loads((root/p["planet_parameters_path"]).read_text(encoding="utf-8"))["planet"]
tilt=planet["obliquity_deg_initial"]
day_hours=planet["solar_day_seconds"]/3600
def solar(lat,dec):
    latitude,declination=map(math.radians,(lat,dec))
    c=max(-1,min(1,-math.tan(latitude)*math.tan(declination)))
    h=math.acos(c)
    daylight=day_hours*h/math.pi
    q=p["solar_flux_top_of_atmosphere_W_m2_assumed"]/math.pi*(h*math.sin(latitude)*math.sin(declination)+math.cos(latitude)*math.cos(declination)*math.sin(h))
    return {"daylight_hours":round(daylight,6),"daily_mean_TOA_insolation_W_m2":round(max(0,q),6)}
b=p["representative_sapient_ela_model"]
def dependence(f):
    return min(b["direct_share_cap"],f*b["effective_area_m2"]*b["harvest_band_fraction"]*b["biochemical_efficiency"]/b["useful_metabolic_W"])
result={"status":p["status"],"daylight":[{"latitude_deg_north":lat,**{name:solar(lat,dec) for name,dec in (("winter_solstice",-tilt),("equinox",0),("summer_solstice",tilt))}} for lat in p["reference_latitudes_deg_north"]],
        "state_local_examples":[{"state":state,"incident_ela_W_m2":f,"direct_metabolic_share": [round(dependence(x),8) for x in f]} for state,f in p["state_local_ela_flux_examples_W_m2"].items()]}
for row in result["daylight"]:
    assert all(0<=row[k]["daylight_hours"]<=day_hours for k in ("winter_solstice","equinox","summer_solstice"))
    assert math.isclose(row["winter_solstice"]["daylight_hours"]+row["summer_solstice"]["daylight_hours"],day_hours,abs_tol=2e-6)
assert math.isclose(dependence(14),0.0853125)
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args();out=root/"results.json";data=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
if args.check: assert out.read_text(encoding="utf-8")==data
else: out.write_text(data,encoding="utf-8")
print("daylight geometry and local Ela dependence model checks passed")

#!/usr/bin/env python3
"""Rauna Ela v0.1: steady-state energy accounting, not a climate or physiology simulator.
Run: python3 model.py [--check]. Inputs: parameters.json, ../planet_parameters.json.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
P = json.loads((ROOT / "parameters.json").read_text(encoding="utf-8"))
R, G, S, B, T = (P[k] for k in ("references", "planetary", "spectrum", "biology", "technology"))
planet = json.loads((ROOT / R["planet_parameters"]).read_text(encoding="utf-8"))["planet"]
A = 4 * math.pi * (planet["mean_radius_km"] * 1000)**2
zones = G["zones"]
assert math.isclose(sum(z["area_fraction"] for z in zones), 1)
assert math.isclose(sum(z["area_fraction"] for z in zones if z["id"] == "ocean"), planet["ocean_fraction_target"])
for z in zones:
    assert 0 <= z["natural_absorbed_fraction"] <= 1 and z["incident_W_m2"] >= 0
for frac in (G["hidden_to_ela_efficiency"], G["deep_transmission_efficiency"], B["biochemical_efficiency"], S["metabolic_fraction_by_energy"], T["electric_conversion_efficiency"], T["harvest_band_capture_fraction_of_incident_at_site"]):
    assert 0 < frac <= 1

F = sum(z["area_fraction"] * z["incident_W_m2"] for z in zones)
N = sum(z["area_fraction"] * z["incident_W_m2"] * z["natural_absorbed_fraction"] for z in zones)
C = G["industrial_extra_capture_W_m2_global"]
H = F / (G["hidden_to_ela_efficiency"] * G["deep_transmission_efficiency"])
generation = H * G["hidden_to_ela_efficiency"]
deep = H - F
escape = F - N - C
assert escape >= 0
assert math.isclose(H, deep + N + C + escape, rel_tol=1e-12)
assert deep <= G["deep_extra_heat_budget_W_m2"]
solar = R["earth_absorbed_solar_W_m2"]
sigma = R["stefan_boltzmann_W_m2_K4"]
heat_ref = R["earth_geothermal_W"] / A
temp0 = ((solar + heat_ref) / sigma)**0.25
def temperature_delta(heat: float) -> float:
    return ((solar + heat_ref + heat) / sigma)**0.25 - temp0

def energy_account(natural: float, capture: float) -> dict:
    assert natural + capture <= F + 1e-12 and natural >= 0 and capture >= 0
    heat = deep + natural + capture
    escaped = F - natural - capture
    assert math.isclose(H, heat + escaped, rel_tol=1e-12)
    return {"natural_absorbed_W_m2": natural, "industrial_absorbed_W_m2": capture,
            "deep_extra_heat_W_m2": deep, "extra_ordinary_heat_W_m2": heat,
            "extra_ordinary_heat_TW": heat * A / 1e12,
            "escape_W_m2": escaped, "heat_fraction_of_solar": heat / solar,
            "delta_effective_radiating_temperature_K": temperature_delta(heat)}

area = B["effective_ela_capture_area_m2"]
band = S["metabolic_fraction_by_energy"]
eta = B["biochemical_efficiency"]
cap = B["regulated_direct_share_cap"]
req = B["useful_metabolic_requirement_W"]
coefficient = area * band * eta
def organism(flux: float, requirement: float = req) -> dict:
    incident = flux * band * area
    gross = min(incident, cap * requirement / eta)
    use = gross * eta
    assert 0 <= use <= min(requirement, cap * requirement) + 1e-10
    return {"incident_W_m2": flux, "useful_requirement_W": requirement,
            "potential_intercept_W": incident, "absorbed_W": gross, "useful_ela_W": use,
            "immediate_heat_W": gross - use, "transmitted_or_reflected_unabsorbed_W": incident - gross,
            "food_derived_useful_power_W": requirement - use, "direct_ela_share": use / requirement}

reference = organism(B["temperate_flux_reference_W_m2"])
assert B["target_direct_share"][0] <= reference["direct_ela_share"] <= B["target_direct_share"][1]
temperate = next(z for z in zones if z["id"] == "temperate")
assert temperate["incident_W_m2"] == B["temperate_flux_reference_W_m2"]
plant_abs = temperate["incident_W_m2"] * temperate["natural_absorbed_fraction"] * B["plant_share_of_natural_absorption"]
plant_gross = plant_abs * B["plant_gross_chemical_efficiency"]

years = G["elapsed_years_example"]
stock = G["accessible_hidden_energy_initial_J"]
spent = H * A * years * R["julian_year_s"]
assert 0 < spent < stock
def frequency(nu: float) -> dict:
    return {"frequency_Hz": nu, "wavelength_m": R["c_m_s"] / nu,
            "quantum_energy_J": R["h_J_s"] * nu,
            "quantum_energy_eV": R["h_J_s"] * nu / R["elementary_charge_C"]}

def site(flux: float) -> dict:
    gross = flux * band * T["harvest_band_capture_fraction_of_incident_at_site"]
    power = gross * T["electric_conversion_efficiency"]
    return {"incident_W_m2": flux, "ela_capture_W_m2": gross, "net_electric_W_m2": power,
            "catchment_examples": [{"electric_W": w, "area_m2": w/power} for w in T["power_examples_W"]]}

hot = next(z for z in zones if z["id"] == "hotspot")
hot_site = site(hot["incident_W_m2"])
# Capture must come from the otherwise escaping flux; even if all baseline absorption
# is in the harvest band, the selected local capture is within the residual budget.
for z in zones:
    assert band * T["harvest_band_capture_fraction_of_incident_at_site"] <= band-z["natural_absorbed_fraction"] + 1e-12
hotspot_catchment_area = C*A/hot_site["ela_capture_W_m2"]
assert hotspot_catchment_area <= A*hot["area_fraction"]
effs = []
for e in G["efficiency_sweep"]:
    h = F / e**2 - F
    effs.append({"each_efficiency": e, "deep_extra_heat_W_m2": h, "deep_extra_heat_TW": h*A/1e12,
                 "ratio_to_earth_geothermal": h / heat_ref,
                 "within_design_budget": h <= G["deep_extra_heat_budget_W_m2"]})

result = {
    "schema_version": P["schema_version"],
    "planet_area_m2": A,
    "earth_comparison": {"geothermal_W_m2": heat_ref, "absorbed_solar_W_m2": solar,
                         "baseline_effective_radiating_temperature_K": temp0},
    "zones": [{**z, "natural_absorbed_W_m2_local": z["incident_W_m2"]*z["natural_absorbed_fraction"],
               "area_weighted_incident_W_m2": z["area_fraction"]*z["incident_W_m2"]} for z in zones],
    "planet_energy": {**energy_account(N, C), "hidden_input_W_m2": H, "hidden_input_TW": H*A/1e12,
                      "ela_generated_W_m2": generation, "surface_incident_W_m2": F,
                      "generation_loss_W_m2": H-generation, "transmission_loss_W_m2": generation-F,
                      "escape_fraction_of_hidden_input": escape/H, "deep_extra_heat_TW": deep*A/1e12,
                      "deep_heat_ratio_to_earth_geothermal": deep/heat_ref,
                      "minimum_equal_efficiency_for_deep_budget": math.sqrt(F/(F+G["deep_extra_heat_budget_W_m2"]))},
    "efficiency_sweep": effs,
    "absorption_sweep": [{"multiplier": m, **energy_account(
        sum(z["area_fraction"]*z["incident_W_m2"]*min(1,z["natural_absorbed_fraction"]*m) for z in zones),
        min(C, max(0,F-sum(z["area_fraction"]*z["incident_W_m2"]*min(1,z["natural_absorbed_fraction"]*m) for z in zones))))
        } for m in G["natural_absorption_multiplier_sweep"]],
    "all_absorbed_counterfactual": energy_account(F, 0),
    "reservoir": {"constant_output_initial_lifetime_years": stock/(H*A*R["julian_year_s"]),
                  "consumed_J_example": spent, "remaining_J_example": stock-spent,
                  "remaining_lifetime_years_example": (stock-spent)/(H*A*R["julian_year_s"]),
                  "initial_energy_mass_equivalent_kg": stock/R["c_m_s"]**2},
    "biology": {"reference": reference, "useful_flux_coefficient_m2": coefficient,
                "target_linear_flux_W_m2": [x*req/coefficient for x in B["target_direct_share"]],
                "flux_sweep": [organism(x) for x in B["flux_sweep_W_m2"]],
                "requirement_sweep": [organism(B["temperate_flux_reference_W_m2"], r) for r in B["useful_requirement_sweep_W"]],
                "plant_absorbed_W_m2_temperate": plant_abs,
                "plant_gross_chemical_W_m2_temperate": plant_gross},
    "spectrum": {"metabolic_band": [frequency(n) for n in S["metabolic_band_Hz"]],
                 "representative": frequency(S["representative_metabolic_frequency_Hz"]),
                 "signal_band": [frequency(n) for n in S["signal_band_Hz"]],
                 "high_energy_threshold": frequency(S["high_energy_band_lower_Hz"]),
                 "uniform_upward_hemisphere_energy_density_J_m3_temperate": 2*B["temperate_flux_reference_W_m2"]/R["c_m_s"],
                 "monochromatic_harvest_number_flux_m2_s_temperate": B["temperate_flux_reference_W_m2"]*band/(R["h_J_s"]*S["representative_metabolic_frequency_Hz"]),
                 "vacuum_delay_s_per_km": 1000/R["c_m_s"]},
    "technology": {"temperate_site": site(temperate["incident_W_m2"]), "hotspot_site": hot_site,
                   "global_ela_input_TW": C*A/1e12,
                   "global_electric_TW": C*A*T["electric_conversion_efficiency"]/1e12,
                   "hotspot_only_catchment_km2_example": hotspot_catchment_area/1e6,
                   "hotspot_area_fraction_example": hotspot_catchment_area/(A*hot["area_fraction"])}
}

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    out = ROOT / "results.json"
    data = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if args.check:
        assert out.read_text(encoding="utf-8") == data, "results.json stale; rerun model.py"
        print("results.json reproducible; conservation, bounds and budget checks passed")
    else:
        out.write_text(data, encoding="utf-8")
        print("wrote results.json; conservation, bounds and budget checks passed")
    print(f"forest direct share={reference['direct_ela_share']:.3%}; heat={result['planet_energy']['extra_ordinary_heat_W_m2']:.6f} W/m²; global electricity={result['technology']['global_electric_TW']:.3f} TW")

if __name__ == "__main__":
    main()

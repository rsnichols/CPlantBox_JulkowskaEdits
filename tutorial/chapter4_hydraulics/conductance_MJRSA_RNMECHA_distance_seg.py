import csv
import os
from collections import defaultdict

import matplotlib.pyplot as plt
import numpy as np

import plantbox as pb
from plantbox.functional.PlantHydraulicModel import HydraulicModel_Meunier
from plantbox.functional.PlantHydraulicParameters import PlantHydraulicParameters
from plantbox.visualisation import figure_style

# Simulation parameters
sim_time = 14
#sim_time = 60  # days of growth; length and surface are matched at this age
dt = 1

# Shared size at sim_time. Same targets as tutorial/chapter2_structure/day14_match.py.
TARGET_LENGTH_CM = 30.0
TARGET_SURFACE_CM2 = 3.5
_LENGTH_FIELDS = ("lmax", "lmaxs", "la", "las", "lb", "lbs", "ln", "lns", "r", "rs")

architectures = [
    "C_plate",
    #"droopy_telephone_pole",
    "B_plate",
    "dT_plate",
    #"broomstick2_C",
    #"broomstick2_B",
    #"broomstick2_dT",
    
]

script_dir = os.path.dirname(os.path.abspath(__file__))
path = os.path.normpath(os.path.join(script_dir, "../../modelparameter/structural/rootsystem/"))
results_dir = os.path.join(script_dir, "results")
os.makedirs(results_dir, exist_ok=True)

# Conductivities [kr: 1/day], [kx: cm3/day] — from example6b_xylemflux.py / M3.2 benchmark

#new RN values with B6 and working GRANAR steles: - closer to MJ values, but more dramatic trend (MT2 is used, which is the highest!!)
KR_MAIN = {"p": 5.63e-05, "m": 6.09e-05, "t": 2.24e-04}  # MP, MM, MT -- changed, closer to MJ
KR_LAT = {"p": 1.19e-04, "m": 1.22e-04, "t": 2.57e-04}  # LP, LM, LT
KX_MAIN = {"p": 7.27e-02, "m": 1.4e-02, "t": 1.19e-02}  # MP, MM, MT -- very different/bigger for P than RN's value before; why is MT axial diff depending on barrier?
KX_LAT = {"p": 1.42e-02, "m": 7.18e-03, "t": 3.92e-03}  # LP, LM, LT -- very different/bigger for P than RN's value before

#different tip setting - new RN values with B6 and working GRANAR steles: - closer to MJ values, but more dramatic trend (MT is used here!!)
#KR_MAIN = {"p": 5.63e-05, "m": 6.09e-05, "t": 9.10e-05}  # MP, MM, MT
#KR_LAT = {"p": 1.06e-04, "m": 1.15e-04, "t": 1.25e-04}  # LP, LM, LT
#KX_MAIN = {"p": 7.27e-02, "m": 1.4e-02, "t": 1.15e-02}  # MP, MM, MT
#KX_LAT = {"p": 1.42e-02, "m": 7.18e-03, "t": 3.92e-03}  # LP, LM, LT

#new RN values with new pericycle values: tip2 is used here, very similar to original RN values with diff pericycle
#KR_MAIN = {"p": 2.57e-05, "m": 2.51e-05, "t": 1.95e-04}  # MP, MM, MT
#KR_LAT = {"p": 1.06e-04, "m": 1.15e-04, "t": 2.18e-04}  # LP, LM, LT
#KX_MAIN = {"p": 1.5e-02, "m": 1.57e-02, "t": 1.73e-02}  # MP, MM, MT
#KX_LAT = {"p": 7.34e-03, "m": 5.47e-03, "t": 9.98e-03}  # LP, LM, LT

#MJ values:
#KR_MAIN = {"p": 6.08e-05, "m": 6.60e-05, "t": 4.69e-04}  # MP, MM, MT
#KR_LAT = {"p": 1.17e-04, "m": 1.17e-04, "t": 2.07e-04}  # LP, LM, LT -- always was similar to RN's values
#KX_MAIN = {"p": 1.84e-02, "m": 2.43e-03, "t": 2.93e-03}  # MP, MM, MT
#KX_LAT = {"p": 3.47e-03, "m": 2.99e-03, "t": 2.64e-03}  # LP, LM, LT

#RN values: - use tip2
#KR_MAIN = {"p": 2.63e-05, "m": 2.65e-05, "t": 1.83e-04}  # MP, MM, MT 
#KR_LAT = {"p": 1.05e-04, "m": 1.13e-04, "t": 2.07e-04}  # LP, LM, LT
#KX_MAIN = {"p": 1.80e-02, "m": 1.48e-02, "t": 1.42e-02}  # MP, MM, MT
#KX_LAT = {"p": 9.78e-03, "m": 4.66e-03, "t": 1.45e-02}  # LP, LM, LT

#OLD RN values: KR_MAIN = {"p": 8.83e-05, "m": 8.76e-05, "t": 9.69e-05}  # MP, MM, MT
#KR_LAT = {"p": 8.67e-05, "m": 8.51e-05, "t": 8.65e-05}  # LP, LM, LT
#KX_MAIN = {"p": 2.2e-06, "m": 3.44e-07, "t": 3.85e-07}  # MP, MM, MT
#KX_LAT = {"p": 4.18e-07, "m": 4.16e-07, "t": 4.20e-07}  # LP, LM, LT

# subType groups (adjust if your XML uses different numbering)
MAIN_SUBTYPES = {1, 4}   # taproot / main axes
LATERAL_SUBTYPES = {2, 3}  # 1st- and 2nd-order laterals


#def zone_from_tip_fraction(rel_dist_from_tip): -- previously, by RN, for dividing into thirds the root segments
 #   """rel_dist_from_tip in [0, 1]: 0 = tip, 1 = base of organ."""
  #  if rel_dist_from_tip < 1.0 / 3.0:
   #     return "t"
   # if rel_dist_from_tip < 2.0 / 3.0:
    #    return "m"
   # return "p"

#Replace with distance-defined segments, not dividing into thirds:
TIP_CM = 1.5
ZONE_STEP_CM = 3.0
KR = {
    "MT": 0.00011248256882235,     # B1, 0-4.5 cm
    "MM": 6.437855889856556e-05,   # B6
    "MP": 6.008990712825221e-05,   # B6
    "LT": 0.0006756088102824001,   # no barrier
    "LM": 0.00011913356874615,     # B10
    "LP": 0.0001188562962444,      # B10
}
KX = {
    "MT": 0.0024196452323774,
    "MM": 0.0020878181919003,
    "MP": 0.019371533410728,
    "LT": 0.0026505086761627,
    "LM": 0.00400049505204695,
    "LP": 0.0027129216747029,
}

def zone_from_tip(dist_cm, is_main):
    """Class of a segment whose centre is dist_cm from its own tip."""
    if is_main:
       # if dist_cm < TIP_CM:
        #    return "MT0"          # 0–1.5 cm, no barrier
        if dist_cm < TIP_CM + ZONE_STEP_CM:
            return "MT"           # 1.5–4.5 cm, B1
        if dist_cm < TIP_CM + 2.0 * ZONE_STEP_CM:
            return "MM"           # 4.5–7.5 cm, B6
        return "MP"               # > 7.5 cm, B6
    if dist_cm < TIP_CM:
        return "LT"               # 0–1.5 cm, no barrier
    if dist_cm < TIP_CM + ZONE_STEP_CM:
        return "LM"               # 1.5–4.5 cm, B10
    return "LP"                   # > 4.5 cm, B10

def apply_six_zone_conductivities(hm, plant, main_subtypes=None, lateral_subtypes=None):
    """Set per-segment kr/kx on hm.params from six-zone conductivities."""
    if main_subtypes is None:
        main_subtypes = MAIN_SUBTYPES
    if lateral_subtypes is None:
        lateral_subtypes = LATERAL_SUBTYPES

    ms = hm.ms
    ms.calcExchangeZoneCoefs()

    n = ms.getNumberOfMappedSegments()
    origins = plant.getSegmentOrigins(-1)
    # MappedPlant may insert one extra collar segment (extraNode) before real organs
    shift = n - len(origins)
    if shift < 0:
        raise RuntimeError(
            f"More segment origins ({len(origins)}) than mapped segments ({n})"
        )

    ot_root = int(pb.OrganTypes.root)
    kr = np.full(n, KR_LAT["p"])
    kx = np.full(n, KX_LAT["p"])

    # Collar / seed link segment(s) — not in getSegmentOrigins()
    for si in range(shift):
        kr[si] = KR_MAIN["p"]
        kx[si] = KX_MAIN["p"]

    organ_segs = defaultdict(list)
    for si in range(shift, n):
        organ_segs[origins[si - shift].getId()].append(si)

    for seg_indices in organ_segs.values():
        if ms.organTypes[seg_indices[0]] != ot_root:
            continue

        st = ms.subTypes[seg_indices[0]]
        if st in main_subtypes:
            kr_map, kx_map = KR_MAIN, KX_MAIN
        elif st in lateral_subtypes:
            kr_map, kx_map = KR_LAT, KX_LAT
        else:
            # other root subTypes: treat as lateral
            kr_map, kx_map = KR_LAT, KX_LAT

       # max_d = max(ms.distanceTip[si] for si in seg_indices)
        #if max_d <= 0:
         #   max_d = 1.0

       # for si in seg_indices:
        #    rel = ms.distanceTip[si] / max_d
         #   zone = zone_from_tip_fraction(rel)
          #  kr[si] = kr_map[zone]
           # kx[si] = kx_map[zone]
      #Modified, for distance-defined segments:
        is_main = ms.subTypes[seg_indices[0]] in main_subtypes
        for si in seg_indices:
            zone = zone_from_tip(ms.distanceTip[si], is_main)
            kr[si] = KR[zone]
            kx[si] = KX[zone]
    hm.params.setKrValues(kr.tolist())
    hm.params.setKxValues(kx.tolist())


def _total_length_and_surface(plant):
    """Same totals the summary prints: sum of segment length and surface."""
    total_length = float(np.sum(np.array(plant.getParameter("length"))))
    total_surface = float(np.sum(np.array(plant.getParameter("surface"))))
    return total_length, total_surface


def _scale_root_parameters(plant, length_scale, radius_scale):
    """Scale elongation together so emergence times stay put, then scale radii."""
    for param in plant.getOrganRandomParameter(pb.root):
        if param.subType == 0 or not hasattr(param, "lmax"):
            continue
        for name in _LENGTH_FIELDS:
            setattr(param, name, getattr(param, name) * length_scale)
        param.a *= radius_scale
        param.a_s *= radius_scale


def match_length_and_surface(xml_path, name):
    """Return a new plant whose parameters hit the day-14 length and surface.

    Each trial is a new MappedPlant. MappedPlant keeps its node list across
    initialize(), so the conductance plant must be initialized only once.
    """
    length_scale = 1.0
    radius_scale = 1.0
    for round_index in range(3):
        plant = pb.MappedPlant()
        plant.readParameters(xml_path)
        _scale_root_parameters(plant, length_scale, radius_scale)
        plant.setSeed(1)
        plant.initialize(False)
        for _ in range(sim_time):
            plant.simulate(dt)
        length, surface = _total_length_and_surface(plant)
        print(
            f"  {name} calibration {round_index + 1}: "
            f"length {length:.4f} cm, surface {surface:.4f} cm2"
        )
        if length <= 0.0 or surface <= 0.0:
            raise RuntimeError(f"{name} has no root length or surface to match.")
        next_length = TARGET_LENGTH_CM / length
        next_radius = TARGET_SURFACE_CM2 / (next_length * surface)
        if abs(next_length - 1.0) < 1e-3 and abs(next_radius - 1.0) < 1e-3:
            break
        length_scale *= next_length
        radius_scale *= next_radius
        print(
            f"  applied length scale {next_length:.6f}, "
            f"radius scale {next_radius:.6f}"
        )

    plant = pb.MappedPlant()
    plant.readParameters(xml_path)
    _scale_root_parameters(plant, length_scale, radius_scale)
    return plant


def print_krs_table(architectures, krs_all, sim_time):
    """Print Krs vs day — same values as plotted in the graphs."""
    col_width = max(12, max(len(name) for name in architectures))
    header = f"{'day':>5}  " + "  ".join(f"{name:>{col_width}s}" for name in architectures)
    sep = "-" * len(header)

    print("\nKrs (cm2 day-1) vs root system age:")
    print(header)
    print(sep)
    for t in range(sim_time):
        values = "  ".join(f"{krs_all[i][t]:>{col_width}.6e}" for i in range(len(architectures)))
        print(f"{t:5d}  {values}")


# Simulation loop
krs_all = []
lengths = []
surfaces = []
csv_data = []

for name in architectures:
    print(f"\nSimulating: {name}")

    xml_path = os.path.join(path, name + ".xml")
    plant = match_length_and_surface(xml_path, name)
    plant.setSeed(1)
    plant.initialize()

    params = PlantHydraulicParameters()
    hm = HydraulicModel_Meunier(plant, params)

    krs_values = []
    arch_lengths = []
    arch_surfaces = []

    for t in range(0, sim_time):
        plant.simulate(dt)
        apply_six_zone_conductivities(hm, plant)
        krs, _ = hm.get_krs(t)
        krs_values.append(krs)

        total_length = np.sum(np.array(plant.getParameter("length")))
        total_surface = np.sum(np.array(plant.getParameter("surface")))
        arch_lengths.append(total_length)
        arch_surfaces.append(total_surface)

        csv_data.append([name, t, krs, total_length, total_surface])

    krs_all.append(krs_values)
    lengths.append(arch_lengths[-1])
    surfaces.append(arch_surfaces[-1])

print_krs_table(architectures, krs_all, sim_time)

# Plotting
n_arch = len(architectures)
fig, axes = figure_style.subplots12(1, n_arch, sharey=True)

if n_arch == 1:
    axes = [axes]

for i, ax in enumerate(axes):
    ax.plot(range(0, sim_time), krs_all[i])
    ax.set_title(architectures[i])
    ax.set_xlabel("Root system age (day)")
    ax.set_yscale("log")
    if i == 0:
        ax.set_ylabel("Krs (cm$^2$ day$^{-1}$)")
    ax.grid(True)

plt.tight_layout()
plt.show()

print("\nSummary:")
for i, name in enumerate(architectures):
    print(f"{name:20s} | Total root length: {lengths[i]:8.2f} cm | Surface area: {surfaces[i]:8.2f} cm2")

csv_file = os.path.join(results_dir, "krs_length_surface.csv")
with open(csv_file, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["architecture", "day", "krs", "length", "surface"])
    writer.writerows(csv_data)

print(f"\nSaved results to: {csv_file}")

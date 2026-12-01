"""Small analytic balances and a snapshot of the original page data."""
import hashlib
import json
import math
from copy import deepcopy

import numpy as np
import pytest

from printforge_configurator import airflow as af


def chamber():
    return dict(width=60, box=(0, 0, 24, 24),
                fans=[dict(name="fan", side="front", span=(0, 12), flow=36, pressure=12, out=False)],
                openings=[dict(name="slot", side="back", span=(6, 24), area=600, k=2)],
                blocks=[dict(name="load", box=(6, 6, 18, 18), fill=0.5, watts=3)])


def test_original_page_data():
    # Recorded before the change, at 3 mm per cell. The digest includes every original row and field value.
    r = af.solve(chamber())
    assert (r["flow_m3h"], r["pressure"], r["rise"], r["blocks"][0]["around"]) == (6.21, 9.929, 1.44, 1.07)
    del r["air_heat_w"], r["wall_heat_w"]
    assert hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest() == (
        "575a132160c415e8d909e7ac06fa4375367b693e0b5d60ed20cb3bc23c8269a2")


def test_straight_fan_and_orifice():
    # Q0 = 0.01 m3/s, P0 = 12 Pa. R q² + 1200 q - 12 = 0 for A = 0.0006 m².
    spec = chamber()
    r = af.solve(spec)
    resistance = 1.2 * 2 / (2 * 0.0006 ** 2)
    q = 24 / (1200 + math.sqrt(1200 ** 2 + 48 * resistance))
    assert r["checks"]["in_m3h"] == pytest.approx(3600 * q, abs=0.0005)
    assert r["pressure"] == pytest.approx(resistance * q ** 2, abs=0.0005)


def test_series_loss_at_room_pressure():
    # Equal opposing fans give p = 0. At q = 18 m3/h the curve gives 6 Pa and the mesh consumes 6 Pa.
    spec = chamber()
    fan = dict(spec["fans"][0], pq=[(0, 12), (18, 6), (30, 2), (36, 0)], count=2,
               losses=[dict(name="mesh", area=2500, k=2.5)])
    spec.update(fans=[fan, dict(fan, side="back", out=True)], openings=[])
    r = af.solve(spec)
    assert r["pressure"] == 0
    assert [p["m3h"] for p in r["ports"]] == [36, -36]
    assert r["ports"][0]["losses_pa"] == {"mesh": 6}
    assert r["free_m3h"] == 144    # Four rotors at 36 m3/h bare.


def test_affinity_and_interpolated_curve():
    # At 18 m3/h each, interpolate 8 Pa between (12, 10) and (24, 6).
    # At 2 m/s, k = 2.5 costs 6 Pa per fan. The common outlet at 2 m/s costs the remaining 2 Pa.
    spec = chamber()
    spec["fans"][0].update(pq=[(0, 15), (12, 10), (24, 6), (36, 0)], count=2,
                           losses=[dict(name="mesh", k=2.5, area=2500)])
    spec["openings"][0].update(area=5000, k=2/2.4)
    full = af.solve(spec)
    spec["fans"][0]["speed"] = 0.5
    half = af.solve(spec)
    assert (full["flow_m3h"], full["pressure"]) == (36, 2)
    assert (half["flow_m3h"], half["pressure"], half["free_m3h"]) == (18, 0.5, 36)
    assert half["ports"][-1]["losses_pa"]["mesh"] == 1.5


def test_no_heat_open_mesh():
    # With open share 1 both terms in the screen resistance vanish. With 0 W all air stays at room temperature.
    spec = chamber()
    spec["blocks"][0]["watts"] = 0
    spec["fans"][0]["losses"] = [dict(name="mesh", k=af.mesh_loss(1), area=600)]
    spec.update(buoyancy=True, walls=dict(u=2, sides=af.SIDES, width_sides=True))
    r = af.solve(spec)
    assert r["ports"][-1]["losses_pa"]["mesh"] == af.mesh_loss(1) == 0
    assert set(r["theta"]) == {0}
    assert r["rise"] == r["blocks"][0]["around"] == r["wall_heat_w"] == r["air_heat_w"] == 0


@pytest.mark.parametrize("sides,width_sides,area", [
    (af.SIDES, False, 0.04), ([], True, 0.02), (af.SIDES, True, 0.06),
])
def test_wall_cooling_at_tiny_flow(sides, width_sides, area):
    # A well-mixed 0.1 m cube has 0.01 m² per face. At U = 2, 1.2 W gives 15, 30 or 10 K.
    # A 1 mm² vent and 0.0001 m3/h of fresh air each change the heat balance by less than 0.1%.
    spec = dict(width=100, box=(0, 0, 100, 100), walls=dict(u=2, sides=sides, width_sides=width_sides),
                fans=[dict(name="fan", side="front", span=(0, 100), flow=0.0001, pressure=12, out=False)],
                openings=[dict(name="vent", side="back", span=(0, 100), area=1)],
                blocks=[dict(name="load", box=(25, 25, 75, 75), fill=0, watts=1.2)])
    r = af.solve(spec, cell=12.5, mixing=0.05)
    t = np.reshape(r["theta"], (8, 8))
    # Sum U*A*T at each exposed face. The 1 mm² hole removes wall area at the back.
    face_heat = 0.
    if sides:
        face_heat = 0.02 * (t[:, 0].mean() + t[:, -1].mean() + t[0].mean() + t[-1].mean())
        face_heat -= 2e-6 * t[:, -1].mean()
    if width_sides:
        face_heat += 0.04 * t.mean()
    assert face_heat == pytest.approx(r["wall_heat_w"], abs=0.00015)
    assert np.mean(r["theta"]) == pytest.approx(1.2 / (2 * area), rel=0.002)
    assert r["wall_heat_w"] == pytest.approx(1.2, abs=0.002)


def test_energy_with_internal_device():
    # The passive load supplies 3 W and the internal fan supplies 2 W: the two sinks must remove 5 W.
    spec = chamber()
    spec["blocks"].append(dict(name="device", box=(6, 6, 18, 18), fill=0.25, watts=2,
                               through=dict(flow=3, inlet="bottom", outlet="back")))
    spec["walls"] = dict(u=10, sides=af.SIDES, width_sides=True)
    r = af.solve(spec)
    assert 0 < r["air_heat_w"] < 5
    assert 0 < r["wall_heat_w"] < 5
    assert r["air_heat_w"] + r["wall_heat_w"] == pytest.approx(5, abs=0.05)
    assert r["checks"]["heat_out_w"] == round(r["air_heat_w"] + r["wall_heat_w"], 2)
    assert r["rise"] == r["ports"][0]["rise"]


def test_no_heat_exit():
    # With zero wall conductance and zero external flow, 3 W in cannot equal 0 W out.
    spec = chamber()
    spec.update(openings=[], fans=[])
    with pytest.raises(ValueError, match="no air outlet or wall heat loss"):
        af.solve(spec)


def stack_box():
    spec = chamber()
    spec["box"] = (0, 0, 24, 120)
    spec["fans"][0].update(span=(50, 70), speed=0)
    spec["openings"] = [dict(name=side, side=side, span=(3, 21), area=500, k=2) for side in ("bottom", "top")]
    spec["buoyancy"] = True
    return spec


def test_one_passive_port_cannot_cool_box():
    # A single passive branch must carry 0 m3/h at equilibrium, at any height.
    spec = stack_box()
    spec["openings"].pop()
    with pytest.raises(ValueError, match="no air outlet or wall heat loss"):
        af.solve(spec)


def test_natural_flow_and_column_pressure():
    # Equal vents give +q and -q. With 60 mm from the stopped fan to each vent, each pressure head
    # is 1.2*g*(+/-0.06)*mean_rise/(298.15+mean_rise), using the field on that half of the box.
    spec = stack_box()
    r = af.solve(spec)
    low, high, fan = r["ports"]
    assert low["m3h"] == -high["m3h"] > 0
    assert fan["m3h"] == low["rise"] == 0
    assert r["checks"]["out_m3h"] == r["checks"]["in_m3h"]
    assert r["air_heat_w"] == pytest.approx(3, abs=0.05)
    shape = (r["nv"], r["nu"])
    eps, field = (np.array(r[key]).reshape(shape) for key in ("eps", "theta"))
    profile = (eps * field).sum(axis=1) / eps.sum(axis=1)
    q = r["checks"]["in_m3h"] / 3600
    drop = 1.2 * (q / 0.0005) ** 2
    for rise, sign in ((profile[:20].mean(), -1), (profile[20:].mean(), 1)):
        head = sign * 1.2 * 9.80665 * 0.06 * rise / (298.15 + rise)
        assert r["pressure"] + head == pytest.approx(sign * drop, abs=0.0006 + 0.02 * drop)


def test_front_back_mirror():
    # Reflection across u = 12 mm changes no height, resistance or exposed area: each flow difference is zero.
    spec = stack_box()
    spec["fans"][0]["speed"] = 0.2
    spec["blocks"][0]["box"] = (3, 6, 15, 18)
    mirrored = deepcopy(spec)
    mirrored["fans"][0]["side"] = "back"
    mirrored["blocks"][0]["box"] = (9, 6, 21, 18)
    left, right = af.solve(spec), af.solve(mirrored)
    assert [p["m3h"] for p in left["ports"]] == [p["m3h"] for p in right["ports"]]
    np.testing.assert_allclose(np.reshape(left["theta"], (40, 8))[:, ::-1],
                               np.reshape(right["theta"], (40, 8)), atol=0.001)


def test_bands():
    # A 4x increase of the outlet coefficient and an added screen both enter the same quadratic R.
    # Here both areas are 600 mm². The new total k is 4*2 + 1 = 9.
    spec = chamber()
    spec["fans"][0]["losses"] = [dict(name="mesh", k=0, area=600)]
    spec["bands"] = [dict(name="corner", fans={"mesh": 1}, openings_k_scale=4)]
    r = af.solve(spec)
    q = 24 / (1200 + math.sqrt(1200 ** 2 + 48 * 1.2 * 9 / (2 * 0.0006 ** 2)))
    assert r["bands"] == [dict(name="corner", flow_m3h=round(q * 3600, 2),
                               pressure=round(1.2 * 8 / 2 * (q / 0.0006) ** 2, 3))]
    assert r["ports"][-1]["losses_pa"]["mesh"] == 0


def test_area_weighted_around():
    # The screen closes 3/4 of the width above the load. Each top face exposes 1/4 of the other face areas.
    spec = chamber()
    spec["area_weighted_around"] = True
    spec["blocks"].append(dict(name="screen", box=(6, 18, 18, 21), fill=0.75))
    r = af.solve(spec)
    t = np.reshape(r["theta"], (8, 8))
    mean = (t[2:6, 1].sum() + t[2:6, 6].sum() + t[1, 2:6].sum() + 0.25 * t[6, 2:6].sum()) / 13
    assert r["blocks"][0]["around"] == pytest.approx(mean, abs=0.0055)

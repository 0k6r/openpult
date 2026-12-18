"""Geometry tests for every enclosure variant plus a few self-tests of the checkers."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np
import pytest
import trimesh

import build
import check
from params import BOARDS, POWERS, VARIANTS, Layout, Params, variant
from parts import Builder, beam_cone, bbox, box, teardrop_flat, to_trimesh

ALL = sorted(VARIANTS)


@lru_cache(maxsize=None)
def results(name: str) -> tuple[check.Result, ...]:
    return tuple(check.run_checks(variant(name)))


def find(name: str, prefix: str) -> list[check.Result]:
    found = [r for r in results(name) if r.name.startswith(prefix)]
    assert found, f"no check starting with {prefix!r}"
    return found


def assert_ok(name: str, prefix: str):
    for r in find(name, prefix):
        assert r.ok, f"{name}: {r.name}: {r.detail}"


# --------------------------------------------------------------------------- every variant


@pytest.mark.parametrize("name", ALL)
def test_all_checks_pass(name):
    failed = [r for r in results(name) if not r.ok and r.level == "error"]
    assert not failed, "\n".join(r.line() for r in failed)


@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("part", ["tray", "lid", "nose"])
def test_part_is_one_closed_solid(name, part):
    m = Builder(variant(name)).print_parts()[part]
    assert m.volume() > 0
    assert len(m.decompose()) == 1
    tm = to_trimesh(m)
    assert tm.is_watertight and tm.is_winding_consistent and tm.volume > 0
    assert bbox(m)[0][2] == pytest.approx(0.0, abs=1e-6), "print pose must sit on z = 0"


@pytest.mark.parametrize("name", ALL)
def test_stl_round_trip(name, tmp_path):
    written = build.build_variant(name, tmp_path)
    names = sorted(p.name for p, _ in written)
    assert names == ["assembly.stl", "lid.stl", "nose.stl", "tray.stl"]
    for path, _ in written:
        tm = trimesh.load(path, force="mesh")
        assert len(tm.faces) > 100
        if path.name != "assembly.stl":
            assert tm.is_watertight
            assert 5.0 < tm.extents.max() < 200.0


@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("prefix", [
    "no interference", "clearances", "components keep", "beam cone", "centre of mass",
    "antenna", "case height", "nose clears", "USB-C plug", "USB-C stays", "switch lever",
])
def test_named_check(name, prefix):
    assert_ok(name, prefix)


@pytest.mark.parametrize("name", ALL)
@pytest.mark.parametrize("part", ["tray", "lid", "nose"])
def test_part_fits_bed_and_prints_without_support(name, part):
    assert_ok(name, f"{part}: fits")
    assert_ok(name, f"{part}: overhangs")


# --------------------------------------------------------------------------- layout and parameters


def test_default_size_is_compact():
    lay = Layout(Params())
    assert 80 < lay.L < 100
    assert 45 < lay.W < 60
    assert lay.H <= 25


@pytest.mark.parametrize("board", sorted(BOARDS))
@pytest.mark.parametrize("power", sorted(POWERS))
def test_every_board_power_combination_lays_out(board, power):
    lay = Layout(Params(board=board, power=power))
    assert lay.pw_x1 < lay.spine_x0 <= lay.bc_x0 < lay.bx0 < lay.bx1 < lay.bc_x1 < lay.L
    assert lay.by1 < lay.sw_yc - lay.sw_half_y, "board must end before the switch pocket"
    assert lay.H >= lay.power.h + lay.p.floor + lay.p.lid_t


OPTION_SETS = {
    "plain": {},
    "back_ir_driver_2led_snaps": {"ir_rx": "back", "driver": True, "led_count": 2, "lid_fastening": "snaps"},
    "lid_ir_driver_no_button": {"ir_rx": "lid", "driver": True, "reset_button": False},
    "inserts": {"lid_fastening": "inserts", "hinge_fastening": "insert"},
    "snaps_hinge_insert_2led_driver": {"lid_fastening": "snaps", "hinge_fastening": "insert", "led_count": 2,
                                       "driver": True},
}


@pytest.mark.parametrize("board", sorted(BOARDS))
@pytest.mark.parametrize("power", sorted(POWERS))
@pytest.mark.parametrize("options", sorted(OPTION_SETS))
def test_every_combination_passes_the_checks(board, power, options):
    p = Params(board=board, power=power, **OPTION_SETS[options])
    failed = [r for r in check.run_checks(p) if not r.ok and r.level == "error"]
    assert not failed, "\n".join(r.line() for r in failed)


def test_bigger_battery_holder_grows_the_case_and_still_passes():
    p = Params(power_overrides={"l": 62.0, "w": 52.0, "h": 17.5})
    base = Layout(Params())
    lay = Layout(p)
    assert lay.L == pytest.approx(base.L + 4.0)
    assert lay.W == pytest.approx(base.W + 4.0)
    assert lay.H == pytest.approx(base.H + 1.5)
    failed = [r for r in check.run_checks(p) if not r.ok and r.level == "error"]
    assert not failed, "\n".join(r.line() for r in failed)


def test_custom_board_length():
    p = Params(board_overrides={"pcb_l": 36.0})
    lay = Layout(p)
    assert lay.by1 - lay.by0 == pytest.approx(36.0)
    failed = [r for r in check.run_checks(p) if not r.ok and r.level == "error"]
    assert not failed, "\n".join(r.line() for r in failed)


@pytest.mark.parametrize("bad", [
    {"board": "esp32"}, {"power": "9v"}, {"lid_fastening": "glue"}, {"ir_rx": "front"}, {"led_count": 3},
    {"hinge_fastening": "glue"},
])
def test_invalid_options_raise(bad):
    with pytest.raises(ValueError):
        Layout(Params(**bad))


def test_hinge_bolt_length_matches_the_stack():
    one = Layout(Params())
    two = Layout(Params(led_count=2))
    assert one.bolt_len == 20
    assert two.bolt_len == 30
    for lay in (one, two):
        stack = 2 * lay.cheek_out - lay.p.nut_pocket_depth + lay.p.m3_nut_h
        assert lay.bolt_len >= stack


# --------------------------------------------------------------------------- heat-set inserts

FASTENER_CHECKS = (
    "inserts: wall around the pockets",
    "inserts: pocket depth fits",
    "lid screws engage the inserts",
    "lid holes line up with the inserts",
    "hinge bolt engages the insert",
)


def test_insert_variant_layout():
    base = Layout(variant("liion"))
    lay = Layout(variant("liion_inserts"))
    assert lay.lid_inserts and lay.hinge_insert and not lay.snaps
    assert lay.boss_d == pytest.approx(8.0)
    assert lay.spine_w == pytest.approx(8.0), "the spine widens so the boss does not overhang it"
    assert lay.L == pytest.approx(base.L + 1.5)
    assert (lay.L, lay.W, lay.H) == pytest.approx((87.8, 53.8, 18.4), abs=0.05)
    assert lay.cheek_out == base.cheek_out, "the left (bolt head) cheek keeps its thickness"
    assert lay.cheek_t_r == pytest.approx(6.5)
    assert lay.hinge_pocket_depth == pytest.approx(5.3)
    assert lay.hinge_stack == pytest.approx(20.7)
    assert lay.bolt_len == 20
    assert lay.hinge_engage == pytest.approx(4.3)
    assert lay.hinge_protrusion == 0.0
    two = Layout(variant("liion_inserts", led_count=2))
    assert two.bolt_len == 30
    assert two.p.hinge_engage_min <= two.hinge_engage <= two.p.insert_len


def test_insert_bosses_leave_the_aux_bay_free():
    # an Ø8 boss on a 6.5 mm spine would reach into the driver / IR bay; the spine widens instead
    p = Params(lid_fastening="inserts", hinge_fastening="insert", ir_rx="back", driver=True, led_count=2)
    lay = Layout(p)
    assert lay.spine_x1 - lay.spine_x0 >= lay.boss_d
    assert all(bx + lay.boss_d / 2 <= lay.aux_x0 + 1e-9 for bx, _ in lay.boss_xy)
    failed = [r for r in check.run_checks(p) if not r.ok and r.level == "error"]
    assert not failed, "\n".join(r.line() for r in failed)


def test_nut_and_screw_variants_ignore_the_insert_params():
    a = Builder(variant("liion"))
    b = Builder(variant("liion", insert_hole_d=4.0, insert_boss_d=9.0, insert_seat=2.0, insert_lid_relief=0.5))
    for part in ("tray", "lid"):
        ma, mb = getattr(a, part), getattr(b, part)
        assert ma.volume() == mb.volume()
        assert ma.num_tri() == mb.num_tri()
    assert a.lay.L == b.lay.L
    assert a.lay.boss_d == b.lay.boss_d == a.p.boss_d
    assert a.lay.cheek_out_r == a.lay.cheek_out


def test_insert_phantoms_replace_the_nut():
    ph = {x.name: x for x in Builder(variant("liion_inserts")).static_phantoms}
    assert {"hinge.bolt", "hinge.insert", "screw0", "screw1", "insert0", "insert1"} <= set(ph)
    assert "hinge.nut" not in ph
    assert ph["hinge.insert"].group == "hinge"
    assert ph["insert0"].group == "screw0" and ph["insert1"].group == "screw1"
    names = {x.name for x in Builder(variant("liion")).static_phantoms}
    assert "hinge.nut" in names and not names & {"hinge.insert", "insert0", "insert1"}
    names = {x.name for x in Builder(Params(lid_fastening="snaps", hinge_fastening="insert")).static_phantoms}
    assert "hinge.insert" in names and not names & {"hinge.nut", "insert0", "screw0"}


def test_insert_hardware_list():
    s = check.hardware_list(Layout(variant("liion_inserts")))
    assert s.startswith("3 brass heat-set inserts M3 × 5 × OD 5")
    assert "M3×20 socket head screw (DIN 912) into a heat-set insert, no nut" in s
    assert "2 × M3×10 socket head screws (DIN 912)" in s
    assert "nyloc" not in s and "self-tapping" not in s
    hinge_only = check.hardware_list(Layout(Params(hinge_fastening="insert")))
    assert hinge_only.startswith("1 brass heat-set insert M3") and "self-tapping" in hinge_only
    assert check.hardware_list(Layout(variant("liion"))) == (
        "M3×20 bolt (ISO 4762 / DIN 912) + M3 nyloc nut (DIN 985) for the nose; lid: 2 self-tapping screws "
        "for plastic, 3 × 10 mm pan head; 4 stick-on feet Ø8 mm, ~3 mm thick")


def test_fastener_checks_run_only_for_insert_variants():
    got = {r.name: r for r in results("liion_inserts")}
    for name in FASTENER_CHECKS:
        assert name in got and got[name].ok, got.get(name)
    for name in ALL:
        if name != "liion_inserts":
            assert not {r.name for r in results(name)} & set(FASTENER_CHECKS)
    assert check.fastener_checks(Builder(variant("liion"))) == []


@pytest.mark.parametrize("extra, failing", [
    ({"insert_boss_d": 6.5}, "inserts: wall around the pockets"),
    ({"lid_screw_len": 6.0}, "lid screws engage the inserts"),
    ({"hinge_bolt_len": 16}, "hinge bolt engages the insert"),
    ({"hinge_bolt_len": 25}, "hinge bolt engages the insert"),  # sticks out 4.3 mm
    ({"insert_seat": 0.2}, "inserts: pocket depth fits"),
])
def test_fastener_checks_catch_bad_parameters(extra, failing):
    res = {r.name: r for r in check.fastener_checks(Builder(variant("liion_inserts", **extra)))}
    assert not res[failing].ok, res[failing].line()


@pytest.mark.parametrize("extra", [
    {}, {"led_count": 2}, {"insert_seat": 1.6}, {"hinge_gap": 0.3}, {"cheek_t": 4.5},
    {"led_count": 2, "led_pitch": 6.5}, {"led_count": 2, "tube_wall": 1.2},
])
def test_auto_hinge_bolt_engages_without_sticking_out(extra):
    # above 20 mm standard lengths step by 5: when the next one would stick out too far, the cheek thickens
    lay = Layout(variant("liion_inserts", **extra))
    assert lay.hinge_engage >= lay.p.hinge_engage_min
    assert lay.hinge_protrusion <= lay.p.hinge_protrusion_max
    assert lay.cheek_t_r - lay.hinge_pocket_depth >= lay.p.insert_seat - 1e-9
    res = {r.name: r for r in check.fastener_checks(Builder(lay.p))}
    assert all(r.ok for r in res.values()), [r.line() for r in res.values() if not r.ok]


def test_short_lid_screw_ending_in_the_pocket_still_lines_up():
    # the tip ends in the extra pocket depth: the gap to the tail rim is not the pocket wall gap
    res = {r.name: r for r in check.fastener_checks(Builder(variant("liion_inserts", lid_t=2.5, lid_screw_len=8.0)))}
    assert res["lid holes line up with the inserts"].ok, res["lid holes line up with the inserts"].line()


def test_lid_inserts_with_the_nut_hinge():
    p = Params(lid_fastening="inserts")
    s = check.hardware_list(Layout(p))
    assert s.startswith("2 brass heat-set inserts M3") and "nyloc" in s and "2 × M3×10" in s
    res = check.run_checks(p)
    assert "hinge bolt engages the insert" not in {r.name for r in res}
    failed = [r for r in res if not r.ok and r.level == "error"]
    assert not failed, "\n".join(r.line() for r in failed)


def test_fastener_check_catches_a_shifted_lid_hole():
    b = Builder(variant("liion_inserts"))
    b.__dict__["lid"] = b.lid.translate([0.15, 0.0, 0.0])  # override the cached solid
    res = {r.name: r for r in check.fastener_checks(b)}
    assert not res["lid holes line up with the inserts"].ok


def test_teardrop_flat_bridge_is_short():
    r = Params().insert_hole_d / 2
    pts = np.vstack([np.asarray(poly) for poly in teardrop_flat(r, 0.0, 0.0, 64).to_polygons()])
    top = pts[:, 1].max()
    assert top == pytest.approx(r), "the roof is flat at the circle top, not pointed above it"
    roof = pts[np.isclose(pts[:, 1], top, atol=1e-6)]
    bridge = roof[:, 0].max() - roof[:, 0].min()
    assert 1.5 < bridge <= 2.0


# --------------------------------------------------------------------------- nose kinematics


@pytest.mark.parametrize("angle", [0.0, 30.0, 60.0, 90.0])
def test_led_points_along_the_beam(angle):
    b = Builder(Params())
    lay = b.lay
    lo, hi = bbox(b.led(angle).solid)
    tip = lay.led_point(lay.p.led_step_u - lay.p.led_flange_h + lay.p.led_len, angle)
    assert lo[1] - 0.01 <= tip[1] <= hi[1] + 0.01
    assert lo[2] - 0.01 <= tip[2] <= hi[2] + 0.01
    dy, dz = lay.beam_dir(angle)
    assert math.degrees(math.atan2(dz, dy)) == pytest.approx(angle)


def test_required_angle_grows_with_sensor_height():
    lay = Layout(Params())
    a = [check.required_angle(lay, 100, h) for h in (30, 50, 80)]
    assert a[0] < a[1] < a[2]
    assert 0 < a[0] and a[2] < 90


# --------------------------------------------------------------------------- the checkers catch real problems


def test_overhang_detector_flags_a_cantilever_and_accepts_a_short_bridge():
    post = box(0, 0, 0, 4, 10, 10)
    shelf = box(4, 0, 8, 16, 10, 10)  # 12 mm cantilever
    regions = check.overhang_regions(post + shelf)
    assert regions and regions[0][0] == pytest.approx(12.0, abs=0.2)
    assert regions[0][3] == "cantilever"
    bridge = box(0, 0, 0, 3, 10, 10) + box(11, 0, 0, 14, 10, 10) + box(3, 0, 8, 11, 10, 10)
    regions = check.overhang_regions(bridge)
    assert regions and regions[0][0] == pytest.approx(4.0, abs=0.2)
    assert regions[0][3] == "bridge"


def test_beam_check_detects_a_blocker():
    lay = Layout(Params())
    cone = beam_cone(lay, 0.0)
    _, y, z = lay.led_point(30.0, 0.0)
    wall = box(lay.nose_x - 10, y, z - 10, lay.nose_x + 10, y + 2, z + 10)
    assert check.inter_volume(cone, wall) > 1.0


def test_interference_and_gap_helpers():
    a = box(0, 0, 0, 10, 10, 10)
    assert check.inter_volume(a, box(9, 0, 0, 19, 10, 10)) == pytest.approx(100.0)
    assert check.inter_volume(a, box(10, 0, 0, 20, 10, 10)) == pytest.approx(0.0)
    assert check.gap(a, box(10.3, 0, 0, 20, 10, 10), 1.0) == pytest.approx(0.3, abs=1e-6)


def test_nose_too_close_to_the_wall_is_reported():
    res = {r.name.split(" (")[0]: r for r in check.run_checks(Params(nose_back_gap=0.2))}
    assert not res["no interference"].ok and "nose" in res["no interference"].detail
    assert not res["clearances"].ok and "nose / case without cheeks" in res["clearances"].detail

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
from parts import Builder, antenna_zone, beam_cone, bbox, box, cyl_z, teardrop_flat, to_trimesh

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
    "turned_power": {"power_orient": "y"},
    "turned_power_snaps": {"power_orient": "y", "lid_fastening": "snaps"},
    "turned_power_flush_inserts": {"power_orient": "y", "lid_fastening": "inserts", "hinge_fastening": "insert",
                                   "lid_screw_flush": True},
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
    {"hinge_fastening": "glue"}, {"power_orient": "z"}, {"lid_screw_flush": True},
    {"lid_screw_flush": True, "lid_fastening": "snaps"},
    {"lid_screw_flush": True, "lid_fastening": "inserts", "cbore_d": 5.5},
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
    with_inserts = {"liion_inserts", "liion_compact"}
    for name in with_inserts:
        got = {r.name: r for r in results(name)}
        for check_name in FASTENER_CHECKS:
            assert check_name in got and got[check_name].ok, got.get(check_name)
    for name in ALL:
        if name not in with_inserts:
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


# --------------------------------------------------------------------------- turned cell, flush lid screws

FLUSH_CHECKS = ("lid screw heads are flush", "lid bosses seat on the tray bosses",
                "lid counterbores print without supports")


def test_compact_variant_layout():
    lay = Layout(variant("liion_compact"))
    base = Layout(variant("liion_inserts"))
    assert (lay.L, lay.W, lay.H) == pytest.approx((71.3, 57.8, 18.4), abs=0.05)
    assert lay.L * lay.W < base.L * base.W, "the case must get a smaller footprint"
    assert lay.H == base.H
    # the 51 mm side of the cell runs along Y, its lead end at the back wall
    assert (lay.pw_x1 - lay.pw_x0, lay.pw_y1 - lay.pw_y0) == pytest.approx((34.5, 51.0))
    assert lay.pw_y0 - lay.in_y0 == pytest.approx(lay.p.power_lead_gap)
    assert lay.spine_x0 - lay.pw_x1 == pytest.approx(lay.p.power_lead_gap)
    assert lay.z_screw_seat == pytest.approx(15.2)
    assert lay.z_boss == pytest.approx(13.2)
    assert lay.z_lid - lay.z_boss == pytest.approx(3.2)
    assert lay.bolt_len == 20 and lay.hinge_engage == pytest.approx(4.3)
    # the switch, the button and the nose keep their place relative to the board bay
    assert lay.sw_yc - lay.in_y1 == pytest.approx(base.sw_yc - base.in_y1)
    assert (lay.btn_xc - lay.bc_x0, lay.btn_yc - lay.in_y1) == pytest.approx(
        (base.btn_xc - base.bc_x0, base.btn_yc - base.in_y1))
    assert lay.nose_x - lay.bc_x0 == pytest.approx(base.nose_x - base.bc_x0)


def test_flush_screw_heads_do_not_stick_out():
    for name, sticks_out in (("liion_compact", 0.0), ("liion_inserts", 3.0)):
        b = Builder(variant(name))
        ph = {x.name: x.solid for x in b.static_phantoms}
        for i in range(len(b.lay.boss_xy)):
            top = bbox(ph[f"screw{i}"])[1][2]
            if sticks_out:
                assert top == pytest.approx(b.lay.H + sticks_out)
            else:
                assert b.lay.H - 0.5 <= top <= b.lay.H
    got = {r.name: r for r in results("liion_compact")}
    for name in FLUSH_CHECKS:
        assert name in got and got[name].ok, got.get(name)
    for name in ALL:
        if name != "liion_compact":
            assert not {r.name for r in results(name)} & set(FLUSH_CHECKS)


def test_unused_flush_and_lead_parameters_change_nothing():
    # the counterbore and lead-path parameters must not touch a build that does not use them
    a = Builder(variant("liion_inserts"))
    b = Builder(variant("liion_inserts", cbore_d=6.4, cbore_seat=3.0, cbore_sink=0.5, cbore_bridge=False,
                        power_lead_t=2.0))
    for part in ("tray", "lid"):
        ma, mb = getattr(a, part), getattr(b, part)
        assert ma.volume() == mb.volume()
        assert ma.num_tri() == mb.num_tri()
    assert (a.lay.L, a.lay.W, a.lay.H) == (b.lay.L, b.lay.W, b.lay.H)
    assert {x.name for x in a.static_phantoms} == {x.name for x in b.static_phantoms}
    assert "wires.power" not in {x.name for x in a.static_phantoms}


def test_default_orientation_and_flush_off_keep_the_old_geometry():
    # liion_inserts as built before power_orient and lid_screw_flush existed (values taken from that commit):
    # with power_orient="x" and lid_screw_flush=False the new code paths must give the very same parts
    p = variant("liion_inserts")
    assert (p.power_orient, p.lid_screw_flush) == ("x", False)
    b = Builder(p)
    lay = b.lay
    assert (lay.L, lay.W, lay.H) == pytest.approx((87.8, 53.8, 18.4), abs=1e-9)
    assert (lay.pw_x0, lay.pw_x1, lay.pw_y0, lay.pw_y1) == pytest.approx((2.9, 53.9, 2.9, 37.4), abs=1e-9)
    assert (lay.pw_l, lay.pw_w) == (lay.power.l, lay.power.w) and not lay.power_turned
    assert lay.spine_x0 == pytest.approx(55.4, abs=1e-9)
    assert np.asarray(lay.boss_xy) == pytest.approx(np.array([(59.4, 6.4), (59.4, 47.4)]), abs=1e-9)
    assert not lay.lid_flush
    assert lay.z_boss == lay.z_lid == pytest.approx(16.4)  # tray bosses up to the lid underside
    assert lay.z_screw_seat == lay.H  # heads on top of the lid
    assert lay.boss_tail_depth == pytest.approx(9.5)
    assert b.tray.volume() == pytest.approx(24010.02742699522, rel=1e-9)
    assert b.lid.volume() == pytest.approx(10331.719969613476, rel=1e-9)
    assert (b.tray.num_tri(), b.lid.num_tri()) == (5362, 2404)


def test_turned_cell_leads_lie_at_the_back_wall():
    b = Builder(variant("liion_compact"))
    lay = b.lay
    leads = next(x for x in b.static_phantoms if x.name == "wires.power")
    assert leads.group == "power", "the leads belong to the cell and may touch it"
    lo, hi = bbox(leads.solid)
    assert lo[1] == pytest.approx(lay.pw_y0 - lay.p.power_lead_t) and lo[1] > lay.in_y0
    assert hi[0] == pytest.approx(lay.pw_x1 + lay.p.power_lead_t) and hi[0] < lay.spine_x0
    assert hi[1] > lay.boss_xy[0][1] + lay.boss_d / 2, "the path runs past the rear lid boss"
    assert lo[2] == pytest.approx(lay.p.floor) and hi[2] == pytest.approx(lay.p.floor + lay.power.h)


def test_turned_cell_keeps_away_from_the_antenna():
    b = Builder(variant("liion_compact"))
    cell = next(x for x in b.static_phantoms if x.name == "power")
    assert check.gap(antenna_zone(b.lay), cell.solid, 30.0) >= 10.0


@pytest.mark.parametrize("extra, failing", [
    ({"lid_screw_len": 12.0}, "inserts: pocket depth fits"),
    ({"lid_screw_len": 6.0}, "lid screws engage the inserts"),
    ({"cbore_d": 5.6}, "lid screw heads are flush"),
    ({"cbore_sink": 0.7}, "lid screw heads are flush"),
    ({"cbore_seat": 1.0}, "lid bosses seat on the tray bosses"),
    ({"cbore_d": 6.4}, "lid counterbores print without supports"),  # 0.6 mm wall at the case wall
    ({"cbore_d": 7.0}, "lid counterbores print without supports"),  # 0.3 mm: thinner than one line
    ({"cbore_bridge": False}, "lid counterbores print without supports"),  # ring hanging around the hole
])
def test_flush_checks_catch_bad_parameters(extra, failing):
    res = {r.name: r for r in check.fastener_checks(Builder(variant("liion_compact", **extra)))}
    assert not res[failing].ok, res[failing].line()


def test_flush_lid_screw_m3x8_still_fits():
    # M3×8 still engages the whole insert (M3×12 runs into the floor, see above)
    res = {r.name: r for r in check.fastener_checks(Builder(variant("liion_compact", lid_screw_len=8.0)))}
    assert all(r.ok for r in res.values()), [r.line() for r in res.values() if not r.ok]


def test_flush_check_catches_a_lid_boss_off_the_tray_boss():
    b = Builder(variant("liion_compact"))
    b.__dict__["lid"] = b.lid.translate([0.0, 0.0, 0.3])  # lid sitting 0.3 mm high
    res = {r.name: r for r in check.fastener_checks(b)}
    assert not res["lid bosses seat on the tray bosses"].ok


def test_counterbore_wall_is_two_lines():
    res = {r.name: r for r in check.fastener_checks(Builder(variant("liion_compact")))}
    r = res["lid counterbores print without supports"]
    assert r.ok and "≥ 0.80 mm" in r.detail, r.line()
    bad = {r.name: r for r in check.fastener_checks(Builder(variant("liion_compact", cbore_d=7.0)))}
    assert "counterbore wall 0.30 mm" in bad["lid counterbores print without supports"].detail
    # nothing else notices the thin wall: the dedicated check is the only guard
    assert [r.name for r in bad.values() if not r.ok] == ["lid counterbores print without supports"]


def test_counterbore_roof_is_a_stepped_bridge():
    # lid sections in the counterbore outline, going up in print order (down in the assembly) from the seat
    b = Builder(variant("liion_compact"))
    lay, p = b.lay, b.p
    zs, t = lay.z_screw_seat, p.layer
    assert (p.cbore_d, p.lid_screw_hole, t) == (6.0, 3.4, 0.2)
    slot_area = 2 * (1.7 * math.sqrt(3.0 ** 2 - 1.7 ** 2) + 3.0 ** 2 * math.asin(1.7 / 3.0))  # 19.25 mm²
    for bx, by in lay.boss_xy:
        def void(z):
            return check.cbore_void_section(b.lid, bx, by, p.cbore_d / 2, z, p.segments)
        dx, dy, area = void(zs + t / 2)  # the counterbore itself
        assert (dx, dy) == pytest.approx((6.0, 6.0), abs=1e-6) and area == pytest.approx(math.pi * 9, rel=0.01)
        for z in (zs - 0.02, zs - t / 2, zs - t + 0.02):  # 1st layer: slot from wall to wall
            dx, dy, area = void(z)
            assert (dx, dy) == pytest.approx((6.0, 3.4), abs=1e-6), z
            assert area == pytest.approx(slot_area, rel=0.01)
        for z in (zs - t - 0.02, zs - 1.5 * t, zs - 2 * t + 0.02):  # 2nd layer: square
            dx, dy, area = void(z)
            assert (dx, dy) == pytest.approx((3.4, 3.4), abs=1e-6), z
            assert area == pytest.approx(3.4 ** 2, rel=1e-6)
        dx, dy, area = void(zs - 2.5 * t)  # from the 3rd layer on: the round screw hole
        assert (dx, dy) == pytest.approx((3.4, 3.4), abs=1e-6)
        assert area == pytest.approx(math.pi * 1.7 ** 2, rel=0.01)


def test_plain_counterbore_roof_fails_the_check():
    # without the stepped bridge the roof is a ring around the hole; the overhang check takes it for a bridge
    res = {r.name.split(" (")[0]: r for r in check.run_checks(variant("liion_compact", cbore_bridge=False))}
    assert res["lid: overhangs > 45°"].ok
    r = res["lid counterbores print without supports"]
    assert not r.ok and "1st layer" in r.detail and "3.4 × 3.4" in r.detail, r.line()


@pytest.mark.parametrize("dz, what", [(-0.2, "0.20 mm above its seat"), (0.2, "mm³ into the lid")])
def test_flush_check_catches_a_counterbore_of_the_wrong_depth(dz, what):
    # the screw phantom stays where the layout puts it; only the lid changes
    b = Builder(variant("liion_compact"))
    lay, p = b.lay, b.p
    zs, lid = lay.z_screw_seat, b.lid
    for bx, by in lay.boss_xy:
        if dz < 0:  # deeper: the head hovers over its seat
            lid -= cyl_z(p.cbore_d / 2, zs + dz, zs + 0.1, bx, by, p.segments)
        else:  # shallower: the head cuts into the seat
            lid += (cyl_z(p.cbore_d / 2, zs - 0.1, zs + dz, bx, by, p.segments)
                    - cyl_z(p.lid_screw_hole / 2, zs - 1, zs + 1, bx, by, p.segments))
    b.__dict__["lid"] = lid
    r = {r.name: r for r in check.fastener_checks(b)}["lid screw heads are flush"]
    assert not r.ok and what in r.detail, r.line()
    assert "head top 0.2 mm below the lid top" in r.detail, "the head itself has not moved"


def test_battery_lead_path_needs_room():
    # with 0.5 mm at the lead end the cell alone still fits, but its leads do not
    p = variant("liion_compact", power_lead_gap=0.5)
    res = {r.name.split(" (")[0]: r for r in check.run_checks(p)}
    assert not res["clearances"].ok and "battery lead path / case" in res["clearances"].detail
    assert "power / walls and ribs" not in res["clearances"].detail


def test_flush_hardware_list():
    s = check.hardware_list(Layout(variant("liion_compact")))
    assert "2 × M3×10 socket head screws (DIN 912), heads flush in the lid" in s
    assert "flush" not in check.hardware_list(Layout(variant("liion_inserts")))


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

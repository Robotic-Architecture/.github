"""Mode domains are sectors centred on the target, opening behind it.

Poses are in the dead-reckoning frame of xp_chap/xt_chap; headings are
yaw-only quaternions. The pursuer box is wr around its estimated position,
expressed in the target frame.
"""

import math

import pytest
import rclpy
from geometry_msgs.msg import Pose

from bluerov_simu_multi_mode.mission_manager import MissionManager


def pose(x, y, psi_deg):
    p = Pose()
    p.position.x, p.position.y = float(x), float(y)
    p.orientation.z = math.sin(math.radians(psi_deg) / 2.0)
    p.orientation.w = math.cos(math.radians(psi_deg) / 2.0)
    return p


@pytest.fixture
def manager():
    rclpy.init()
    node = MissionManager()
    node.update_Dk_params()
    # Geometry of the sectors alone: no uncertainty on the target position
    # (wr starts at +/- c_target, tested in test_mission_manager_wr.py).
    for interval in node.wr.intervals[:2]:
        interval.lb, interval.ub = 0.0, 0.0
    yield node
    node.destroy_node()
    rclpy.shutdown()


def best_mode(node, pursuer, target):
    node.xp_chap, node.xt_chap = pursuer, target
    box = node.pursuer_box_in_target_frame(node.relative_position())
    for k in range(3, -1, -1):
        if node.Dks[k].isBoxIncluded(box):
            return k
    return None


@pytest.mark.parametrize('target_heading', [0.0, 90.0, -135.0])
@pytest.mark.parametrize('pursuer_heading_offset', [0.0, 40.0])
@pytest.mark.parametrize('where, expected', [
    ('camera', 3),    # inside camera_radius
    ('acoustic', 2),  # inside acoustic_radius only
    # beyond the acoustic sector: dead reckoning, whose domain is the whole
    # operating area (was None with the old +/-50 m box)
    ('beyond', 1),
])
def test_mode_behind_target(manager, target_heading, pursuer_heading_offset,
                            where, expected):
    distance_behind = {
        'camera': 0.6 * manager.camera_radius,
        'acoustic': 0.5 * (manager.camera_radius + manager.acoustic_radius),
        'beyond': 1.5 * manager.acoustic_radius,
    }[where]
    t = math.radians(target_heading)
    target = pose(100.0, 50.0, target_heading)
    pursuer = pose(100.0 - distance_behind * math.cos(t),
                   50.0 - distance_behind * math.sin(t),
                   target_heading + pursuer_heading_offset)
    assert best_mode(manager, pursuer, target) == expected


def test_in_front_of_target_is_not_a_sensor_mode(manager):
    target = pose(100.0, 50.0, 0.0)
    pursuer = pose(103.0, 50.0, 180.0)
    assert best_mode(manager, pursuer, target) == 1


def test_uncertainty_wider_than_camera_zone_stays_acoustic(manager):
    target = pose(100.0, 50.0, 0.0)
    pursuer = pose(97.5, 50.0, 0.0)   # inside the 3.5 m camera sector, heading growth included
    assert best_mode(manager, pursuer, target) == 3
    for interval in manager.wr.intervals[:2]:
        interval.lb, interval.ub = -4.0, 4.0
    pursuer = pose(80.0, 50.0, 0.0)   # far enough for the heading growth to fit the sector
    assert best_mode(manager, pursuer, target) == 2


def test_box_straddling_the_target_is_no_sensor_mode(manager):
    target = pose(100.0, 50.0, 0.0)
    pursuer = pose(97.0, 50.0, 0.0)
    for interval in manager.wr.intervals[:2]:
        interval.lb, interval.ub = -4.0, 4.0
    assert best_mode(manager, pursuer, target) == 1


@pytest.mark.parametrize('distance', [3.0, 20.0, 50.0])
def test_box_covers_the_heading_uncertainty(manager, distance):
    # pursuer 'distance' behind and a bit to the side of a target heading 30 deg
    target = pose(100.0, 50.0, 30.0)
    t = math.radians(30.0)
    pursuer = pose(100.0 - distance * math.cos(t) + 1.0, 50.0 - distance * math.sin(t), 10.0)
    manager.xp_chap, manager.xt_chap = pursuer, target
    box = manager.pursuer_box_in_target_frame(manager.relative_position())
    xr = manager.relative_position()
    psi_r = math.radians(30.0 - 10.0)
    k = math.radians(manager.k_psi)
    for e in [-k, -k / 2, 0.0, k / 2, k]:
        c, s = math.cos(psi_r + e), math.sin(psi_r + e)
        x, y = -xr[0] * c - xr[1] * s, xr[0] * s - xr[1] * c
        assert box[0][0] <= x <= box[0][1] and box[1][0] <= y <= box[1][1], (distance, e)


def test_depth_offset_does_not_change_sector_membership():
    # 0.35 m derrière la cible, 0.17 m plus bas ou plus haut : 26 deg de l'axe,
    # dans un secteur de 60 deg dans les deux cas.
    import setLib
    sector = [[-1, 0, 0], 5.0, math.radians(60.0)]
    assert setLib.isPointIncludedInSphericalSector([-0.354, 0.0, -0.17], sector)
    assert setLib.isPointIncludedInSphericalSector([-0.354, 0.0, 0.17], sector)
    # 70 deg sous l'axe : dehors, même si la composante z est positive.
    assert not setLib.isPointIncludedInSphericalSector([-0.1, 0.0, 0.3], sector)


def test_point_estimate_baseline_switches_on_the_box_centre(manager):
    # Boîte de ±4 m centrée à 3 m derrière la cible : la méthode reste en
    # mode 1 (la boîte chevauche la cible), la baseline ne regarde que le
    # centre, dans le secteur caméra, et passe en mode 3.
    manager.xp_chap, manager.xt_chap = pose(97.0, 50.0, 0.0), pose(100.0, 50.0, 0.0)
    for interval in manager.wr.intervals[:2]:
        interval.lb, interval.ub = -4.0, 4.0
    box = manager.pursuer_box_in_target_frame(manager.relative_position())
    assert manager.select_mode(box) == 1
    manager.point_estimate = True
    assert manager.select_mode(box) == 3


def test_docking_set_keeps_optical_mode_near_contact(manager):
    # At the docking pose the box touches the apex of the optical cone and
    # leaves D2; with a fresh camera measurement and the box inside D_f, the
    # manager keeps the optical mode instead of falling back.
    import time
    box = [[-0.92, -0.18], [-0.37, 0.37], [-0.25, 0.25]]
    assert not manager.Dks[3].isBoxIncluded(box)
    manager.mode.data = 3
    manager.last_camera_time = time.time()
    assert manager.keep_optical(box)
    manager.last_camera_time = time.time() - 10.0      # camera lost
    assert not manager.keep_optical(box)
    manager.last_camera_time = time.time()
    assert not manager.keep_optical([[-0.92, 0.05], [-0.37, 0.37], [-0.25, 0.25]])  # ahead of the target
    manager.mode.data = 2                                 # never entered optically
    assert not manager.keep_optical(box)

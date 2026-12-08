"""Set-membership replanning criterion of the dead-reckoning guidance.

The GVA goal and path are kept in the target frame: the path is translated
with the target. They stay valid while the target heading (+/- k_psi) is within
the 10 deg GVA proved W_in for, and the pursuer is not surely out of the tube
of radius path_tolerance around the translated path (its whole box,
position +/- wr, outside it).

OLD (GVA): the mode-1 guidance no longer uses a GVA path, so these tests of
its replanning criterion are skipped. They come back with the GVA commit if
it is reverted.
"""

import math

import numpy as np
import pytest
import rclpy
from geometry_msgs.msg import Pose

from bluerov_simu_multi_mode.dead_reckoning_guidance import AbsoluteGuidance

pytestmark = pytest.mark.skip(reason='OLD (GVA): mode 1 now aims at a point, no GVA path')


def pose(x, y, psi_deg=0.0):
    p = Pose()
    p.position.x, p.position.y = float(x), float(y)
    p.orientation.z = math.sin(math.radians(psi_deg) / 2.0)
    p.orientation.w = math.cos(math.radians(psi_deg) / 2.0)
    return p


@pytest.fixture
def guidance():
    rclpy.init()
    node = AbsoluteGuidance()
    # straight path along x, from (0, 0) to (60, 0)
    xs = np.linspace(0.0, 60.0, 121)
    node.path = np.column_stack((xs, np.zeros_like(xs), np.zeros_like(xs)))
    node.xt_plan = pose(62.0, 0.0)
    node.xt_chap = pose(62.0, 0.0)
    node.xp_chap = pose(10.0, 0.5)
    node.wr_xy = 0.1
    yield node
    node.destroy_node()
    rclpy.shutdown()


def test_unchanged_situation_keeps_the_plan(guidance):
    assert guidance.plan_still_valid()[0]


def test_target_heading_change_replans(guidance):
    guidance.xt_chap = pose(62.0, 0.0, 9.0)      # 9 + k_psi 2 > 10 deg
    assert not guidance.plan_still_valid()[0]


def test_heading_within_tolerance_keeps_the_plan(guidance):
    guidance.xt_chap = pose(62.0, 0.0, 7.0)      # 7 + k_psi 2 <= 10 deg
    assert guidance.plan_still_valid()[0]


def test_moving_target_carries_the_path_without_replanning(guidance):
    guidance.xt_chap = pose(72.0, 5.0)           # target moved 10 m ahead, 5 m aside
    guidance.xp_chap = pose(40.0, 5.5)           # pursuer on the translated path
    assert guidance.plan_still_valid()[0]
    path = guidance.current_path()
    assert path[-1, 0] == pytest.approx(70.0) and path[-1, 1] == pytest.approx(5.0)


def test_pursuer_off_the_path_replans(guidance):
    guidance.xp_chap = pose(30.0, 3.0)
    assert not guidance.plan_still_valid()[0]


def test_replans_only_when_surely_off_the_path(guidance):
    guidance.xp_chap = pose(30.0, 3.0)
    guidance.wr_xy = 0.5            # whole box beyond 2 m: surely off
    assert not guidance.plan_still_valid()[0]
    guidance.wr_xy = 1.0            # box reaches back into the tube: keep
    assert guidance.plan_still_valid()[0]

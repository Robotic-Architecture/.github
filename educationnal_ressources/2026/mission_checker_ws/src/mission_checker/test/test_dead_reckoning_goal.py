"""Mode 1 aims at the centre of the largest ball inside the acoustic sector.

The sector has its apex on the target, axis behind it, radius R and half
angle alpha: that centre is at d = R / (1 + sin alpha) behind the target, and
the ball radius is d sin alpha. The goal follows the target and the final
heading is the target heading.
"""

import math

import pytest
import rclpy
from geometry_msgs.msg import Pose

from bluerov_simu_multi_mode.dead_reckoning_guidance import AbsoluteGuidance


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
    node.mode.data = node.node_mode
    node.xp_chap, node.is_xp_chap_initialized = pose(0.0, 0.0), True
    sent = {}
    node.pub.publish = lambda msg: sent.__setitem__('xp_', msg)
    node.pub_final.publish = lambda msg: sent.__setitem__('final', msg)
    node.sent = sent
    yield node
    node.destroy_node()
    rclpy.shutdown()


def heading(p):
    return math.degrees(2.0 * math.atan2(p.orientation.z, p.orientation.w))


@pytest.mark.parametrize('psi_t', [0.0, 90.0, -135.0])
def test_goal_is_behind_the_target_in_its_axis(guidance, psi_t):
    guidance.xt_chap, guidance.is_xt_chap_initialized = pose(65.0, 5.0, psi_t), True
    guidance.guidance_path_callback()
    d = 60.0 / (1.0 + math.sin(math.radians(60.0)))
    final = guidance.sent['final']
    assert final.position.x == pytest.approx(65.0 - d * math.cos(math.radians(psi_t)))
    assert final.position.y == pytest.approx(5.0 - d * math.sin(math.radians(psi_t)))
    assert heading(final) == pytest.approx(psi_t)


def test_goal_ball_is_inside_the_acoustic_sector():
    import setLib
    R, alpha = 60.0, math.radians(60.0)
    d = R / (1.0 + math.sin(alpha))
    rho = d * math.sin(alpha) * 0.999
    sector = [[-1, 0, 0], R, alpha]
    for p in ([-d - rho, 0, 0], [-d + rho, 0, 0], [-d, rho, 0], [-d, 0, -rho]):
        assert setLib.isPointIncludedInSphericalSector(p, sector), p


def test_goal_follows_a_moving_target(guidance):
    guidance.xt_chap, guidance.is_xt_chap_initialized = pose(65.0, 5.0), True
    guidance.guidance_path_callback()
    x0 = guidance.sent['final'].position.x
    guidance.xt_chap = pose(70.0, 5.0)
    guidance.guidance_path_callback()
    assert guidance.sent['final'].position.x == pytest.approx(x0 + 5.0)


def test_en_route_heading_points_at_the_goal(guidance):
    guidance.xt_chap, guidance.is_xt_chap_initialized = pose(65.0, 40.0), True
    guidance.guidance_path_callback()
    g = guidance.sent['xp_']
    assert heading(g) == pytest.approx(math.degrees(math.atan2(g.position.y, g.position.x)))


def test_near_the_target_the_goal_is_the_camera_ball(guidance):
    # À 2 m derrière la cible : but à 1.88 m derrière elle, pas à 32 m, et
    # cap final celui de la cible (pas de demi-tour).
    guidance.xp_chap = pose(63.0, 5.0)
    guidance.xt_chap, guidance.is_xt_chap_initialized = pose(65.0, 5.0), True
    guidance.guidance_path_callback()
    d = 3.5 / (1.0 + math.sin(math.radians(60.0)))
    final = guidance.sent['final']
    assert final.position.x == pytest.approx(65.0 - d)
    assert heading(final) == pytest.approx(0.0)
    assert abs(final.position.x - 63.0) < 3.0      # dans le rayon de capture du contrôle


def test_beyond_camera_range_the_goal_is_the_acoustic_ball(guidance):
    guidance.xp_chap = pose(59.0, 5.0)
    guidance.xt_chap, guidance.is_xt_chap_initialized = pose(65.0, 5.0), True
    guidance.guidance_path_callback()
    assert guidance.sent['final'].position.x == pytest.approx(65.0 - 60.0 / (1.0 + math.sin(math.radians(60.0))))


def test_within_acoustic_range_the_heading_faces_the_target(guidance):
    # Poursuiveur sur le côté de la cible, à 37 m : il regarde la cible (et
    # non son point, 32 m derrière elle), comme en mode acoustique.
    guidance.xp_chap = pose(65.0 - 27.0, 5.0 + 26.0)
    guidance.xt_chap, guidance.is_xt_chap_initialized = pose(65.0, 5.0, 90.0), True
    guidance.guidance_path_callback()
    assert heading(guidance.sent['xp_']) == pytest.approx(math.degrees(math.atan2(-26.0, 27.0)))

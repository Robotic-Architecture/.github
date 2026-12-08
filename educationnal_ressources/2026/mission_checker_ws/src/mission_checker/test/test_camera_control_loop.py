"""Camera control: one pass of the loop with a measurement, and the lost-marker stop."""

import math

import pytest
import rclpy
from geometry_msgs.msg import Pose

from bluerov_simu_multi_mode.camera_control import RelativeControl


def pose(x, y, z=0.0, psi_deg=0.0):
    p = Pose()
    p.position.x, p.position.y, p.position.z = float(x), float(y), float(z)
    p.orientation.z = math.sin(math.radians(psi_deg) / 2.0)
    p.orientation.w = math.cos(math.radians(psi_deg) / 2.0)
    return p


@pytest.fixture
def control():
    rclpy.init()
    node = RelativeControl()
    node.mode.data = node.node_mode
    sent = []
    node.pub_control.publish = sent.append
    node.sent = sent
    node.guidance_callback(pose(0.18, 0.0))
    node.xp_callback(pose(0.0, 0.0, 5.0))
    node.xt_callback(pose(0.6, 0.0, 5.0))
    yield node
    node.destroy_node()
    rclpy.shutdown()


def test_measurement_produces_a_wrench(control):
    control.navigation_callback(pose(1.0, 0.2, 0.0))
    w = control.sent[-1].wrench
    assert w.force.x > 0.0          # marqueur loin devant : on avance
    assert w.force.y > 0.0          # marqueur à droite : on va à droite
    assert control.last_sway_force == pytest.approx(w.force.y)


def test_lost_marker_stops_and_keeps_sway(control, monkeypatch):
    control.navigation_callback(pose(0.5, 0.2, 0.0))
    sway = control.sent[-1].wrench.force.y
    t = control.last_measure_time
    monkeypatch.setattr('bluerov_simu_multi_mode.camera_control.time.time', lambda: t + 1.0)
    control.watchdog_callback()
    w = control.sent[-1].wrench
    assert w.force.y == pytest.approx(sway)
    assert abs(w.force.x) < 1.0     # vitesse nulle visée, robot déjà arrêté


def test_heave_uses_navigation_depths(control):
    control.xt_callback(pose(0.6, 0.0, 5.2))   # cible 0.2 m plus profonde (NED)
    control.navigation_callback(pose(0.8, 0.0, -0.3))   # la caméra dirait l'inverse
    assert control.sent[-1].wrench.force.z > 0.0        # on descend


def test_target_velocity_feedforward(control, monkeypatch):
    # Cible à 0.2 m/s vers +x, poursuiveur cap 0 : consigne sol = 0.2 + relative.
    from bluerov_simu_multi_mode.camera_control import TargetVelocity
    tv = TargetVelocity(gain=1.0)
    tv.update(0.0, 0.0, 0.0)
    tv.update(0.2, 0.0, 1.0)
    assert tv.along(0.0) == pytest.approx(0.2)
    assert tv.along(math.pi / 2) == pytest.approx(0.0, abs=1e-12)
    control.target_velocity = tv
    assert control.ground_speed_ref(0.05) == pytest.approx(0.25)
    assert control.ground_speed_ref(2.0) == pytest.approx(control.v_total_max)


def test_fixed_target_changes_nothing(control):
    assert control.ground_speed_ref(0.05) == pytest.approx(0.05)


def test_sway_is_damped_by_the_navigation_rate(control):
    control.navigation_callback(pose(0.5, 0.0, 0.0))
    still = control.sent[-1].wrench.force.y
    control.v_hat = 0.2                          # déjà en train d'aller à droite
    control.navigation_callback(pose(0.5, 0.0, 0.0))
    assert control.sent[-1].wrench.force.y < still - 5.0


def test_speed_feedforward_on_water_speed(control):
    # Courant de face 0.35 m/s : à 0.5 m/s sol, la poussée de bumpless donne
    # c_hat, et une baisse de consigne ôte la traînée à la vitesse dans l'eau.
    control.u_hat = 0.5
    control.last_surge_cmd = control.drag(0.85)
    control.bumpless_speed()
    assert control.c_hat == pytest.approx(0.35, abs=1e-6)
    drop = control.speed_force(0.5, 0.1) - control.speed_force(0.4, 0.1)
    assert drop > control.drag(0.85) - control.drag(0.75) - 1.0


def test_inverse_drag(control):
    for u in (-0.4, 0.0, 0.3, 1.1):
        assert control.inverse_drag(control.drag(u)) == pytest.approx(u)

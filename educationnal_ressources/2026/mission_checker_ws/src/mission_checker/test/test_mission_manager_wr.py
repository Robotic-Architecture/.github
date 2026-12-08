"""wr update rule (set-membership).

wr[0:2] is the uncertainty on the target position, in the dead-reckoning
frame. It starts at +/- c_target (the target is within c_target of its
planned path x*(t), which xt_chap is). Prediction: it grows by
(k_dr + k_target) * dt. In acoustic mode a new acoustic
measurement, in camera mode a new camera measurement, is intersected with it:
the measurement box is +/- r * tan(k_theta_usbl) (acoustic) or +/- k_cam
(camera) in the pursuer frame, i.e. (|cos psi| + |sin psi|) times that in the
dead-reckoning frame. An empty intersection keeps the hull of both boxes.
"""

import math

import numpy as np
import pytest
import rclpy
from geometry_msgs.msg import Pose

from bluerov_simu_multi_mode.mission_manager import MissionManager


def pose(x, y, psi_deg=0.0):
    p = Pose()
    p.position.x, p.position.y = float(x), float(y)
    p.orientation.z = math.sin(math.radians(psi_deg) / 2.0)
    p.orientation.w = math.cos(math.radians(psi_deg) / 2.0)
    return p


def growth(node, dt):
    return dt * (node.k_dr + node.k_target)


def compass(node, v):
    # rotation of the measured vector v by the pursuer heading error k_psi
    return 2.0 * math.hypot(*v) * math.sin(math.radians(node.k_psi) / 2.0)


def half_widths(node):
    return [(i.ub - i.lb) / 2.0 for i in node.wr.intervals[:2]]


ROT = abs(math.cos(math.radians(30.0))) + abs(math.sin(math.radians(30.0)))  # pursuer heading 30 deg


@pytest.fixture
def manager():
    rclpy.init()
    node = MissionManager()
    node.xp_chap = pose(0.0, 0.0, 30.0)
    node.xt_chap = pose(40.0, 10.0)
    # sensors at the vehicle centres: the update rule alone
    node.camera_mount_x = node.marker_mount_x = 0.0
    node.usbl_mount_x = node.usbl_target_mount_x = 0.0
    yield node
    node.destroy_node()
    rclpy.shutdown()


@pytest.mark.parametrize('mode', [1, 2, 3])
def test_no_measurement_diverges(manager, mode):
    manager.mode.data = mode
    manager.update_wr(100.0)
    # La part de la cible est bornée par c_target : seule la dérive de
    # l'estime (k_dr t) s'ajoute (cap_offset_box).
    assert half_widths(manager) == pytest.approx([manager.c_target + manager.k_dr * 100] * 2)


def test_acoustic_measurement_in_acoustic_mode_resets(manager):
    manager.mode.data = 2
    manager.update_wr(5000.0)
    manager.acoustic_callback(pose(30.0, 40.0))
    manager.update_wr(1.0)
    expected = ROT * 50.0 * math.tan(math.radians(manager.k_theta_usbl)) + compass(manager, (30.0, 40.0))
    assert half_widths(manager) == pytest.approx([expected] * 2)
    manager.update_wr(10.0)  # consumed: diverges again
    assert half_widths(manager) == pytest.approx([expected + growth(manager, 10)] * 2)


def test_camera_measurement_in_camera_mode_resets(manager):
    manager.mode.data = 3
    manager.update_wr(5000.0)
    manager.camera_callback(pose(2.0, 0.5))
    manager.update_wr(1.0)
    assert half_widths(manager) == pytest.approx([ROT * manager.k_cam + compass(manager, (2.0, 0.5))] * 2)


@pytest.mark.parametrize('mode, callback', [
    (1, 'acoustic_callback'), (3, 'acoustic_callback'),
    (1, 'camera_callback'), (2, 'camera_callback'),
])
def test_measurement_from_another_mode_is_ignored(manager, mode, callback):
    manager.mode.data = mode
    before = manager.relative_position()
    getattr(manager, callback)(pose(2.0, 0.5))
    manager.update_wr(100.0)
    assert half_widths(manager) == pytest.approx([manager.c_target + manager.k_dr * 100] * 2)
    assert manager.relative_position() == pytest.approx(before)


def test_measurement_reanchors_target_estimate(manager):
    manager.mode.data = 2
    manager.update_wr(5000.0)          # wide prior: the measurement decides
    measured = np.array([12.0, -3.0])
    manager.acoustic_callback(pose(*measured))
    manager.update_wr(1.0)
    assert manager.relative_position()[:2] == pytest.approx(measured)
    # the pursuer moves: the estimate follows by dead reckoning
    manager.xp_chap = pose(5.0, 0.0, 30.0)
    psi = math.radians(30.0)
    shift = np.array([5.0 * math.cos(psi), -5.0 * math.sin(psi)])
    assert manager.relative_position()[:2] == pytest.approx(measured - shift)


def target_box(node):
    return [(node.xt_offset[i] + node.wr.intervals[i].lb, node.xt_offset[i] + node.wr.intervals[i].ub)
            for i in range(2)]


def test_measurement_only_shrinks_the_predicted_set(manager):
    manager.mode.data = 2
    manager.update_wr(20.0)                       # predicted set: +/- (c_target + 20 (k_dr + k_target))
    before = target_box(manager)
    xr = manager.relative_position()
    manager.acoustic_callback(pose(xr[0] + 0.5, xr[1]))  # measurement 0.5 m off
    manager.update_wr(0.1)
    after = target_box(manager)
    # La prédiction du pas (0.1 s) précède la correction : au plus k dt de plus.
    g = (manager.k_dr + manager.k_target)*0.1
    for (b_lb, b_ub), (a_lb, a_ub) in zip(before, after):
        assert b_lb - g - 1e-9 <= a_lb <= a_ub <= b_ub + g + 1e-9


def test_incompatible_measurement_keeps_the_hull_of_both(manager):
    manager.mode.data = 2
    manager.elapsed = 1e4    # borne c_target + k_dr t hors jeu : on teste l'enveloppe seule
    manager.update_wr(1.0)                        # predicted set: +/- (c_target + k_dr + k_target)
    before = target_box(manager)
    xr = manager.relative_position()
    manager.acoustic_callback(pose(xr[0] + 5.0, xr[1]))
    manager.update_wr(0.1)
    h = math.hypot(xr[0] + 5.0, xr[1]) * math.tan(math.radians(manager.k_theta_usbl))
    measured = manager.measurement_box(pose(xr[0] + 5.0, xr[1]), h, 0.0, 0.0)
    after = target_box(manager)
    for i in range(2):   # the hull contains the prediction and the measurement
        assert after[i][0] <= min(before[i][0], measured[0][i]) + 1e-9
        assert after[i][1] >= max(before[i][1], measured[1][i]) - 1e-9


def test_camera_measurement_goes_from_camera_to_marker(manager):
    # pursuer and target both heading 0, target 3 m ahead (centre to centre):
    # the camera (0.178 m ahead of the pursuer centre) sees the marker
    # (0.213 m behind the target centre) at 3 - 0.178 - 0.213 m
    manager.camera_mount_x, manager.marker_mount_x = 0.178, -0.213
    manager.xp_chap, manager.xt_chap = pose(0.0, 0.0), pose(3.0, 0.0)
    manager.psi_t0 = 0.0
    manager.mode.data = 3
    manager.update_wr(100.0)          # wide prior: the measurement decides
    manager.camera_callback(pose(3.0 - 0.178 - 0.213, 0.0))
    manager.update_wr(0.1)
    assert manager.relative_position()[:2] == pytest.approx([3.0, 0.0], abs=1e-6)


def test_stale_measurement_covers_the_rotation_since(manager):
    # Le poursuiveur a tourné de 30 deg à 0 deg depuis la mesure, prise à
    # 30 deg : la cible vue à 30 m droit devant est à (30 cos30, 30 sin30)
    # dans le repère dead-reckoning (cible en (40, 10) ici, peu importe).
    import time as _t
    now = _t.time()
    manager.xp_chap = pose(0.0, 0.0, 0.0)
    rel = (0.0 - 40.0, 0.0 - 10.0)          # poursuiveur - cible, immobiles
    manager.xp_history.extend([(now - 1.0, *rel, math.radians(30.0)), (now, *rel, 0.0)])
    lb, ub = manager.measurement_box(pose(30.0, 0.0), 0.1, 0.0, 0.0)
    true = (30 * math.cos(math.radians(30.0)) - 40.0, 30 * math.sin(math.radians(30.0)) - 10.0)
    assert lb[0] <= true[0] <= ub[0] and lb[1] <= true[1] <= ub[1]


def test_still_pursuer_keeps_the_measurement_box(manager):
    lb, ub = manager.measurement_box(pose(30.0, 0.0), 0.1, 0.0, 0.0)
    assert (ub - lb) / 2.0 == pytest.approx([ROT * 0.1 + compass(manager, (30.0, 0.0))] * 2)


def test_moving_together_adds_nothing(manager):
    # Poursuiveur et cible ont avancé ensemble de 0.3 m depuis la mesure :
    # le relatif n'a pas bougé, la boîte de mesure non plus.
    import time as _t
    now = _t.time()
    manager.xp_chap = pose(0.3, 0.0, 30.0)
    manager.xt_chap = pose(40.3, 10.0)
    rel = (0.3 - 40.3, 0.0 - 10.0)
    manager.xp_history.extend([(now - 1.0, *rel, math.radians(30.0)), (now, *rel, math.radians(30.0))])
    lb, ub = manager.measurement_box(pose(30.0, 0.0), 0.1, 0.0, 0.0)
    assert (ub - lb) / 2.0 == pytest.approx([ROT * 0.1 + compass(manager, (30.0, 0.0))] * 2)


def test_corrected_target_carries_the_measurement_offset(manager):
    # After a measurement, the target estimate the guidance aims from is
    # xt_chap + xt_offset, and it stays so after a fall-back to q0.
    sent = []
    manager.xt_corrected_pub.publish = sent.append
    manager.mode.data = 2
    manager.update_wr(5000.0)
    manager.acoustic_callback(pose(12.0, -3.0))
    manager.update_wr(1.0)
    manager.publish_corrected_target()
    off = manager.xt_offset
    assert sent[-1].position.x == pytest.approx(manager.xt_chap.position.x + off[0])
    assert sent[-1].position.y == pytest.approx(manager.xt_chap.position.y + off[1])
    manager.mode.data = 1
    manager.update_wr(10.0)
    manager.publish_corrected_target()
    assert sent[-1].position.x == pytest.approx(manager.xt_chap.position.x + off[0])


def test_optical_measurements_follow_a_drifting_estimate(manager):
    # Une mesure caméra à chaque pas, la même (vrais véhicules immobiles),
    # pendant que la navigation du poursuiveur dérive de 0.9 k_dr : l'écart
    # o (repère dead-reckoning) dérive d'autant et doit rester dans la boîte.
    # Sans prédiction aux pas de mesure, la boîte ne pouvait que rétrécir et
    # finissait par la perdre.
    manager.mode.data = 3
    manager.update_wr(0.1)
    xr = manager.relative_position()
    drift = 0.0
    for _ in range(600):                           # 60 s à 10 Hz
        manager.xp_chap.position.y += 0.9*manager.k_dr*0.1
        drift += 0.9*manager.k_dr*0.1
        manager.camera_callback(pose(xr[0], xr[1]))
        manager.update_wr(0.1)
        (x_lb, x_ub), (y_lb, y_ub) = target_box(manager)
        assert x_lb - 1e-9 <= 0.0 <= x_ub + 1e-9
        assert y_lb - 1e-9 <= drift <= y_ub + 1e-9


def test_new_sensor_mode_waits_for_its_first_measurement(manager, monkeypatch):
    clock = {'t': 100.0}
    monkeypatch.setattr('bluerov_simu_multi_mode.mission_manager.time.time', lambda: clock['t'])
    manager.mode.data = 2
    manager.mode_entered_at = 100.0
    clock['t'] = 100.5
    assert manager.awaiting_first_measurement()          # pas encore de mesure USBL
    manager.acoustic_callback(pose(30.0, 0.0))
    assert not manager.awaiting_first_measurement()      # mesurée : règle normale
    manager.last_acoustic_time = None
    clock['t'] = 102.0
    assert not manager.awaiting_first_measurement()      # délai dépassé : repli permis


def test_raw_estimate_replaces_the_target_estimate(manager):
    # Baseline sans fusion : la boîte devient celle de la mesure, l'estimée
    # de la cible son centre, même hors de la prédiction.
    manager.raw_estimate = True
    manager.mode.data = 2
    manager.update_wr(1.0)
    xr = manager.relative_position()
    manager.acoustic_callback(pose(xr[0] + 5.0, xr[1]))
    manager.update_wr(0.1)
    h = math.hypot(xr[0] + 5.0, xr[1]) * math.tan(math.radians(manager.k_theta_usbl))
    m_lb, m_ub = manager.measurement_box(pose(xr[0] + 5.0, xr[1]), h, 0.0, 0.0)
    for i, (lb, ub) in enumerate(target_box(manager)):
        assert lb == pytest.approx(m_lb[i]) and ub == pytest.approx(m_ub[i])


def test_target_part_of_the_box_is_capped(manager):
    # Longue estime : la part de la cible ne dépasse pas c_target, seule la
    # dérive de l'estime (k_dr t) grandit.
    manager.mode.data = 1
    for _ in range(1000):                          # 100 s
        manager.update_wr(0.1)
    half = [(i.ub - i.lb) / 2.0 for i in manager.wr.intervals[:2]]
    cap = manager.c_target + manager.k_dr * 100.0
    assert all(h <= cap + 1e-6 for h in half)
    assert all(h < manager.c_target + (manager.k_dr + manager.k_target) * 100.0 for h in half)


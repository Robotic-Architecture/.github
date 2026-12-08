"""Camera guidance: approach steps after the pre-docking pose."""

import pytest
import rclpy
from geometry_msgs.msg import Pose

from bluerov_simu_multi_mode import camera_guidance
from bluerov_simu_multi_mode.camera_guidance import RelativeGuidance


@pytest.fixture
def guidance(monkeypatch):
    rclpy.init()
    node = RelativeGuidance()
    node.x_goal = node.goals[0] = 0.35
    node.mode.data = node.node_mode
    node.pub.publish = lambda msg: None
    clock = {'t': 0.0}
    monkeypatch.setattr(camera_guidance.time, 'time', lambda: clock['t'])
    node.clock = clock
    yield node
    node.destroy_node()
    rclpy.shutdown()


def see(node, x, y=0.0):
    p = Pose()
    p.position.x, p.position.y = x, y
    node.camera_callback(p)


def run(node, seconds, x):
    for _ in range(int(seconds / 0.1)):
        node.clock['t'] += 0.1
        see(node, x)
        node.guidance_callback()


def test_steps_advance_after_hold(guidance):
    run(guidance, 5.5, 0.35)
    assert guidance.x_goal == pytest.approx(0.30)
    run(guidance, 5.5, 0.30)
    assert guidance.x_goal == pytest.approx(0.25)


def test_step_not_held_returns_to_last_held(guidance):
    run(guidance, 5.5, 0.35)
    run(guidance, guidance.step_timeout_s + 1.0, 0.36)   # n'avance pas
    assert guidance.x_goal == pytest.approx(0.35)
    assert guidance.steps_done

"""Each node reads the sensor parameters main.launch.py gives it.

For every node listed in main.launch.py's SENSOR_PARAMS, the node is built
with those parameters (scaled, so that a node silently keeping its own default
fails) and every value must land in the node attribute of the same name.
"""

import importlib.util
import pathlib

import pytest
import rclpy

from bluerov_simu_multi_mode.acoustic_guidance import AcousticGuidance
from bluerov_simu_multi_mode.camera_guidance import RelativeGuidance
from bluerov_simu_multi_mode.dead_reckoning_guidance import AbsoluteGuidance
from bluerov_simu_multi_mode.mission_manager import MissionManager

LAUNCH_FILE = pathlib.Path(__file__).parents[1] / 'launch' / 'main.launch.py'
NODE_CLASSES = {
    'acoustic_guidance': AcousticGuidance,
    'camera_guidance': RelativeGuidance,
    'dead_reckoning_guidance': AbsoluteGuidance,
    'mission_manager': MissionManager,
}


def load_launch_module():
    spec = importlib.util.spec_from_file_location('main_launch', LAUNCH_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SENSOR_PARAMS = load_launch_module().SENSOR_PARAMS


def build_node(cls, params):
    args = ['--ros-args']
    for name, value in params.items():
        args += ['-p', f'{name}:={value!r}']
    rclpy.init(args=args)
    return cls()


def test_every_launched_node_is_covered():
    assert set(SENSOR_PARAMS) <= set(NODE_CLASSES)


def test_shared_names_have_one_value():
    seen = {}
    for params in SENSOR_PARAMS.values():
        for name, value in params.items():
            assert seen.setdefault(name, value) == value, name


@pytest.mark.parametrize('node_name', sorted(SENSOR_PARAMS))
def test_node_reads_launch_values(node_name):
    params = {k: [x * 1.5 + 0.25 for x in v] if isinstance(v, list) else v * 1.5 + 0.25
              for k, v in SENSOR_PARAMS[node_name].items()}
    node = build_node(NODE_CLASSES[node_name], params)
    try:
        for name, value in params.items():
            assert node.has_parameter(name), f'{node_name} does not declare {name}'
            assert getattr(node, name) == pytest.approx(value), name
    finally:
        node.destroy_node()
        rclpy.shutdown()

"""Docking success criterion of guarantee_check, and its launch values."""

import importlib.util
import pathlib

import pytest

LAUNCH_FILE = pathlib.Path(__file__).parents[1] / 'launch' / 'main.launch.py'
gc = pytest.importorskip('bluerov_simu_multi_mode.guarantee_check')  # needs lotusim_msgs


def launch_module():
    spec = importlib.util.spec_from_file_location('main_launch', LAUNCH_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_launch_and_node_defaults_agree():
    assert launch_module().DOCKING_CRITERIA == gc.DOCKING_CRITERIA


def test_camera_goal_puts_the_rod_in_the_docking_window():
    launch = launch_module()
    c = launch.DOCKING_CRITERIA
    centre = launch.CAMERA_GOAL['x_goal'] + launch.MOUNTS['camera_mount_x'] - launch.MOUNTS['marker_mount_x']
    assert c['min_gap'] <= centre - c['contact_distance'] <= c['max_gap']


@pytest.mark.parametrize('true, dpsi, expected', [
    ((-0.57, 0.0, 0.0), 0.0, True),      # tige 5 cm derrière, alignée
    ((-0.522, 0.0, 0.0), 0.0, True),     # au contact de l'entonnoir
    ((-0.63, 0.0, 0.0), 0.0, False),     # 11 cm derrière : trop loin
    ((-0.50, 0.0, 0.0), 0.0, False),     # déjà dans l'entonnoir (interpénétration)
    ((-0.57, 0.05, 0.0), 0.0, True),     # 5 cm de côté, dans l'entonnoir
    ((-0.57, 0.05, 0.04), 0.0, False),   # 6.4 cm hors axe : à côté
    ((-0.57, 0.0, 0.0), 6.0, False),     # cap à 6 deg
    ((0.57, 0.0, 0.0), 0.0, False),      # devant la cible
])
def test_docked(true, dpsi, expected):
    # Géométrie du critère, avec la fenêtre d'insertion (tige 0-10 cm).
    insertion = {**gc.DOCKING_CRITERIA, 'min_gap': 0.0, 'max_gap': 0.10}
    assert gc.docked(true, dpsi, insertion) is expected


@pytest.mark.parametrize('true, expected', [
    ((-0.691, 0.0, 0.0), True),     # premier palier : 0.30 m caméra -> marqueur
    ((-0.62, 0.0, 0.0), False),     # trop près pour ce critère
    ((-0.76, 0.0, 0.0), False),     # trop loin (pré-pose 0.35 m de Titouan)
])
def test_pre_docking_pose(true, expected):
    assert gc.docked(true, 0.0, gc.DOCKING_CRITERIA) is expected

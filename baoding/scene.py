"""Two unconnected free bodies on the Wuji Hand 2.1 right-hand MJCF."""

from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parent
STEP = 0.002
HZ = 500
N = 20
RADIUS = 0.020
MASS = 0.021
TILT = -0.08
C, S = np.cos(TILT), np.sin(TILT)
R = np.array([[C, 0, S], [0, 1, 0], [-S, 0, C]])  # palm-aligned frame to world
MIDDLE = np.array([-0.114, -0.002, 0.052])
LABELS = ("amber", "azure")


def build(*, friction=0.58, mass=MASS, timestep=STEP, self_time=None, ball_time=0.007):
    path = ROOT.parent / "assets/wuji/mjcf/right.xml"
    tree = ET.parse(path)
    compiler = tree.find("compiler")
    compiler.set("meshdir", str((path.parent / compiler.get("meshdir")).resolve()))
    tree.find("option").set("timestep", str(timestep))
    world = tree.find("worldbody")
    w, s = np.cos(TILT / 2), np.sin(TILT / 2)
    world.find("body").set("quat", f"{w - s} {w + s} {w + s} {w - s}")
    for name, y, color in zip(LABELS, (0.021, -0.021), ("1 .38 .04 1", ".02 .46 1 1")):
        pos = R @ (MIDDLE + [0, y, 0])
        obj = ET.SubElement(world, "body", name=name, pos=" ".join(map(str, pos)))
        ET.SubElement(obj, "freejoint")
        ET.SubElement(
            obj,
            "geom",
            type="sphere",
            name=name,
            size=str(RADIUS),
            mass=str(mass),
            priority="1",
            solref=f"{ball_time} 1",
            friction=f"{friction} .005 .0001",
            rgba=color,
        )
    m = mj.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))
    if self_time is not None:
        m.geom_solref[:-2, 0] = self_time
    assert m.nu == N and m.nq == 34 and m.nv == 32
    assert [m.geom(g).name for g in (m.ngeom - 2, m.ngeom - 1)] == list(LABELS)
    assert np.all(m.actuator_trnid[:, 0] == np.arange(N)) and not m.neq
    return m


def release(m, d, delta=(0.0, 0.0, 0.0), yaw=0.0, spacing=42.0, dz=0.0):
    """The only reset, before t = 0. Units for offsets and spacing are mm, yaw in degrees."""
    mj.mj_resetData(m, d)
    mid = MIDDLE + np.asarray(delta) * 0.001
    theta = np.deg2rad(yaw)
    v = 0.0005 * np.array([-spacing * np.sin(theta), spacing * np.cos(theta), dz])
    d.qpos[20:23] = R @ (mid + v)
    d.qpos[27:30] = R @ (mid - v)
    mj.mj_forward(m, d)
    if np.any(d.contact.geom >= m.ngeom - 2):
        raise ValueError("Initial overlap")

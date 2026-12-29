"""Fixed wrists, unmodified right-hand actuators and a single unactuated rounded die."""

import xml.etree.ElementTree as ET
from itertools import product
from pathlib import Path

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
DT = 0.002
SUB = 10
HZ = 50
LEN = 6
SIDE = 0.048
RADIUS = 0.007
MASS = 0.032
START = np.array([-0.100, 0.0, 0.060])


def vertices(side=SIDE, radius=RADIUS):
    """Sample the Minkowski sum of a cube and a sphere for a single convex mesh."""
    dirs = np.array([d for d in product(range(5), repeat=3) if sum(d) == 4], float)
    octant = (side / 2 - radius) + radius * dirs / np.linalg.norm(dirs, axis=1)[:, None]
    return np.concatenate([octant * sgn for sgn in product((-1, 1), repeat=3)])


def build(side=SIDE, radius=RADIUS, mass=MASS):
    xml, quat, nu = "wuji/mjcf/right.xml", "1 1 1 1", 20
    path = ASSETS / xml
    tree = ET.parse(path)
    compiler = tree.find("compiler")
    compiler.set("meshdir", str((path.parent / compiler.get("meshdir")).resolve()))
    tree.find("option").set("timestep", str(DT))
    world = tree.find("worldbody")
    world.find("body").set("quat", quat)
    body = ET.SubElement(world, "body", name="die", pos=" ".join(map(str, START)))
    ET.SubElement(body, "freejoint", name="die_free")
    if radius > 0:
        ET.SubElement(
            tree.find("asset"),
            "mesh",
            name="rounded",
            vertex=" ".join(f"{a:.10g}" for a in vertices(side, radius).ravel()),
            inertia="convex",
        )
        geom = {"type": "mesh", "mesh": "rounded"}
    else:
        geom = {"type": "box", "size": " ".join([str(side / 2)] * 3)}
    ET.SubElement(
        body,
        "geom",
        name="die_geom",
        mass=str(mass),
        priority="1",
        solref=".006 1",
        solimp=".95 .99 .001",
        friction="1 .005 .0001",
        **geom,
    )
    m = mj.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))
    assert m.nu == nu and m.nq == nu + 7 and m.nv == nu + 6
    assert np.array_equal(m.actuator_trnid[:, 0], np.arange(nu))
    return m

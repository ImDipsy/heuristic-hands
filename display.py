"""Display geometry for the recorded die, never added to the dynamics model."""

from itertools import product
from xml.etree import ElementTree as ET

from PIL import Image

from baoding.scene import TILT
from dice.scene import ASSETS, RADIUS, SIDE, mj, np

W, H = 800, 592
I = np.eye(3)
G = mj.mjtGeom
COLORS = ["#F44635", "#FFC32B", "#2278FC", "#17D294", "#A05BFA", "#FF7021"]
PIPS = {
    1: [(0, 0)],
    2: [(-1, -1), (1, 1)],
    3: [(-1, -1), (0, 0), (1, 1)],
    4: list(product((-1, 1), repeat=2)),
}
PIPS[5] = PIPS[4] + PIPS[1]
PIPS[6] = list(product((-1, 1), (-1, 0, 1)))


def rgb(s):
    return np.array([int(s[j : j + 2], 16) for j in (1, 3, 5)]) / 255.0


def add(s, t, size, pos, col, rot=I, emit=0.025, spec=0.18):
    g = s.geoms[s.ngeom]
    mj.mjv_initGeom(
        g,
        t,
        np.array(size, float),
        np.asarray(pos, dtype=float),
        rot.flatten(),
        np.array([*col, 1], np.float32),
    )
    g.shininess = 0.34
    g.specular = spec
    g.emission = emit
    s.ngeom += 1


def paint(s, c, r):
    # Edge capsules plus three inner boxes give a polished, rounded die.
    frame = np.array([0.078, 0.10, 0.16])
    h = SIDE / 2
    a = h - RADIUS
    light = (0.97, 0.99, 1.0)
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        rot = r[:, [j, k, i]]
        add(s, G.mjGEOM_BOX, [a, a, h], c, frame, rot)
        for f, g in product((-1, 1), repeat=2):
            add(
                s,
                G.mjGEOM_CAPSULE,
                [RADIUS, a, 0],
                c + a * (f * r[:, j] + g * r[:, k]),
                frame,
                rot,
                spec=0.35,
            )
        for side in (-1, 1):
            face = (3, 2, 1)[i]
            if side < 0:
                face = 7 - face
            col = rgb(COLORS[face - 1])
            center = c + side * (h + 0.000025) * r[:, i]
            for b1, b2 in ((0.01735, 0.014), (0.014, 0.01735)):
                add(
                    s,
                    G.mjGEOM_BOX,
                    [b1, b2, 0.00013 if b1 > b2 else 0.00011],
                    center,
                    col,
                    rot,
                    emit=0.20,
                    spec=0.085,
                )
            for v, u in product((-1, 1), repeat=2):
                cc = center + 0.014 * (v * r[:, j] + u * r[:, k])
                add(
                    s,
                    G.mjGEOM_CYLINDER,
                    [0.00335, 0.000112, 0],
                    cc,
                    col,
                    rot,
                    emit=0.20,
                    spec=0.085,
                )
            for v, u in PIPS[face]:
                cc = (
                    center
                    + 0.00915 * (v * r[:, j] + u * r[:, k])
                    + side * 0.00019 * r[:, i]
                )
                rad = {1: 0.0045, 2: 0.0039, 3: 0.0034}.get(face, 0.00286)
                add(
                    s,
                    G.mjGEOM_CYLINDER,
                    [rad, 0.00008, 0],
                    cc,
                    frame if face == 2 else light,
                    rot,
                    emit=0.21,
                    spec=0.02,
                )


def display(balls):
    path = ASSETS / "wuji/mjcf/right.xml"
    w, s = np.cos(TILT / 2), np.sin(TILT / 2)
    quat = f"{w - s} {w + s} {w + s} {w - s}" if balls else "1 1 1 1"
    tree = ET.parse(path)
    comp = tree.find("compiler")
    comp.set("meshdir", str((path.parent / comp.get("meshdir")).resolve()))
    world = tree.find("worldbody")
    world.find("body").set("quat", quat)
    for pos, dir, diff, spec, shadow in [
        ("-.21 -.2 .44", ".2 .43 -1", ".71 .67 .62", ".47 .44 .42", "true"),
        (".12 .30 .30", "-.65 -.9 -.9", ".38 .45 .58", ".39 .50 .71", "false"),
        ("-.36 .08 .23", ".85 -.1 -.73", ".23 .25 .31", ".26 .30 .38", "false"),
    ]:
        ET.SubElement(
            world,
            "light",
            pos=pos,
            dir=dir,
            diffuse=diff,
            specular=spec,
            castshadow=shadow,
            cutoff="60",
            exponent="3",
            attenuation="1 0 0",
        )
    ET.SubElement(
        world,
        "geom",
        type="plane",
        name="table",
        pos="0 0 -.085",
        size="0 0 .05",
        rgba=".061 .085 .135 1",
    )
    m = mj.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))
    m.vis.global_.offwidth = W
    m.vis.global_.offheight = H
    m.vis.global_.fovy = 34
    m.vis.quality.shadowsize = 2048
    m.vis.quality.numslices = 36
    m.vis.quality.numstacks = 22
    m.vis.headlight.diffuse[:] = [0.15, 0.15, 0.16]
    m.vis.headlight.ambient[:] = [0.27, 0.29, 0.34]
    m.vis.headlight.specular[:] = [0.16, 0.16, 0.16]
    m.vis.map.zfar = 40
    m.stat.extent = 0.5
    m.stat.center[:] = [-0.095, 0, 0.02]
    opt = mj.MjvOption()
    opt.geomgroup[:] = 0
    opt.geomgroup[[0, 1]] = 1
    opt.sitegroup[:] = 0
    for mat_id in range(m.nmat):
        material = m.mat(mat_id)
        material.rgba[:3] = {
            "silver": [0.67, 0.715, 0.78],
            "green": [0.065, 0.56, 0.47],
            "metal_silver": [0.62, 0.68, 0.76],
            "matte_black": [0.16, 0.2, 0.26],
        }.get(material.name, [0.28, 0.32, 0.4])
        material.reflectance[0] = 0
        material.specular[0] = 0.35
    for i in range(m.ngeom):
        if m.geom_group[i] == 1:
            color = m.geom_rgba[i, :3]
            color[:] = [0.21, 0.26, 0.36] if max(color) < 0.04 else [0.67, 0.73, 0.81]
    cam = mj.MjvCamera()
    m.vis.map.znear = 0.02
    m.light_diffuse[:] *= 0.78
    m.light_specular[:] *= 0.58
    cam.lookat[:] = [-0.083, 0.002, 0.033]
    cam.distance, cam.azimuth, cam.elevation = (
        (0.346, 86, -68) if balls else (0.338, 95, -73)
    )
    return m, opt, cam


def frame(renderer, m, d, opt, cam, q):
    d.qpos[:] = q[:20]
    mj.mj_forward(m, d)
    renderer.update_scene(d, cam, scene_option=opt)
    sc = renderer.scene
    for j, i in enumerate(range(20, len(q), 7)):
        rot = np.empty(9)
        mj.mju_quat2Mat(rot, q[i + 3 : i + 7])
        rot = rot.reshape(3, 3)
        pos = q[i : i + 3]
        if len(q) == 27:
            paint(sc, pos, rot)
        else:
            color = ((1, 0.378, 0.028), (0.022, 0.58, 0.985))[j]
            add(sc, G.mjGEOM_SPHERE, [0.02] * 3, pos, color, rot)
            for sign in (-1, 1):
                for radius, offset in ((0.019974, 0.00256), (0.0034, 0.019728)):
                    add(
                        sc,
                        G.mjGEOM_CYLINDER,
                        [radius, 0.00039, 0],
                        pos + sign * offset * rot[:, 2],
                        (1, 0.972, 0.91),
                        rot,
                    )
    return Image.fromarray(renderer.render())

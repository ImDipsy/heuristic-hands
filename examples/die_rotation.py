"""Compare two rotations of a free cube. No hand model or renderer is needed."""

import mujoco as mj
import numpy as np

# Order the face labels by the outward normal in the cube's local frame.
# The first row is +X, +Y, +Z. The second is -X, -Y, -Z.
FACES = ((3, 2, 1), (4, 5, 6))
SCENE = """
<mujoco>
  <option gravity="0 0 0" timestep="0.002"/>
  <worldbody>
    <body name="die">
      <freejoint/>
      <geom type="box" size=".024 .024 .024" mass=".032"/>
    </body>
  </worldbody>
</mujoco>
"""


def top_face(data):
    # The last row gives the world height component of each local axis.
    up = data.body("die").xmat.reshape(3, 3)[2]
    axis = np.argmax(np.abs(up))
    return FACES[int(up[axis] < 0)][axis]


def sample_turn(model, axis):
    data = mj.MjData(model)
    data.qvel[3:] = 2 * np.pi * np.array(axis)  # one revolution per second
    quarter = round(0.25 / model.opt.timestep)
    faces = []
    for sample in range(5):
        if sample:
            mj.mj_step(model, data, nstep=quarter)
        mj.mj_forward(model, data)  # update body transforms at the new time
        faces.append(top_face(data))
    return faces


if __name__ == "__main__":
    model = mj.MjModel.from_xml_string(SCENE)
    for name, axis in [("Spin", (0, 0, 1)), ("Tumble", (0, -1, 0))]:
        faces = sample_turn(model, axis)
        changes = sum(a != b for a, b in zip(faces, faces[1:]))
        print(f"{name:6}  {' -> '.join(map(str, faces))}    {changes} face changes")

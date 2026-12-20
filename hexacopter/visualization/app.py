"""3D first-person-view (FPV) visualization and on-screen display.

Owner: Visualization.

Must show (task document, "Hexacopter visualization system"):
  * FPV scene with earth, sky, clouds that move with the vehicle,
    motion not limited by the screen window;
  * vehicle image most appropriate to its current state;
  * table of the last 10 positions and velocities (engine.history);
  * current parameters of the system;
  * refresh about 20 times per second (every 0.05 s).
"""
from __future__ import annotations


def run(engine, params, config) -> None:
    """Open the window and run the render loop until the user closes it."""
    raise NotImplementedError("Visualization owner: implement the Ursina app")

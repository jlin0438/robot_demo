"""Run inside Isaac Sim via start_go2.bat."""

from pathlib import Path

import omni.usd


scene = Path(__file__).resolve().with_name("scene.usd")
if not omni.usd.get_context().open_stage(scene.as_posix()):
    raise RuntimeError(f"Could not open the Go2 scene at {scene}")

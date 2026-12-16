"""Open and play the demo once, only when launched via --exec."""

import asyncio
from pathlib import Path

import omni.kit.app
import omni.timeline
import omni.usd


async def play_when_ready(context, stage_id):
    # Let the extension handle OPENED and wait for the referenced USD assets.
    app = omni.kit.app.get_app()
    while True:
        await app.next_update_async()
        if context.get_stage_id() != stage_id:
            return
        if context.get_stage_loading_status()[2] == 0:
            omni.timeline.get_timeline_interface().play()
            return


scene = Path(__file__).resolve().with_name("scene.usd")
context = omni.usd.get_context()
if not context.open_stage(scene.as_posix()):
    raise RuntimeError(f"Could not open the Go2 scene at {scene}")
asyncio.ensure_future(play_when_ready(context, context.get_stage_id()))

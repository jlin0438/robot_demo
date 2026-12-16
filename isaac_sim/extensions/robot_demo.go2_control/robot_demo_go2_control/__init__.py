"""Drive a Go2 in an open Isaac Sim stage."""

import traceback

import carb.eventdispatcher
import omni.ext
import omni.usd
from isaacsim.core.simulation_manager import SimulationEvent, SimulationManager
from pxr import PhysxSchema, Sdf, Usd, UsdPhysics

from .go2 import Go2Controller
from .keyboard import Keyboard
from .udp_receiver import ADDRESS, UDPReceiver


ROBOT = "/World/go2"
ROOT = ROBOT + "/base"


class Go2Extension(omni.ext.IExt):
    def on_startup(self, ext_id):
        self._controller = None
        self._layer = None
        self._callbacks = []
        self._keyboard = Keyboard()
        self._udp = UDPReceiver()
        self._context = omni.usd.get_context()
        dispatcher = carb.eventdispatcher.get_eventdispatcher()
        # SimulationManager clears its callbacks on OPENED. Attach after it runs.
        self._events = [
            dispatcher.observe_event(
                event_name=self._context.stage_event_name(event),
                observer_name=f"{ext_id}.{event.name}",
                on_event=handler,
                order=100,
            )
            for event, handler in (
                (omni.usd.StageEventType.OPENED, self._attach),
                (omni.usd.StageEventType.CLOSING, self._detach),
            )
        ]
        self._attach()

    def _attach(self, event=None):
        self._detach()
        stage = self._context.get_stage()
        if not stage or not stage.GetPrimAtPath(ROBOT):
            return
        if SimulationManager.get_active_physics_engine() != "physx":
            carb.log_warn("Go2 Control requires PhysX. Select PhysX and reopen the scene.")
            return

        try:
            self._layer = Sdf.Layer.CreateAnonymous("go2-control.usda")
            stage.GetSessionLayer().subLayerPaths.insert(0, self._layer.identifier)
            with Usd.EditContext(stage, self._layer):
                physics = stage.GetPrimAtPath(ROBOT).GetVariantSet("Physics")
                if "physx" in physics.GetVariantNames():
                    physics.SetVariantSelection("physx")
                root = stage.GetPrimAtPath(ROOT)
                if not root or not root.HasAPI(UsdPhysics.ArticulationRootAPI):
                    raise RuntimeError(f"Missing Go2 articulation at {ROOT}")
                self._controller = Go2Controller(ROOT)
                scene = PhysxSchema.PhysxSceneAPI.Get(stage, "/PhysicsScene")
                scene.CreateTimeStepsPerSecondAttr().Set(round(1 / self._controller.dt))
            self._callbacks.append(SimulationManager.register_callback(
                self._step, SimulationEvent.PHYSICS_POST_STEP
            ))
            self._callbacks.append(SimulationManager.register_callback(
                self._stop, SimulationEvent.SIMULATION_STOPPED
            ))
            self._callbacks.append(SimulationManager.register_callback(
                self._reset_udp, SimulationEvent.SIMULATION_PAUSED
            ))
            carb.log_info(f"Go2 Control attached to {ROOT}")
        except Exception:
            self._detach()
            carb.log_error(f"Go2 Control could not attach:\n{traceback.format_exc()}")

    def _reset_udp(self, event=None):
        if self._udp is None:
            self._udp = UDPReceiver()
        else:
            self._udp.close()

    def _stop(self, event):
        self._reset_udp()
        if self._controller:
            self._controller.reset()

    def _velocity(self, dt):
        keyboard = self._keyboard.velocity()
        if self._udp is None:
            return keyboard
        try:
            command = self._udp.velocity(dt)
        except OSError as error:
            self._udp.close()
            self._udp = None
            carb.log_warn(f"Go2 UDP {ADDRESS} unavailable ({error}). Keyboard active. Pause and resume to retry.")
            return keyboard
        if any(keyboard):
            self._udp.cancel()
            return keyboard
        return command

    def _step(self, dt, context):
        if self._controller is None or not self._controller.robot.is_physics_tensor_entity_valid():
            return
        try:
            self._controller.step(*self._velocity(dt))
        except Exception:
            self._reset_udp()
            self._controller = None
            carb.log_error(f"Go2 Control stopped. Reopen the scene to retry.\n{traceback.format_exc()}")

    def _detach(self, event=None):
        self._reset_udp()
        for callback in self._callbacks:
            SimulationManager.deregister_callback(callback)
        self._callbacks.clear()
        self._controller = None
        stage = self._context.get_stage()
        if stage and self._layer:
            paths = stage.GetSessionLayer().subLayerPaths
            if self._layer.identifier in paths:
                paths.remove(self._layer.identifier)
        self._layer = None

    def on_shutdown(self):
        self._events.clear()
        self._detach()
        self._keyboard = None

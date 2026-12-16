"""Run the Go2 voice and gesture UI against Isaac Sim."""

import argparse
import json
import socket
import time
from functools import partial
from ipaddress import IPv4Address


STABLE_FRAMES = 3
REFRESH_SECONDS = 0.1
FRAME_TIMEOUT = 0.25
STOP = 0


class GestureSender:
    """Send held gestures on fresh frames, independently of voice cooldowns."""

    def __init__(self, app, sock):
        self.app = app
        self.socket = sock
        self.destination = (app.JETSON_IP, app.JETSON_PORT)
        self.actions = {
            "index_up": app.ACTION_MOVE_FORWARD,
            "index_down": app.ACTION_MOVE_BACKWARD,
            "index_left": app.ACTION_TURN_LEFT,
            "index_right": app.ACTION_TURN_RIGHT,
            "open": STOP,
        }
        self.last_frame = 0.0
        self.candidate = None
        self.count = 0
        self.next_refresh = None

    def predict(self, frame):
        # The preview can process one image many times, even after a camera stalls.
        with self.app.frame_lock:
            timestamp = self.app.latest["ts"]
        gesture = self.app.gesture.detect(frame, directional=True)
        if self.app.stop_event.is_set() or not self.app.is_gesture_enabled() or not self.app.camera_is_on():
            self.update(None)
        elif time.time() - timestamp > FRAME_TIMEOUT:
            self.update(None)
            return None
        elif timestamp != self.last_frame:
            # Re-arm after the camera was toggled off or stopped producing frames.
            if timestamp - self.last_frame > FRAME_TIMEOUT:
                self.update(None)
            self.last_frame = timestamp
            self.update(self.actions.get(gesture))
        return gesture

    def update(self, action):
        if action != self.candidate:
            if self.next_refresh is not None and action != STOP:
                self.send(STOP)
            self.candidate = action
            self.count = 0
            self.next_refresh = None
        if action is None:
            return
        self.count += 1
        if action != STOP and self.count < STABLE_FRAMES:
            return
        if self.next_refresh is None or time.monotonic() >= self.next_refresh:
            self.send(action)
            self.next_refresh = time.monotonic() + REFRESH_SECONDS

    def send(self, action):
        message = {"action_id": action, "source": "gesture", "payload": None, "ts": time.time()}
        try:
            self.socket.sendto(json.dumps(message).encode("utf-8"), self.destination)
        except OSError as error:
            print(f"[SIM] Gesture send failed: {error}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", type=IPv4Address, default="127.0.0.1", help="Simulation PC IPv4 address")
    args = parser.parse_args()

    import main

    main.JETSON_IP = str(args.host)
    main.JETSON_PORT = 5005
    main.CAMERA_ENABLED = True
    main.control_mode = "BOTH"
    # Keep the existing preview and voice sender. Only the simulator handles
    # pointing, so the hardware pose and trick bindings must never be queued.
    main.GESTURE_TO_ACTION = {}
    main.vision_thread = partial(main.vision_thread, stable_N=STABLE_FRAMES)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        gestures = GestureSender(main, sock)
        main.predict_gesture = gestures.predict
        print(f"[SIM] Sending voice and gesture commands to {main.JETSON_IP}:{main.JETSON_PORT}")
        try:
            main.main()
        finally:
            gestures.update(None)

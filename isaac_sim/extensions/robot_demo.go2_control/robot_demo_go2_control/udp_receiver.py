"""Convert go2_eday directional packets into timed body-frame velocities."""

import json
import os
import socket


ADDRESS = (os.environ.get("GO2_SIM_BIND", "127.0.0.1"), 5005)
CONTROLLER_IP = os.environ.get("GO2_CONTROLLER_IP", "127.0.0.1")
COMMAND_SECONDS = 0.75
WALK_SPEED = 1.0  # m/s
TURN_SPEED = 1.5  # rad/s
STOP = (0.0, 0.0, 0.0)

# Action IDs from go2_eday/main.py. Positive lateral and yaw both go left.
DIRECTIONS = {
    5: (WALK_SPEED, 0.0, 0.0),
    6: (-WALK_SPEED, 0.0, 0.0),
    7: (0.0, WALK_SPEED, 0.0),
    8: (0.0, -WALK_SPEED, 0.0),
    9: (0.0, 0.0, TURN_SPEED),
    10: (0.0, 0.0, -TURN_SPEED),
}


class UDPReceiver:
    def __init__(self):
        self._socket = None
        self._remaining = 0.0
        self._command = STOP

    def close(self):
        if self._socket is not None:
            self._socket.close()
            self._socket = None
        self.cancel()

    def cancel(self):
        self._remaining = 0.0
        self._command = STOP

    def velocity(self, dt):
        """Listen only while physics runs, so paused commands cannot queue up."""
        if self._socket is None:
            self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._socket.setblocking(False)
            self._socket.bind(ADDRESS)
            print(f"[Go2] Listening on {ADDRESS[0]}:{ADDRESS[1]} for UDP commands from {CONTROLLER_IP}")

        # Bound the work per physics step even if a sender floods the port.
        for _ in range(32):
            try:
                packet, sender = self._socket.recvfrom(65535)
            except BlockingIOError:
                break
            if sender[0] != CONTROLLER_IP:
                continue
            try:
                message = json.loads(packet.decode("utf-8"))
            except (ValueError, RecursionError):
                continue
            if not isinstance(message, dict) or message.get("keepalive"):
                continue
            action = message.get("action_id")
            if type(action) is int and action in DIRECTIONS and message.get("payload") is None:
                self._command = DIRECTIONS[action]
                self._remaining = COMMAND_SECONDS

        # Round to the nearest physics tick (PhysX reports dt as a float32).
        if self._remaining < dt / 2:
            return STOP
        self._remaining -= dt
        return self._command

"""Translate held keys into body-frame velocities (m/s, m/s, rad/s)."""

import carb.input
import omni.appwindow


class Keyboard:
    def __init__(self):
        self.window = omni.appwindow.get_default_app_window()
        self.input = carb.input.acquire_input_interface()

    def velocity(self):
        if not self.window or not self.window.is_focused():
            return (0.0, 0.0, 0.0)
        keyboard = self.window.get_keyboard()
        key = carb.input.KeyboardInput

        def held(primary, alternate):
            return self.input.get_keyboard_value(keyboard, primary) > 0 or (
                self.input.get_keyboard_value(keyboard, alternate) > 0
            )

        forward = held(key.UP, key.NUMPAD_8) - held(key.DOWN, key.NUMPAD_2)
        lateral = held(key.LEFT, key.NUMPAD_4) - held(key.RIGHT, key.NUMPAD_6)
        yaw = held(key.N, key.NUMPAD_7) - held(key.M, key.NUMPAD_9)
        return (1.5 * forward, 1.5 * lateral, 1.5 * yaw)

# SPDX-FileCopyrightText: Copyright (c) 2024-2026 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# Adapted for the existing Go2 articulation in robot_demo.go2_control.

"""Go2 locomotion driven by body-frame velocity commands."""

import isaacsim.core.experimental.utils.transform as transform_utils
import warp as wp
from isaacsim.core.deprecation_manager import import_module

from .policy_controller import PolicyController


class Go2Controller(PolicyController):
    def __init__(self, root_path):
        super().__init__(root_path)
        self._scale = self.config.get("action_scale", 0.25)
        self.reset()

    def reset(self):
        self._previous_action = None
        self._steps = 0

    def step(self, forward: float, lateral: float, yaw_rate: float):
        """Advance one physics tick with desired velocities in m/s, m/s and rad/s."""
        torch = import_module("torch")
        if self._previous_action is None:
            self.initialize()
            self._previous_action = torch.zeros(12, device=self.device)

        if self._steps % self.decimation == 0:
            with torch.no_grad():
                obs = self._observe(forward, lateral, yaw_rate)
                self._previous_action = self.policy(obs).view(12)
                targets = self.default_pos + self._previous_action * self._scale
                self.robot.set_dof_position_targets(positions=wp.from_torch(targets))
        self._steps += 1

    def _observe(self, forward, lateral, yaw_rate):
        """Pack the policy's 48 inputs in training order."""
        torch = import_module("torch")
        linear, angular = self.robot.get_velocities()
        _, orientation = self.robot.get_world_poses()
        rotation = wp.to_torch(transform_utils.quaternion_to_rotation_matrix(orientation))
        world_to_body = rotation.squeeze().t()
        obs = torch.empty(48, device=self.device)
        obs[:3] = world_to_body @ wp.to_torch(linear).view(3)
        obs[3:6] = world_to_body @ wp.to_torch(angular).view(3)
        obs[6:9] = -world_to_body[:, 2]
        obs[9:12] = torch.tensor([forward, lateral, yaw_rate], device=self.device)
        obs[12:24] = wp.to_torch(self.robot.get_dof_positions()).view(12) - self.default_pos
        obs[24:36] = wp.to_torch(self.robot.get_dof_velocities()).view(12) - self.default_vel
        obs[36:48] = self._previous_action
        return obs

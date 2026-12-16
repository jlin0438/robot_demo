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

"""PhysX policy deployment for an existing articulation."""

from isaacsim.core.deprecation_manager import import_module
from isaacsim.core.experimental.prims import Articulation
from isaacsim.storage.native import get_assets_root_path
from omni.physics.core import get_physics_simulation_interface

from .config_loader import get_robot_joint_properties, parse_env_config, read_asset


class PolicyController:
    def __init__(self, root_path):
        torch = import_module("torch")
        directory = get_assets_root_path(skip_check=True) + "/Isaac/Samples/Policies/go2"
        self.config = parse_env_config(directory + "/physx_env.yaml")
        self.dt = self.config["sim"]["dt"]
        self.decimation = self.config["decimation"]
        self.robot = Articulation(paths=root_path)
        self.device = torch.device(str(self.robot._device))
        self.policy = torch.jit.load(read_asset(directory + "/physx_policy.pt"), map_location=self.device)
        self.policy.eval()

    def initialize(self):
        """Apply training parameters once the physics tensor view is available."""
        self.robot.set_dof_drive_types("force")
        get_physics_simulation_interface().flush_changes()
        self.robot.switch_dof_control_mode("position")
        max_effort, max_vel, stiffness, damping, armature, default_pos, default_vel = get_robot_joint_properties(
            self.config["scene"]["robot"], self.robot.dof_names
        )
        self.robot.set_dof_positions(default_pos)
        self.robot.set_dof_velocities(default_vel)
        self.robot.set_dof_armatures(armature)

        torch = import_module("torch")
        self.default_pos = torch.tensor(default_pos, device=self.device)
        self.default_vel = torch.tensor(default_vel, device=self.device)

        self.robot.set_dof_gains(stiffness, damping)
        self.robot.set_dof_max_efforts(max_effort)
        get_physics_simulation_interface().flush_changes()
        self.robot.set_dof_max_velocities(max_vel)
        self._set_articulation_props()

    def _set_articulation_props(self) -> None:
        """Sets the articulation root properties from the policy environment parameters."""
        articulation_prop = self.config["scene"]["robot"]["spawn"]["articulation_props"]

        solver_position_iteration_count = articulation_prop.get("solver_position_iteration_count")
        solver_velocity_iteration_count = articulation_prop.get("solver_velocity_iteration_count")
        stabilization_threshold = articulation_prop.get("stabilization_threshold")
        enabled_self_collisions = articulation_prop.get("enabled_self_collisions")
        sleep_threshold = articulation_prop.get("sleep_threshold")

        if solver_position_iteration_count not in [None, float("inf")] and solver_velocity_iteration_count not in [
            None,
            float("inf"),
        ]:
            self.robot.set_solver_iteration_counts(
                position_counts=[solver_position_iteration_count],
                velocity_counts=[solver_velocity_iteration_count],
            )
        if stabilization_threshold not in [None, float("inf")]:
            self.robot.set_stabilization_thresholds([stabilization_threshold])
        if isinstance(enabled_self_collisions, bool):
            self.robot.set_enabled_self_collisions([enabled_self_collisions])
        if sleep_threshold not in [None, float("inf")]:
            self.robot.set_sleep_thresholds([sleep_threshold])

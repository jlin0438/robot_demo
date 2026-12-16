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

"""Load the Go2 training parameters and match joint settings by name."""

import io
import re

import omni.client
import yaml


def read_asset(path):
    result, _, content = omni.client.read_file(path)
    if result != omni.client.Result.OK:
        raise RuntimeError(f"Could not read {path} ({result})")
    return io.BytesIO(memoryview(content).tobytes())


class _TrainingLoader(yaml.SafeLoader):
    """Ignore Python-specific training objects that inference doesn't use."""


_TrainingLoader.add_constructor("tag:yaml.org,2002:python/tuple", yaml.SafeLoader.construct_sequence)
_TrainingLoader.add_constructor(None, lambda loader, node: None)


def parse_env_config(path):
    return yaml.load(read_asset(path), Loader=_TrainingLoader)


def _joint_value(value, joint):
    if isinstance(value, dict):
        for pattern, setting in value.items():
            if re.fullmatch(pattern, joint):
                return float(setting)
        raise ValueError(f"No training value for {joint} in {value}")
    return float(value)


def get_robot_joint_properties(robot, names):
    """Order actuator and initial-state parameters like the simulation's DOFs."""
    actuators = []
    for joint in names:
        for actuator in robot["actuators"].values():
            if any(re.fullmatch(pattern, joint) for pattern in actuator["joint_names_expr"]):
                actuators.append(actuator)
                break
        else:
            raise ValueError(f"No Go2 actuator configured for {joint}")

    def values(key, default=None):
        return [
            _joint_value(a[key] if a.get(key) is not None else default, joint)
            for a, joint in zip(actuators, names)
        ]

    state = robot["init_state"]
    return (
        values("effort_limit"),
        values("velocity_limit"),
        values("stiffness"),
        values("damping"),
        values("armature", 0.0),
        [_joint_value(state["joint_pos"], joint) for joint in names],
        [_joint_value(state["joint_vel"], joint) for joint in names],
    )

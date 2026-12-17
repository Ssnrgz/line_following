"""Declare a frozen dataclass's fields as ROS parameters and read them back."""

from dataclasses import fields
from typing import Type, TypeVar

from rclpy.node import Node

T = TypeVar('T')


def declare_dataclass(node: Node, cls: Type[T]) -> T:
    """Declare one parameter per field (default = field default) and build an instance."""
    values = {}
    for f in fields(cls):
        value = node.declare_parameter(f.name, f.default).value
        values[f.name] = f.type(value) if f.type in (int, float, bool) else value
    return cls(**values)

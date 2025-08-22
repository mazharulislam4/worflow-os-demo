from typing import Dict, Type
from .base_runner import BaseRunner

_REGISTRY: Dict[str, Type[BaseRunner]] = {}

def register(runner_cls: Type[BaseRunner]):
    name = runner_cls.tool_name
    if not name:
        raise ValueError("Runner must set tool_name")
    # Store with lowercase key for case insensitive lookup
    _REGISTRY[name.lower()] = runner_cls
    return runner_cls

def get_runner(tool_name: str) -> Type[BaseRunner] | None:
    # Convert to lowercase for case insensitive lookup
    return _REGISTRY.get(tool_name.lower())

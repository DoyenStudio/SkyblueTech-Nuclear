# coding=utf-8
"""裂变反应堆控制器实例注册表。

供全局方块变更监听(listeners.py)按维度/区域定位已加载的控制器。
本模块不依赖 core/listeners, 打破二者的循环引用。
"""

# TYPE_CHECKING
if 0:
    import typing

    from .core import FissionReactorController

    Pos = typing.Tuple[int, int, int]
# TYPE_CHECKING END

# dim -> {(x, y, z): controller}
_controllers = {}  # type: dict[int, dict[Pos, FissionReactorController]]


def register(machine):
    # type: (FissionReactorController) -> None
    _controllers.setdefault(machine.dim, {})[(machine.x, machine.y, machine.z)] = (
        machine
    )


def unregister(machine):
    # type: (FissionReactorController) -> None
    dim_map = _controllers.get(machine.dim)
    if dim_map is not None:
        dim_map.pop((machine.x, machine.y, machine.z), None)
        if not dim_map:
            _controllers.pop(machine.dim, None)


def controllers_in_dim(dim):
    # type: (int) -> list[FissionReactorController]
    dim_map = _controllers.get(dim)
    if not dim_map:
        return []
    return list(dim_map.values())

# coding=utf-8
"""裂变反应堆全局方块变更监听。

放置/移除/区块加载触及某控制器区域时, 标脏该控制器(或建造中即时重检),
下个 5t 热步或 20t 容器步据此复检结构。控制器实例索引见 registry.py。
"""

from stnc_scripts.tooldelta.api.common import Delay
from stnc_scripts.tooldelta.api.server import AddBlocksToBlockRemoveListener
from stnc_scripts.tooldelta.events.server import (
    BlockRemoveServerEvent,
    ChunkLoadedServerEvent,
    EntityPlaceBlockAfterServerEvent,
)
from stnc_scripts.stnc.common.define.enums.multiblock import FissionReactor
from ...dependencies.machinery.pool import GetMachineWithoutCls
from . import registry
from .core import FissionReactorController

# 让框架/玻璃/柱等无 netease:listen_block_remove 的方块也触发 BlockRemoveServerEvent。
# 本模块在服务端脚本加载期导入, 引擎组件此时已可用。
AddBlocksToBlockRemoveListener(set(FissionReactor.all()))


@EntityPlaceBlockAfterServerEvent.Listen(0)
@Delay(0)  # 延迟一拍, 确保新方块的实体与机器实例就绪
def _on_block_placed(event):
    # type: (EntityPlaceBlockAfterServerEvent) -> None
    is_controller = event.fullName == FissionReactor.CONTROLLER
    pos = (event.x, event.y, event.z)
    for machine in registry.controllers_in_dim(event.dimensionId):
        if (machine.x, machine.y, machine.z) == pos:
            continue
        if machine._is_inside(event.x, event.y, event.z):
            machine.mark_dirty()
            if not machine._formed:
                machine._redetect()  # 建造中即时反馈 active 状态
    if is_controller:
        machine = GetMachineWithoutCls(event.dimensionId, event.x, event.y, event.z)
        if isinstance(machine, FissionReactorController):
            # 失败原因与坐标写入 bdata, 由控制器面板 structure_not_found_tip 展示
            machine._redetect()


@ChunkLoadedServerEvent.Listen(0)
def _on_chunk_loaded(event):
    # type: (ChunkLoadedServerEvent) -> None
    # 未成型(含暂态停摆)且区域触及新加载区块的控制器尽快复检, 免等 20t 兜底
    x_lo = event.chunkPosX * 16
    z_lo = event.chunkPosZ * 16
    for machine in registry.controllers_in_dim(event.dimension):
        if machine._formed:
            continue
        near_x = min(max(machine.x, x_lo), x_lo + 15)
        near_z = min(max(machine.z, z_lo), z_lo + 15)
        if machine._is_inside(near_x, machine.y, near_z):
            machine.mark_dirty()


@BlockRemoveServerEvent.Listen(1)
@Delay(0)  # 事件触发时原方块仍在, 延迟一拍再标脏
def _on_block_removed(event):
    # type: (BlockRemoveServerEvent) -> None
    pos = (event.x, event.y, event.z)
    for machine in registry.controllers_in_dim(event.dimension):
        if (machine.x, machine.y, machine.z) == pos:
            continue  # 控制器自身破坏由 OnDestroy 处理
        if machine._is_inside(event.x, event.y, event.z):
            machine.mark_dirty()

# coding=utf-8
from stnc_scripts.tooldelta.api.common import ExecLater
from stnc_scripts.tooldelta.api.server import BlockHasTag, GetBlockName
from stnc_scripts.tooldelta.events.server import (
    BlockRemoveServerEvent,
    EntityPlaceBlockAfterServerEvent,
    OnSimTickServerEvent,
)
from stnc_scripts.tooldelta.events.service import ServerListenerService
from ....common.define.enums.machinery import STNCMachinery
from ....common.define.enums.transmitters import STNCTransmitters
from ...dependencies.machinery.basic import FluidContainer, MultiFluidContainer
from ...dependencies.machinery.pool import GetMachineStrict
from ...dependencies.transmitters.base import LogicModule
from ...dependencies.transmitters.constants import DXYZ_FACING
from .define import (
    PressurizedPipeNetwork,
    PressurizedPipeAccessPoint,
    PIPE_CAN_TRANSMIT_FLUID_MAPPING,
)

DEBUG = False
DEBUG_PUSH = False
_TICK = [0]


def _debug(msg):
    # type: (str) -> None
    if DEBUG:
        print("[STNC|pipe_pressurized][t={}] {}".format(_TICK[0], msg))


def isPressurizedPipe(block_name):
    # type: (str) -> bool
    return block_name == STNCTransmitters.PIPE_PRESSURIZED


def isFluidContainer(block_name):
    # type: (str) -> bool
    return BlockHasTag(block_name, "skybluetech_fluid_container")


# 提供 provider/accepter 检测函数后, 接入点模式完全由邻接方块类型自动决定,
# 不再读取 cable_io 方块状态: 增压泵侧为提取模式, 其余流体容器为存入模式
def isFluidProvider(block_name, dim, posdata):
    # type: (str, int, tuple[int, int, int, int]) -> bool
    return block_name == STNCMachinery.LIQUID_PRESSURIZER


def isFluidAccepter(block_name, dim, posdata):
    # type: (str, int, tuple[int, int, int, int]) -> bool
    return block_name != STNCMachinery.LIQUID_PRESSURIZER


def onMachineryPlacedLater(dim, x, y, z):
    # type: (int, int, int, int) -> None
    pass


def onNetworkTick(network):
    # type: (PressurizedPipeNetwork) -> None
    # 加压管网自身不做运输, 运输由增压泵 OnTicking 触发;
    # 这里每 5t 重置一次泵送标记, 保证同一管网每周期只被一个增压泵
    # 驱动一次, 防止多泵叠加导致速率超过 16000 mB/t
    network.pumped_this_cycle = False


def PumpConnectedNetworks(dim, x, y, z):
    # type: (int, int, int, int) -> float
    """
    由增压泵 OnTicking 每 tick 调用, 驱动与其相连且本周期未运输过的加压管网。

    Returns:
        float: 本次驱动运输的流体总量, 供增压泵判断是否计入耗能工作周期
    """
    moved = 0.0
    # 按邻接管道方块经 nodes_pool 解析当前网络, 不走容器节点缓存;
    # 缓存的容器节点在管网重建后仍持有旧网络对象, 会导致新接入的容器收不到流体
    for dx, dy, dz in DXYZ_FACING:
        px, py, pz = x + dx, y + dy, z + dz
        block_name = GetBlockName(dim, (px, py, pz))
        if block_name is None or not isPressurizedPipe(block_name):
            continue
        network = logic_module.GetNetworkByTransmitter(dim, px, py, pz)
        if network is None or not network.enabled:
            continue
        # 容器改自身方块状态会触发伪 BlockRemove 事件, 基类 clean_nearby_network
        # 会将其接入点从活网络中剔除且不会加回; 发现缺失时强制重建网络自愈
        missing = _find_missing_access_point(network)
        if missing is not None:
            _debug(
                "net@{} 缺少 {} 处容器的接入点, 强制重建".format(id(network), missing)
            )
            logic_module.delete_network(network)
            network = logic_module.GetNetworkByTransmitter(
                dim, px, py, pz, disable_cache=True
            )
            if network is not None:
                logic_module.apply_network_to_pool(network)
        if network is None or not network.enabled or network.pumped_this_cycle:
            continue
        network.pumped_this_cycle = True
        moved_once = transportNetworkFluids(network)
        moved += moved_once
        _debug(
            "drive net@{} nodes={} in_aps={} out_aps={} fluid={}x{} moved={}".format(
                id(network),
                len(network.nodes),
                [ap.target_pos for ap in network.get_input_access_points()],
                [ap.target_pos for ap in network.get_output_access_points()],
                network.fluid_id,
                network.fluid_volume,
                moved_once,
            )
        )
    return moved


def _find_missing_access_point(network):
    # type: (PressurizedPipeNetwork) -> tuple | None
    "返回网络中缺失接入点的邻接流体容器坐标, 全部完好则返回 None"
    ap_keys = set()
    for ap in network.group_inputs | network.group_outputs:
        ap_keys.add((ap.x, ap.y, ap.z, ap.access_facing))
    for nx, ny, nz in network.nodes:
        for (dx, dy, dz), facing in DXYZ_FACING.items():
            if (nx, ny, nz, facing) in ap_keys:
                continue
            target = (nx + dx, ny + dy, nz + dz)
            target_name = GetBlockName(network.dim, target)
            if target_name is not None and isFluidContainer(target_name):
                return target
    return None


def PushFluidToFluidContainer(ap, fluid_id, fluid_volume):
    # type: (PressurizedPipeAccessPoint, str, float) -> tuple[bool, float]
    "向容器内装流体, 返回是否添加成功和剩余流体体积"
    if fluid_id is None or fluid_volume is None or fluid_volume <= 0:
        return False, fluid_volume
    cxyz = ap.target_pos
    m = GetMachineStrict(ap.dim, *cxyz)
    if not isinstance(m, (FluidContainer, MultiFluidContainer)):
        if DEBUG_PUSH:
            _debug(
                "push skip: {} 处不是流体容器机器 (got {})".format(
                    cxyz, type(m).__name__ if m is not None else None
                )
            )
        return False, fluid_volume
    ok, rest_fluid_volume = m.AddFluid(fluid_id, fluid_volume)
    if DEBUG_PUSH and not ok and rest_fluid_volume >= fluid_volume:
        _debug(
            "push rejected: {} 拒收 {}x{} (容器内 {}x{})".format(
                cxyz,
                fluid_id,
                fluid_volume,
                getattr(m, "fluid_id", "?"),
                getattr(m, "fluid_volume", "?"),
            )
        )
    return ok, rest_fluid_volume


def transportNetworkFluids(network):
    # type: (PressurizedPipeNetwork) -> float
    "运输一次管网流体, 返回本次实际运输的流体总量"
    moved = 0.0
    transfer_speed = network.transfer_speed
    pipe_fluid_id = network.fluid_id
    pipe_fluid_volume = network.fluid_volume
    capacity = network.capacity
    if pipe_fluid_id is None or pipe_fluid_volume <= 0:
        pipe_fluid_id = None
        pipe_fluid_volume = 0.0
    if pipe_fluid_id is not None and pipe_fluid_volume > 0:
        volume_output = min(transfer_speed, pipe_fluid_volume)
        pipe_fluid_volume -= volume_output
        volume_planned = volume_output
        for input in network.get_input_access_points():
            ok, volume_output = PushFluidToFluidContainer(
                input, pipe_fluid_id, volume_output
            )
            if volume_output <= 0:
                break
        moved += volume_planned - volume_output
        pipe_fluid_volume += volume_output
    out_capacity = max(0, min(transfer_speed, capacity - pipe_fluid_volume))
    for output in network.get_output_access_points():
        if out_capacity <= 0:
            break
        om = GetMachineStrict(output.dim, *output.target_pos)
        if isinstance(om, FluidContainer):
            om_fluid_id = om.fluid_id
            om_fluid_vol = om.fluid_volume
            if om_fluid_id is not None and om_fluid_vol <= 0:
                om.fluid_volume = 0.0
                om_fluid_id = None
                om_fluid_vol = 0.0
            if (
                om_fluid_id is None
                or om_fluid_vol <= 0
                or (pipe_fluid_id is not None and om_fluid_id != pipe_fluid_id)
                or not pipe_can_transfer_fluid(network.transmitter_id, om_fluid_id)
            ):
                continue
            vol_takeout = min(out_capacity, om_fluid_vol)
            om_fluid_vol -= vol_takeout
            om.fluid_volume = om_fluid_vol
            if om_fluid_vol <= 0:
                om.fluid_id = None
            om._on_reduced_fluid(om_fluid_id, vol_takeout)
            pipe_fluid_volume += vol_takeout
            moved += vol_takeout
            out_capacity -= vol_takeout
            if pipe_fluid_id is None:
                pipe_fluid_id = om_fluid_id
            if out_capacity <= 0:
                break
        elif isinstance(om, MultiFluidContainer):
            do_break = False
            for slot in om.fluid_output_slots:
                fluid = om.fluids[slot]
                fluid_id = fluid.fluid_id
                if fluid_id is not None and fluid.volume <= 0:
                    fluid.volume = 0.0
                    fluid_id = None
                if (
                    fluid_id is None
                    or (pipe_fluid_id is not None and fluid_id != pipe_fluid_id)
                    or not pipe_can_transfer_fluid(network.transmitter_id, fluid_id)
                    or fluid.volume <= 0
                ):
                    continue
                vol_takeout = min(out_capacity, fluid.volume)
                fluid.volume -= vol_takeout
                if fluid.volume <= 0:
                    fluid.fluid_id = None
                pipe_fluid_volume += vol_takeout
                moved += vol_takeout
                out_capacity -= vol_takeout
                if pipe_fluid_id is None:
                    pipe_fluid_id = fluid_id
                om._on_reduced_fluid(slot, fluid_id, vol_takeout, is_final=True)
                if out_capacity <= 0:
                    do_break = True
                    break
            if do_break:
                break
    network.fluid_volume = pipe_fluid_volume
    if pipe_fluid_volume <= 0:
        network.fluid_id = None
    else:
        network.fluid_id = pipe_fluid_id
    network.save_network_data()
    return moved


def pipe_can_transfer_fluid(pipe_id, fluid_id):
    # type: (str, str) -> bool
    return PIPE_CAN_TRANSMIT_FLUID_MAPPING.get(pipe_id, lambda _: True)(fluid_id)


logic_module = LogicModule(
    PressurizedPipeNetwork,
    PressurizedPipeAccessPoint,
    transmitter_check_func=isPressurizedPipe,
    transmittable_block_check_func=isFluidContainer,
    on_transmittable_block_placed_later=onMachineryPlacedLater,
    on_network_tick=onNetworkTick,
    provider_check_func=isFluidProvider,
    accepter_check_func=isFluidAccepter,
)


if DEBUG:

    class _DebugEventProbe(ServerListenerService):
        # 事件级探针, 用于区分两种接入点腐蚀假说:
        # A. 伪移除: 方块状态置换触发 BlockRemove (无人破坏也出现 remove 事件)
        # B. 竞速: 基类 onBlockRemoved 的 @Delay(0) 处理器执行时,
        #    同位置已被快速重放了新方块, clean_nearby_network 误删新接入点
        def __init__(self):
            ServerListenerService.__init__(self)
            self.enable_listeners()

        def _concerned(self, block_name):
            # type: (str) -> bool
            return isPressurizedPipe(block_name) or isFluidContainer(block_name)

        @ServerListenerService.Listen(OnSimTickServerEvent)
        def onTick(self, _):
            _TICK[0] += 1

        @ServerListenerService.Listen(BlockRemoveServerEvent)
        def onBlockRemoved(self, event):
            # type: (BlockRemoveServerEvent) -> None
            if not self._concerned(event.fullName):
                return
            tick = _TICK[0]
            dim = event.dimension
            pos = (event.x, event.y, event.z)
            _debug(
                "BlockRemove {} {} 事发时该处方块={}".format(
                    pos, event.fullName, GetBlockName(dim, pos)
                )
            )

            def check_at_deferred_handler_time():
                # 与基类 onBlockRemoved 的 @Delay(0) 同调度, 反映
                # clean_nearby_network / clean_node 实际执行时该处是什么方块
                _debug(
                    "(t={} BlockRemove 的延迟处理时机) {} 处方块={}".format(
                        tick, pos, GetBlockName(dim, pos)
                    )
                )

            ExecLater(0, check_at_deferred_handler_time)

        @ServerListenerService.Listen(EntityPlaceBlockAfterServerEvent)
        def onBlockPlaced(self, event):
            # type: (EntityPlaceBlockAfterServerEvent) -> None
            if not self._concerned(event.fullName):
                return
            _debug(
                "Place ({}, {}, {}) {}".format(
                    event.x, event.y, event.z, event.fullName
                )
            )

    _debug_probe = _DebugEventProbe()

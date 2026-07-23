# coding=utf-8
from stnc_scripts.tooldelta.events.server.block import BlockNeighborChangedServerEvent
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta
from ...common.define.enums.machinery import STNCMachinery
from ...common.machinery_def.liquid_pressurizer import (
    STORE_RF_MAX,
    MAX_FLUID_VOLUME,
    PUMP_VOLUME_PER_TICK,
    K_TARGET_STATE,
    K_PUMP_RATE,
    STATE_NO_TARGET,
    STATE_IDLE,
    STATE_WORKING,
)
from ..dependencies.machinery.basic import (
    RegisterMachine,
    FluidContainer,
    MultiFluidContainer,
    GUIControl,
    UpgradeControl,
)
from ..dependencies.machinery.pool import GetMachineStrict
from ..transmitters.pipe_pressurized.logic import PumpConnectedNetworks
from .basic.pressure_driven import PressureDriven


@RegisterMachine
class LiquidPressurizer(FluidContainer, GUIControl, UpgradeControl):
    block_name = STNCMachinery.LIQUID_PRESSURIZER
    store_rf_max = STORE_RF_MAX
    running_power = 80
    fluid_io_mode = (2, 1, 2, 2, 2, 2)
    max_fluid_volume = MAX_FLUID_VOLUME
    upgrade_slot_start = 0
    allow_player_use_bucket_push = False
    allow_upgrader_tags = {
        "skybluetech:upgraders/energy",
    }

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        self._target = None
        self._target_dirty = True

    def OnNeighborChanged(self, event):
        # type: (BlockNeighborChangedServerEvent) -> None
        if (
            event.neighborPosX == self.x
            and event.neighborPosY == self.y - 1
            and event.neighborPosZ == self.z
        ):
            self._target_dirty = True

    @SuperExecutorMeta.execute_super
    def OnTicking(self):
        if self._target_dirty:
            self.flush_target()
        target = self._target
        pumped = 0.0
        transported = 0.0
        if self.PowerEnough():
            # 管网运输与向下抽液共用同一个工作周期, 每 tick 至多扣一次运行能耗
            transported = PumpConnectedNetworks(self.dim, self.x, self.y, self.z)
            if target is not None:
                if isinstance(target, PressureDriven):
                    pumped = target.OnPressurizedTicking(self)
                elif isinstance(target, MultiFluidContainer):
                    pumped = self.pump_from_multi_fluid_container(target)
                else:
                    pumped = self.pump_from_fluid_container(target)
            if pumped > 0 or transported > 0:
                self.ReducePower()
        if target is not None:
            self.update_pump_state(
                STATE_WORKING if (pumped > 0 or transported > 0) else STATE_IDLE,
                pumped,
            )

    @SuperExecutorMeta.execute_super
    def OnUnload(self):
        pass

    def flush_target(self):
        self._target_dirty = False
        target = GetMachineStrict(self.dim, self.x, self.y - 1, self.z)
        if isinstance(target, (FluidContainer, MultiFluidContainer, PressureDriven)):
            self._target = target
        else:
            self._target = None
            self.update_pump_state(STATE_NO_TARGET, 0.0)

    def pump_from_fluid_container(self, target):
        # type: (FluidContainer) -> float
        src_fluid_id = target.fluid_id
        src_volume = target.fluid_volume
        if src_fluid_id is None or src_volume <= 0:
            return 0.0
        if not self.CanAddFluid(src_fluid_id):
            return 0.0
        volume = min(
            PUMP_VOLUME_PER_TICK, src_volume, self.max_fluid_volume - self.fluid_volume
        )
        if volume <= 0:
            return 0.0
        target.fluid_volume = src_volume - volume
        target._on_reduced_fluid(src_fluid_id, volume)
        self.AddFluid(src_fluid_id, volume)
        return volume

    def pump_from_multi_fluid_container(self, target):
        # type: (MultiFluidContainer) -> float
        pumped = 0.0
        budget = min(PUMP_VOLUME_PER_TICK, self.max_fluid_volume - self.fluid_volume)
        for slot in sorted(target.fluid_output_slots):
            if budget <= 0:
                break
            fluid = target.fluids[slot]
            fluid_id = fluid.fluid_id
            if fluid_id is None or fluid.volume <= 0:
                continue
            if not self.CanAddFluid(fluid_id):
                continue
            volume = min(budget, fluid.volume)
            fluid.volume -= volume
            if fluid.volume <= 0:
                fluid.fluid_id = None
            target._on_reduced_fluid(slot, fluid_id, volume, is_final=True)
            self.AddFluid(fluid_id, volume)
            budget -= volume
            pumped += volume
        return pumped

    def update_pump_state(self, state, pump_rate):
        # type: (int, float) -> None
        if self.bdata[K_TARGET_STATE] != state:
            self.bdata[K_TARGET_STATE] = state
        if (self.bdata[K_PUMP_RATE] or 0.0) != pump_rate:
            self.bdata[K_PUMP_RATE] = pump_rate

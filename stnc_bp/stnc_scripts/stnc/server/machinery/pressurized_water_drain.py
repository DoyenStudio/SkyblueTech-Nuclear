# coding=utf-8
import time

from stnc_scripts.tooldelta.api.server import GetBlockPaletteBetweenPos
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta
from ...common.define.enums.machinery import STNCMachinery
from ...common.dependencies.enum_lib import id_enum
from ..dependencies.machinery.basic import BaseMachine, RegisterMachine
from .basic.pressure_driven import PressureDriven

if 0:
    from stnc_scripts.tooldelta.events.server import BlockRandomTickServerEvent
    from .liquid_pressurizer import LiquidPressurizer

WATER_BLOCK = "minecraft:water"
WATER_FLUID = id_enum.fluids.CommonLiquid.WATER

SCAN_RADIUS = 16
MB_PER_WATER_BLOCK = 8
MAX_MB_PER_TICK = 16000
RESCAN_INTERVAL = 120  # 秒: 随机 tick 触发重新检测水量的最小间隔


@RegisterMachine
class PressurizedWaterDrain(BaseMachine, PressureDriven):
    block_name = STNCMachinery.PRESSURIZED_WATER_DRAIN
    is_non_energy_machine = True

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        self.water_block_count = self._scan_water_blocks()
        self._last_scan_time = time.time()

    def _scan_water_blocks(self):
        # type: () -> int
        x, y, z = self.x, self.y, self.z
        palette = GetBlockPaletteBetweenPos(
            self.dim,
            (x - SCAN_RADIUS, y, z - SCAN_RADIUS),
            (x + SCAN_RADIUS, y + SCAN_RADIUS * 2, z + SCAN_RADIUS),
            eliminateAir=False,
        )
        if palette is None:
            return 0
        return palette.GetBlockCountInBlockPalette(WATER_BLOCK)

    def OnBlockRandomTick(self, event):
        # type: (BlockRandomTickServerEvent) -> None
        now = time.time()
        if now - self._last_scan_time < RESCAN_INTERVAL:
            return
        self.water_block_count = self._scan_water_blocks()
        self._last_scan_time = now

    def OnPressurizedTicking(self, pump):
        # type: (LiquidPressurizer) -> float
        amount = min(self.water_block_count * MB_PER_WATER_BLOCK, MAX_MB_PER_TICK)
        if amount <= 0:
            return 0.0
        _, rest = pump.AddFluid(WATER_FLUID, amount)
        return amount - (rest or 0.0)

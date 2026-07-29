# coding=utf-8
"""轻量裂变反应堆物品端口及旧复数模块兼容导出。"""

from stnc_scripts.stnc.common.define.enums.multiblock import LightFissionReactor
from stnc_scripts.stnc.common.machinery_def.fission_reactor import fuel_recipes
from ...dependencies.machinery.basic import RegisterMachine
from ...dependencies.machinery.interfaces import (
    ItemInputInterface,
    ItemOutputInterface,
)
from stnc_scripts.stnc.common.define.enums.multiblock import (
    LightFissionReactor as LFR,
)
from ...dependencies.machinery.basic import RegisterMachine
from ...dependencies.machinery.interfaces import (
    FluidInputInterface,
    FluidOutputInterface,
)


WATER = "minecraft:water"
STEAM = "stnc:steam"

MAX_COOLANT_VOLUME_PER_INPUT_PORT = 64000
MAX_STEAM_VOLUME_PER_PORT = 64000


@RegisterMachine
class LightFissionFuelInputPort(ItemInputInterface):
    """燃料输入口: 单槽, 只接受燃料棒物品。"""

    block_name = LightFissionReactor.FUEL_IN
    input_slots = (0,)

    def IsValidInput(self, slot, item):
        return slot in self.input_slots and item.newItemName in fuel_recipes


@RegisterMachine
class LightFissionFuelOutputPort(ItemOutputInterface):
    """燃料输出口: 单槽, 存放弹出的枯竭燃料棒。"""

    block_name = LightFissionReactor.FUEL_OUT
    output_slots = (0,)


@RegisterMachine
class LightFissionCoolantInputPort(FluidInputInterface):
    block_name = LFR.COOLANT_IN
    max_fluid_volume = MAX_COOLANT_VOLUME_PER_INPUT_PORT

    def CanAddFluid(self, fluid_id):
        return fluid_id == WATER and FluidInputInterface.CanAddFluid(self, fluid_id)


@RegisterMachine
class LightFissionCoolantOutputPort(FluidOutputInterface):
    block_name = LFR.COOLANT_OUT
    max_fluid_volume = MAX_STEAM_VOLUME_PER_PORT

    def CanAddFluid(self, fluid_id):
        return fluid_id == STEAM and FluidOutputInterface.CanAddFluid(self, fluid_id)


__all__ = [
    "LightFissionCoolantInputPort",
    "LightFissionCoolantOutputPort",
    "LightFissionFuelInputPort",
    "LightFissionFuelOutputPort",
]

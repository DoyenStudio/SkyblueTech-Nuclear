# coding=utf-8
"""裂变反应堆端口方块: 派生基础 mod 通用接口类以覆盖容量与槽位语义。"""

from stnc_scripts.stnc.common.define.enums.multiblock import FissionReactor
from stnc_scripts.stnc.common.machinery_def.fission_reactor import (
    MAX_COOLANT_VOLUME_PER_INPUT_PORT,
    MAX_STEAM_VOLUME_PER_PORT,
    fuel_recipes,
)
from ...dependencies.machinery.basic import RegisterMachine
from ...dependencies.machinery.interfaces import (
    FluidInputInterface,
    FluidOutputInterface,
    ItemInputInterface,
    ItemOutputInterface,
)


@RegisterMachine
class FissionCoolantInputPort(FluidInputInterface):
    """冷却液输入口: 管网送入的冷却液暂存于此, 由控制器容器步转入共享罐。"""

    block_name = FissionReactor.COOLANT_IN
    max_fluid_volume = MAX_COOLANT_VOLUME_PER_INPUT_PORT


@RegisterMachine
class FissionCoolantOutputPort(FluidOutputInterface):
    """冷却液输出口: 存储气化产物(蒸汽), 供管网抽取。"""

    block_name = FissionReactor.COOLANT_OUT
    max_fluid_volume = MAX_STEAM_VOLUME_PER_PORT


@RegisterMachine
class FissionFuelInputPort(ItemInputInterface):
    """燃料输入口: 单槽, 只接受燃料棒物品。"""

    block_name = FissionReactor.FUEL_IN
    input_slots = (0,)

    def IsValidInput(self, slot, item):
        return slot in self.input_slots and item.newItemName in fuel_recipes


@RegisterMachine
class FissionFuelOutputPort(ItemOutputInterface):
    """燃料输出口: 单槽, 存放弹出的枯竭燃料棒。"""

    block_name = FissionReactor.FUEL_OUT
    output_slots = (0,)

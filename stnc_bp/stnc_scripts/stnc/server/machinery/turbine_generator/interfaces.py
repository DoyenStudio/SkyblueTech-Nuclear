# coding=utf-8
"""涡轮发电机流体与能量端口。"""

from stnc_scripts.stnc.common.define.enums.multiblock import (
    TurbineGenerator as TG,
)
from stnc_scripts.stnc.common.machinery_def.turbine_generator import (
    TURBINE_RECIPES,
)
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta

from ...dependencies.machinery.basic import RegisterMachine
from ...dependencies.machinery.interfaces import (
    EnergyOutputInterface,
    FluidInputInterface,
    FluidOutputInterface,
)
from ...transmitters.pipe_pressurized.logic import PumpConnectedNetworks

WATER = "minecraft:water"
PORT_FLUID_CAPACITY = 64000


@RegisterMachine
class TurbineGasInputPort(FluidInputInterface):
    block_name = TG.GAS_IN
    max_fluid_volume = PORT_FLUID_CAPACITY

    def CanAddFluid(self, fluid_id):
        return fluid_id in TURBINE_RECIPES and FluidInputInterface.CanAddFluid(
            self, fluid_id
        )

    def AddFluid(self, fluid_id, fluid_volume):
        from .core import TurbineGenerator

        if not self.CanAddFluid(fluid_id):
            return False, fluid_volume
        controller = self.getMachineRef()
        if isinstance(controller, TurbineGenerator) and controller.CanAddFluid(
            fluid_id
        ):
            accepted, remaining = controller.AddFluid(fluid_id, fluid_volume)
            if remaining <= 0:
                return accepted, 0
            stored, remaining = FluidInputInterface.AddFluid(self, fluid_id, remaining)
            return accepted or stored, remaining
        return FluidInputInterface.AddFluid(self, fluid_id, fluid_volume)

    def OnAddedFluid(self, fluid_id, added_fluid_volume):
        from .core import TurbineGenerator

        controller = self.getMachineRef()
        if not isinstance(controller, TurbineGenerator) or not controller.CanAddFluid(
            fluid_id
        ):
            return
        _, overflow = controller.AddFluid(fluid_id, added_fluid_volume)
        moved = added_fluid_volume - overflow
        if moved > 0:
            self.fluid_volume -= moved


@RegisterMachine
class TurbineCondensateOutputPort(FluidOutputInterface):
    block_name = TG.CONDENSATE_OUT
    max_fluid_volume = PORT_FLUID_CAPACITY

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        self._t = 0

    def CanAddFluid(self, fluid_id):
        return fluid_id == WATER and FluidOutputInterface.CanAddFluid(self, fluid_id)

    @SuperExecutorMeta.execute_super
    def OnTicking(self):
        if not self._t % 5:
            PumpConnectedNetworks(self.dim, self.x, self.y, self.z)
        self._t += 1



@RegisterMachine
class TurbineEnergyOutputPort(EnergyOutputInterface):
    block_name = TG.ENERGY_OUT
    energy_io_mode = (1, 1, 1, 1, 1, 1)

    def OutputPower(self, rf):
        controller = self.getMachineRef()
        if controller is None:
            return False, rf
        taken = controller.TakeoutPower(rf)
        if taken <= 0:
            return False, rf
        output, remaining = self._output_nearby(taken)
        controller.GivebackPower(remaining)
        return output, rf - taken + remaining


__all__ = [
    "TurbineCondensateOutputPort",
    "TurbineEnergyOutputPort",
    "TurbineGasInputPort",
]

# coding=utf-8
from stnc_scripts.stnc.common.define.enums.machinery import STNCMachinery
from ...dependencies.mini_jei.define import CategoryType, MachineRecipe, Input, Output


class NuclearMatterCentrifugeRecipe(MachineRecipe):
    recipe_icon_id = STNCMachinery.NUCLEAR_MATTER_CENTRIFUGE

    def __init__(
        self,
        input_fluid,
        output_fluid_1,
        output_fluid_2,
        power_cost,
        tick_duration,
    ):
        # type: (Input, Output, Output, int, int) -> None
        MachineRecipe.__init__(
            self,
            {CategoryType.FLUID: {0: input_fluid}},
            {CategoryType.FLUID: {1: output_fluid_1, 2: output_fluid_2}},
            power_cost,
            tick_duration,
        )
        self.input_fluid = input_fluid
        self.output_fluid_1 = output_fluid_1
        self.output_fluid_2 = output_fluid_2

    def Marshal(self):
        return {
            "input": self.input_fluid.to_dict(),
            "output_1": self.output_fluid_1.to_dict(),
            "output_2": self.output_fluid_2.to_dict(),
            "power_cost": self.power_cost,
            "tick_duration": self.tick_duration,
        }

    @classmethod
    def Unmarshal(cls, data):
        return cls(
            input_fluid=Input.from_dict(data["input"]),
            output_fluid_1=Output.from_dict(data["output_1"]),
            output_fluid_2=Output.from_dict(data["output_2"]),
            power_cost=data["power_cost"],
            tick_duration=data["tick_duration"],
        )

# coding=utf-8
from stnc_scripts.stnc.common.define.enums import machinery
from .define import CategoryType, MachineRecipe, Input, Output


class NuclearMatterCentrifugeRecipe(MachineRecipe):
    recipe_icon_id = machinery.NUCLEAR_MATTER_CENTRIFUGE

    def __init__(
        self,
        input_item,
        output_item_1,
        output_item_2,
        power_cost,
        tick_duration,
    ):
        # type: (Input, Output, Output, int, int) -> None
        MachineRecipe.__init__(
            self,
            {CategoryType.ITEM: {0: input_item}},
            {CategoryType.ITEM: {1: output_item_1, 2: output_item_2}},
            power_cost,
            tick_duration,
        )
        self.input_item = input_item
        self.output_item_1 = output_item_1
        self.output_item_2 = output_item_2

    def Marshal(self):
        return {
            "input": self.input_item.to_dict(),
            "output_1": self.output_item_1.to_dict(),
            "output_2": self.output_item_2.to_dict(),
            "power_cost": self.power_cost,
            "tick_duration": self.tick_duration,
        }

    @classmethod
    def Unmarshal(cls, data):
        return cls(
            input_item=Input.from_dict(data["input"]),
            output_item_1=Output.from_dict(data["output_1"]),
            output_item_2=Output.from_dict(data["output_2"]),
            power_cost=data["power_cost"],
            tick_duration=data["tick_duration"],
        )

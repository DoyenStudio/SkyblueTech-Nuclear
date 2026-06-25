# coding=utf-8
from stnc_scripts.stnc.common.define.enums.machinery import STNCMachinery
from ...dependencies.mini_jei.define import CategoryType, MachineRecipe, Input, Output


def _marshal_optional(element):
    # type: (Input | Output | None) -> dict | None
    return element.to_dict() if element is not None else None


def _unmarshal_input_optional(data):
    # type: (dict | None) -> Input | None
    return Input.from_dict(data) if data is not None else None


def _unmarshal_output_optional(data):
    # type: (dict | None) -> Output | None
    return Output.from_dict(data) if data is not None else None


class CompactReactorVesselRecipe(MachineRecipe):
    recipe_icon_id = STNCMachinery.COMPACT_REACTOR_VESSEL

    def __init__(
        self,
        input_item=None,  # type: Input | None
        input_fluid_1=None,  # type: Input | None
        input_fluid_2=None,  # type: Input | None
        input_fluid_3=None,  # type: Input | None
        output_item=None,  # type: Output | None
        output_fluid_1=None,  # type: Output | None
        output_fluid_2=None,  # type: Output | None
        output_fluid_3=None,  # type: Output | None
        power_cost=40,
        tick_duration=160,
    ):
        inputs = {}
        outputs = {}
        fluid_inputs = {}
        fluid_outputs = {}
        if input_item is not None:
            inputs[CategoryType.ITEM] = {0: input_item}
        if output_item is not None:
            outputs[CategoryType.ITEM] = {1: output_item}
        if input_fluid_1 is not None:
            fluid_inputs[0] = input_fluid_1
        if input_fluid_2 is not None:
            fluid_inputs[1] = input_fluid_2
        if input_fluid_3 is not None:
            fluid_inputs[2] = input_fluid_3
        if output_fluid_1 is not None:
            fluid_outputs[3] = output_fluid_1
        if output_fluid_2 is not None:
            fluid_outputs[4] = output_fluid_2
        if output_fluid_3 is not None:
            fluid_outputs[5] = output_fluid_3
        if fluid_inputs:
            inputs[CategoryType.FLUID] = fluid_inputs
        if fluid_outputs:
            outputs[CategoryType.FLUID] = fluid_outputs
        MachineRecipe.__init__(self, inputs, outputs, power_cost, tick_duration)
        self.input_item = input_item
        self.output_item = output_item
        self.input_fluid_1 = input_fluid_1
        self.input_fluid_2 = input_fluid_2
        self.output_fluid_1 = output_fluid_1
        self.output_fluid_2 = output_fluid_2
        self.output_fluid_3 = output_fluid_3
        self.input_fluid_3 = input_fluid_3

    def Marshal(self):
        return {
            "input_item": _marshal_optional(self.input_item),
            "input_fluid_1": _marshal_optional(self.input_fluid_1),
            "input_fluid_2": _marshal_optional(self.input_fluid_2),
            "input_fluid_3": _marshal_optional(self.input_fluid_3),
            "output_fluid_1": _marshal_optional(self.output_fluid_1),
            "output_fluid_2": _marshal_optional(self.output_fluid_2),
            "output_fluid_3": _marshal_optional(self.output_fluid_3),
            "output_item": _marshal_optional(self.output_item),
            "power_cost": self.power_cost,
            "tick_duration": self.tick_duration,
        }

    @classmethod
    def Unmarshal(cls, data):
        return cls(
            input_item=_unmarshal_input_optional(data["input_item"]),
            input_fluid_1=_unmarshal_input_optional(data["input_fluid_1"]),
            input_fluid_2=_unmarshal_input_optional(data["input_fluid_2"]),
            input_fluid_3=_unmarshal_input_optional(data["input_fluid_3"]),
            output_item=_unmarshal_output_optional(data["output_item"]),
            output_fluid_1=_unmarshal_output_optional(data["output_fluid_1"]),
            output_fluid_2=_unmarshal_output_optional(data["output_fluid_2"]),
            output_fluid_3=_unmarshal_output_optional(data["output_fluid_3"]),
            power_cost=data["power_cost"],
            tick_duration=data["tick_duration"],
        )

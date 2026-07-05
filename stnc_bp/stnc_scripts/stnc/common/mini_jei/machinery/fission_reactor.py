# coding=utf-8
from stnc_scripts.stnc.common.define.enums import STNCMachinery, FissionReactor
from ...dependencies.mini_jei.define import CategoryType, Recipe, Input, Output


class FissionReactorFuelRecipe(Recipe):
    recipe_icon_id = FissionReactor.CONTROLLER

    def __init__(
        self,
        fuel_bar_id,
        output_fuel_bar_id,
        neutron_produce_rate,
        heat_per_neutron,
        durability,
    ):
        # type: (str, str | None, int, float, int) -> None
        """
        裂变反应堆燃料配方。

        Args:
            fuel_bar_id (str): 燃料棒ID。
            output_fuel_bar_id (str | None, optional): 输出燃料棒ID。
            neutron_produce_rate (int): 每根装填燃料棒的中子产生速率(4面中的每一面)。
            heat_per_neutron (float): 燃料柱每吸收 1 个中子产生的热量。
            durability (int): 每根燃料棒可吸收的中子总数, 耗尽后变为枯竭燃料棒。
        """
        Recipe.__init__(
            self,
            {CategoryType.ITEM: {0: Input(fuel_bar_id)}},
            (
                {CategoryType.ITEM: {1: Output(output_fuel_bar_id)}}
                if output_fuel_bar_id
                else {}
            ),
        )
        self.fuel_bar_id = fuel_bar_id
        self.output_fuel_bar_id = output_fuel_bar_id
        self.neutron_produce_rate = neutron_produce_rate
        self.heat_per_neutron = heat_per_neutron
        self.durability = durability


class FissionReactorCoolantRecipe(Recipe):
    recipe_icon_id = FissionReactor.COOLANT_OUT

    def __init__(
        self,
        coolant_fluid_id,
        output_coolant_fluid_id,
        boiling_point,
        heat_absorb_per_mb,
        output_mb_per_input_mb,
    ):
        # type: (str, str, float, float, float) -> None
        """
        裂变反应堆冷却液配方。

        冷却为温度驱动: 冷却液柱温度高于沸点时冷却液才会气化吸热，
        气化速率与 (柱温 - 沸点) 成正比，而非与输入速率挂钩。

        Args:
            coolant_fluid_id (str): 冷却液 ID。
            output_coolant_fluid_id (str): 气化产物流体 ID。
            boiling_point (float): 沸点(K)。柱温低于此值时该冷却液不气化、不吸热。
            heat_absorb_per_mb (float): 每气化 1 mB 冷却液吸收的热量(潜热)。
            output_mb_per_input_mb (float): 每气化 1 mB 冷却液产出的气化产物量(mB)。
        """
        Recipe.__init__(
            self,
            {CategoryType.FLUID: {0: Input(coolant_fluid_id, 1)}},
            {CategoryType.FLUID: {1: Output(output_coolant_fluid_id, output_mb_per_input_mb)}},
        )
        self.coolant_fluid_id = coolant_fluid_id
        self.output_coolant_fluid_id = output_coolant_fluid_id
        self.boiling_point = boiling_point
        self.heat_absorb_per_mb = heat_absorb_per_mb
        self.output_mb_per_input_mb = output_mb_per_input_mb

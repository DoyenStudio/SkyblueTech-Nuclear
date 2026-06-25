# coding=utf-8
from ..dependencies.mini_jei import Input, Output
from ..define import enums
from ..dependencies import enum_lib as dep_enum
from ..dependencies.machinery_def import (
    CompressorRecipe,
    CompressorRecipes,
)

CompressorRecipes.add_recipe(
    CompressorRecipe(
        input_items={
            0: Input(dep_enum.tag_enum.PlateTag.LEAD, 1, is_tag=True),
            1: Input(dep_enum.tag_enum.PlateTag.SILVER, 1, is_tag=True),
            2: Input(dep_enum.tag_enum.PlateTag.NICKEL, 1, is_tag=True),
        },
        output_item=Output(enums.items.STNCItems.ANTINUCLEAR_PLATE),
        power_cost=50,
        tick_duration=160,
    )
)

# coding=utf-8
from ..dependencies.mini_jei import Input
from ..define import enums
from ..dependencies.enum_lib import id_enum as dep_enum
from ..dependencies.machinery_def import (
    TemplateAssemblerRecipe,
    TemplateAssemblerRecipes,
)

TemplateAssemblerRecipes.add_recipe(
    TemplateAssemblerRecipe(
        {
            0: Input(enums.items.STNCItems.URANIUM_FUEL_BAR_CORE, 2),
            1: Input(enums.items.STNCItems.ANTINUCLEAR_PLATE, 2),
            2: Input("minecraft:redstone", 8),
            3: Input(dep_enum.items.Plates.TIN, 2),
        },
        enums.items.STNCItems.URANIUM_FUEL_BAR,
        power_cost=40,
        tick_duration=160,
    )
)

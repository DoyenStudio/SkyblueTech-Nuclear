# coding=utf-8
from ..dependencies.mini_jei import Input
from ..define import enums
from ..dependencies.enum_lib import id_enum as dep_enum
from ..dependencies.machinery_def import (
    IndustrialResearchingRecipe,
    IndustrialResearchingRecipes,
)

IndustrialResearchingRecipes.add_recipe(
    IndustrialResearchingRecipe(
        [
            Input(enums.items.STNCItems.ANTINUCLEAR_PLATE, 16),
            Input("minecraft:redstone", 8),
            Input(dep_enum.items.Plates.TIN, 8),
        ],
        24,
        enums.items.STNCItems.URANIUM_FUEL_BAR,
    )
)

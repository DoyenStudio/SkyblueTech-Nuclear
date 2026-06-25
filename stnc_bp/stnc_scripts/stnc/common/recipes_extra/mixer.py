# coding=utf-8
from ..define import enums
from ..dependencies.machinery_def import MixerRecipe, MixerRecipes

MixerRecipes.add_recipe(
    MixerRecipe(
        enums.stnc_fluids.STNCCommon.FLUID_CONCRETE,
        500,
        enums.items.STNCItems.TINYDUST_UO2_235,
        9,
        enums.items.STNCItems.URANIUM_FUEL_BAR_CORE,
        1,
        power_cost=80,
        tick_duration=160,
    )
)

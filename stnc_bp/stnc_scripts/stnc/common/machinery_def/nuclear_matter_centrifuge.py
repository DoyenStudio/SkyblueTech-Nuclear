# coding=utf-8
from ..define.enums.machinery import STNCMachinery
from ..define.enums import stnc_fluids
from ..dependencies.mini_jei import RecipesCollection
from ..mini_jei.machinery.nuclear_matter_centrifuge import (
    MachineRecipe,
    NuclearMatterCentrifugeRecipe,
    Input,
    Output,
)

recipes = RecipesCollection(
    STNCMachinery.NUCLEAR_MATTER_CENTRIFUGE,
    NuclearMatterCentrifugeRecipe(
        Input(stnc_fluids.STNCAcidLike.UF6, 100),
        Output(stnc_fluids.STNCAcidLike.UF6_235, 2),
        Output(stnc_fluids.STNCAcidLike.UF6_238, 98),
        80,
        160,
    ),
)  # type: RecipesCollection[MachineRecipe]

STORE_RF_MAX = 14400
MAX_INPUT_FLUID_VOLUME = 2000
MAX_OUTPUT_FLUID_1_VOLUME = 1500
MAX_OUTPUT_FLUID_2_VOLUME = 1500

# coding=utf-8
from ..mini_jei.core import RecipesCollection
from ..define.enums import machinery
from ..mini_jei.machinery.nuclear_matter_centrifuge import (
    MachineRecipe,
    NuclearMatterCentrifugeRecipe,
)

recipes = RecipesCollection(
    machinery.NUCLEAR_MATTER_CENTRIFUGE,
)

STORE_RF_MAX = 14400

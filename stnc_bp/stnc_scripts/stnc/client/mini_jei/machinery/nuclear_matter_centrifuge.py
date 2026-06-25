# coding=utf-8
from stnc_scripts.stnc.common.define.enums import machinery
from stnc_scripts.stnc.common.mini_jei.machinery.nuclear_matter_centrifuge import (
    NuclearMatterCentrifugeRecipe,
)
from ...dependencies.mini_jei_lib import mini_jei


class NuclearMatterCentrifugeRecipeRenderer(
    mini_jei.machinery.default.MachineRecipeRenderer
):
    render_ui_def_name = "RecipeCheckerLib.nuclear_matter_centrifuge_recipes"
    recipe_icon_id = machinery.STNCMachinery.NUCLEAR_MATTER_CENTRIFUGE


NuclearMatterCentrifugeRecipe.SetRenderer(NuclearMatterCentrifugeRecipeRenderer)

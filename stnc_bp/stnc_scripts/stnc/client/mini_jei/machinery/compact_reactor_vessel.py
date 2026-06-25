# coding=utf-8
from stnc_scripts.stnc.common.define.enums import machinery
from stnc_scripts.stnc.common.mini_jei.machinery.compact_reactor_vessel import (
    CompactReactorVesselRecipe,
)
from ...dependencies.mini_jei_lib import mini_jei


class CompactReactorVesselRecipeRenderer(
    mini_jei.machinery.default.MachineRecipeRenderer
):
    render_ui_def_name = "RecipeCheckerLib.compact_reactor_vessel_recipes"
    recipe_icon_id = machinery.STNCMachinery.COMPACT_REACTOR_VESSEL


CompactReactorVesselRecipe.SetRenderer(CompactReactorVesselRecipeRenderer)

# coding=utf-8
from stnc_scripts.stnc.common.define.enums.multiblock import FissionReactor
from stnc_scripts.stnc.common.mini_jei.machinery.fission_reactor import (
    FissionReactorFuelRecipe,
    FissionReactorCoolantRecipe,
)
from ...dependencies.mini_jei_lib import mini_jei

# 裂变配方无 tick_duration, 用不含进度动画的基类
_RendererBase = mini_jei.machinery.define.MachineRecipeRendererBase


class FissionReactorFuelRecipeRenderer(_RendererBase):
    render_ui_def_name = "RecipeCheckerLib.fission_reactor_fuel_recipes"
    recipe_icon_id = FissionReactor.CONTROLLER

    def RenderInit(self, panel):
        _RendererBase.RenderInit(self, panel)
        recipe = self.recipe  # type: FissionReactorFuelRecipe
        panel["info_label1"].asLabel().SetText(
            "中子产率 %d/面/t  产热 %d/中子"
            % (recipe.neutron_produce_rate, recipe.heat_per_neutron)
        )
        panel["info_label2"].asLabel().SetText("单棒耐久 %d" % recipe.durability)


class FissionReactorCoolantRecipeRenderer(_RendererBase):
    render_ui_def_name = "RecipeCheckerLib.fission_reactor_coolant_recipes"
    recipe_icon_id = FissionReactor.COOLANT_OUT

    def RenderInit(self, panel):
        _RendererBase.RenderInit(self, panel)
        recipe = self.recipe
        panel["info_label1"].asLabel().SetText(
            "沸点 %dK  潜热 %d/mB  产率 1:%d"
            % (
                recipe.boiling_point,
                recipe.heat_absorb_per_mb,
                recipe.output_mb_per_input_mb,
            )
        )


FissionReactorFuelRecipe.SetRenderer(FissionReactorFuelRecipeRenderer)
FissionReactorCoolantRecipe.SetRenderer(FissionReactorCoolantRecipeRenderer)

# coding=utf-8
from stnc_scripts.tooldelta.internal import InServerEnv


if InServerEnv():
    import mod.server.extraServerApi as api
else:
    import mod.client.extraClientApi as api

recipe_checker_module = api.ImportModule(
    "skybluetech_scripts.skybluetech.client.ui.recipe_checker"
)

PushRecipeCheckerUI = recipe_checker_module.PushRecipeCheckerUI
AsRecipeCheckerBtn = recipe_checker_module.AsRecipeCheckerBtn
CheckRecipe = recipe_checker_module.CheckRecipe
CheckUsage = recipe_checker_module.CheckUsage
CheckRecipes = recipe_checker_module.CheckRecipes

RecipeCheckerUI = recipe_checker_module.RecipeCheckerUI
MiniJEIItemListUI = recipe_checker_module.MiniJEIItemListUI

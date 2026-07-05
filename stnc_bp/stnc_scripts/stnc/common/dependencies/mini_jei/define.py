# coding=utf-8
from stnc_scripts.tooldelta.internal import InServerEnv


if InServerEnv():
    import mod.server.extraServerApi as api
else:
    import mod.client.extraClientApi as api

define = api.ImportModule(
    "skybluetech_scripts.skybluetech.common.mini_jei.machinery.define"
)

CategoryType = define.CategoryType
Recipe = define.Recipe
MachineRecipe = define.MachineRecipe
Input = define.Input
Output = define.Output

__all__ = [
    "Recipe",
    "CategoryType",
    "MachineRecipe",
    "Input",
    "Output",
]

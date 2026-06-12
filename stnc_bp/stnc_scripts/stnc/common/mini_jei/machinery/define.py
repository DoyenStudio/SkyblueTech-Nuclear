# coding=utf-8
import mod.server.extraServerApi as serverApi

define = serverApi.ImportModule(
    "skybluetech_scripts.skybluetech.common.mini_jei.machinery.define"
)

CategoryType = define.CategoryType
MachineRecipe = define.MachineRecipe
Input = define.Input
Output = define.Output

__all__ = [
    "CategoryType",
    "MachineRecipe",
    "Input",
    "Output",
]

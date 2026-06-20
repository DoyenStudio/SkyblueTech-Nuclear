# coding=utf-8
from ..utils import ImportModule

mixer_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.machinery_def.mixer"
)
MixerRecipe = mixer_module.MixerRecipe
MixerRecipes = mixer_module.recipes

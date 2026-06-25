# coding=utf-8
from ..utils import ImportModule

# compressor
compressor_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.machinery_def.compressor"
)
CompressorRecipe = compressor_module.CompressorRecipe
CompressorRecipes = compressor_module.recipes

# mixer
mixer_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.machinery_def.mixer"
)
MixerRecipe = mixer_module.MixerRecipe
MixerRecipes = mixer_module.recipes

# template_assembler
template_assembler_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.machinery_def.template_assembler"
)
TemplateAssemblerRecipe = template_assembler_module.TemplateAssemblerRecipe
TemplateAssemblerRecipes = template_assembler_module.recipes

# industrial_researching
industrial_researching_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.misc.industrial_researching"
)
IndustrialResearchingRecipe = industrial_researching_module.IndustrialResearchingRecipe
IndustrialResearchingRecipes = (
    industrial_researching_module.all_researchings
)  # NOTE: 注意 这不是recipes

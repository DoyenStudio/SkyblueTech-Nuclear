# coding=utf-8
import mod.client.extraClientApi as api

utils_module = api.ImportModule(
    "skybluetech_scripts.skybluetech.client.ui.machinery.utils"
)

INFINITY = utils_module.INFINITY

FormatNum = utils_module.FormatNum
FormatRF = utils_module.FormatRF
FormatFluidVolume = utils_module.FormatFluidVolume
FormatKelvin = utils_module.FormatKelvin

UpdatePowerBar = utils_module.UpdatePowerBar
UpdateFlame = utils_module.UpdateFlame
UpdateGenericProgressL2R = utils_module.UpdateGenericProgressL2R
UpdateGenericProgressT2B = utils_module.UpdateGenericProgressT2B
UpdateGenericProgressB2T = utils_module.UpdateGenericProgressB2T
UpdateImageTransformColor = utils_module.UpdateImageTransformColor

GetStructureLackedBlocks = utils_module.GetStructureLackedBlocks

FluidDisplayer = utils_module.FluidDisplayer

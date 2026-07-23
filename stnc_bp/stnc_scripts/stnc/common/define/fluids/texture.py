# coding=utf-8
from ...dependencies.define.fluids import define, texture
from ..enums import stnc_fluids

BasicFluidTexture = define.BasicFluidTexture
RegisterFluidTexture = texture.RegisterFluidTexture

MOLTEN_METAL = BasicFluidTexture("textures/fluid/gray_molten_metal_static", 49, 5)
WATER = BasicFluidTexture("textures/fluid/basic_water_static", 32, 2)


RegisterFluidTexture(
    stnc_fluids.STNCCommon.FLUID_CONCRETE, MOLTEN_METAL, (128, 128, 128)
)
RegisterFluidTexture(stnc_fluids.STNCAcidLike.UF6, WATER, (27, 62, 51))
RegisterFluidTexture(stnc_fluids.STNCAcidLike.UF6_235, WATER, (27, 70, 51))
RegisterFluidTexture(stnc_fluids.STNCAcidLike.UF6_238, WATER, (27, 57, 51))
RegisterFluidTexture(stnc_fluids.STNCCommonGas.STEAM, WATER, (240, 240, 240))
RegisterFluidTexture(stnc_fluids.STNCAcid.ACID_HF, WATER, (0, 206, 182))

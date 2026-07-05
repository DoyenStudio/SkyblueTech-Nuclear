# coding=utf-8
from stnc_scripts.tooldelta.internal import InServerEnv


if InServerEnv():
    import mod.server.extraServerApi as api
else:
    import mod.client.extraClientApi as api

texture_module = api.ImportModule(
    "skybluetech_scripts.skybluetech.common.define.fluids.texture"
)

GetFluidTextureAndColor = texture_module.GetFluidTextureAndColor
RegisterFluidTexture = texture_module.RegisterFluidTexture


_STNC_FLUID_TEXTURES = (
    ("stnc:fluid_concrete", "textures/fluid/gray_molten_metal_still", (128, 128, 128)),
    (
        "stnc:flowing_fluid_concrete",
        "textures/fluid/gray_molten_metal_still",
        (128, 128, 128),
    ),
    ("stnc:matter_uf6", "textures/fluid/basic_water_static", (27, 62, 51)),
    ("stnc:matter_uf6_235", "textures/fluid/basic_water_static", (27, 70, 51)),
    ("stnc:matter_uf6_238", "textures/fluid/basic_water_static", (27, 57, 51)),
    (
        "stnc:flowing_matter_uf6",
        "textures/fluid/basic_water_flowing",
        (27, 62, 51),
    ),
    (
        "stnc:flowing_matter_uf6_235",
        "textures/fluid/basic_water_flowing",
        (27, 70, 51),
    ),
    (
        "stnc:flowing_matter_uf6_238",
        "textures/fluid/basic_water_flowing",
        (27, 57, 51),
    ),
    ("stnc:steam", "textures/fluid/basic_water_flowing", (240, 240, 240)),
    ("stnc:matter_acid_hf", "textures/fluid/basic_water_static", (0, 206, 182)),
    (
        "stnc:flowing_matter_acid_hf",
        "textures/fluid/basic_water_flowing",
        (0, 206, 182),
    ),
)


def RegisterStncFluidTextures():
    # type: () -> None
    for fluid_id, texture_path, color in _STNC_FLUID_TEXTURES:
        RegisterFluidTexture(fluid_id, texture_path, color)


RegisterStncFluidTextures()


__all__ = [
    "GetFluidTextureAndColor",
    "RegisterFluidTexture",
    "RegisterStncFluidTextures",
]

# coding=utf-8
from ...dependencies.fluids import Common, CommonGas, Acid, Gas


class STNCCommon(Common):
    FLUID_CONCRETE = "stnc:fluid_concrete"


class STNCCommonGas(CommonGas):
    STEAM = "stnc:steam"


class STNCAcid(Acid):
    ACID_HF = "stnc:matter_acid_hf"


class STNCAcidLike(Acid):
    UF6 = "stnc:matter_uf6"
    UF6_235 = "stnc:matter_uf6_235"
    UF6_238 = "stnc:matter_uf6_238"


class STNCGas(Gas):
    UF6 = STNCAcidLike.UF6
    UF6_235 = STNCAcidLike.UF6_235
    UF6_238 = STNCAcidLike.UF6_238

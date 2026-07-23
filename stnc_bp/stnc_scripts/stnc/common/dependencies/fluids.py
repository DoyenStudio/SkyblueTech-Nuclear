# coding=utf-8
from .utils import ImportModule

fluid_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.define.id_enum.fluids"
)

Common = fluid_module.Common
CommonGas = fluid_module.CommonGas
Gas = fluid_module.Gas
Acid = fluid_module.Acid

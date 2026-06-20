# coding=utf-8
from stnc_scripts.tooldelta.internal import InServerEnv


if InServerEnv():
    import mod.server.extraServerApi as api
else:
    import mod.client.extraClientApi as api


basic_module = api.ImportModule(
    "skybluetech_scripts.skybluetech.common.machinery_def.basic"
)


K_STORE_RF = basic_module.K_STORE_RF
K_DEACTIVE_FLAGS = basic_module.K_DEACTIVE_FLAGS
K_TICKS_LEFT = basic_module.K_TICKS_LEFT
K_PROGRESS = basic_module.K_PROGRESS
K_FLUID_ID = basic_module.K_FLUID_ID
K_FLUID_VOLUME = basic_module.K_FLUID_VOLUME
K_MAX_VOLUME = basic_module.K_MAX_VOLUME
K_HEAT_VALUE = basic_module.K_HEAT_VALUE
ENV_TEMPERATURE = basic_module.ENV_TEMPERATURE
K_DESTROY_FLAG = basic_module.K_DESTROY_FLAG
K_STRUCTURE_LACKED_BLOCKS = basic_module.K_STRUCTURE_LACKED_BLOCKS

FluidSlotClient = basic_module.FluidSlotClient
FluidSlotServer = basic_module.FluidSlotServer

__all__ = [
    "K_STORE_RF",
    "K_DEACTIVE_FLAGS",
    "K_TICKS_LEFT",
    "K_PROGRESS",
    "K_FLUID_ID",
    "K_FLUID_VOLUME",
    "K_MAX_VOLUME",
    "K_HEAT_VALUE",
    "ENV_TEMPERATURE",
    "K_DESTROY_FLAG",
    "K_STRUCTURE_LACKED_BLOCKS",
    "FluidSlotClient",
    "FluidSlotServer",
]

# coding=utf-8
import mod.server.extraServerApi as serverApi

constants = serverApi.ImportModule(
    "skybluetech_scripts.skybluetech.server.transmitters.constants"
)

FACING_ZHCN = constants.FACING_ZHCN
FACING_EN = constants.FACING_EN
DXYZ_FACING = constants.DXYZ_FACING
FACING_DXYZ = constants.FACING_DXYZ

__all__ = [
    "FACING_ZHCN",
    "FACING_EN",
    "DXYZ_FACING",
    "FACING_DXYZ",
]

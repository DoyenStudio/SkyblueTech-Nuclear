# coding=utf-8
import mod.server.extraServerApi as serverApi

pool = serverApi.ImportModule("skybluetech_scripts.skybluetech.server.machinery.pool")

GetMachine = pool.GetMachine
GetMachineStrict = pool.GetMachineStrict
GetMachineWithoutCls = pool.GetMachineWithoutCls

__all__ = [
    "GetMachine",
    "GetMachineStrict",
    "GetMachineWithoutCls",
]

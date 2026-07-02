# coding=utf-8
import mod.server.extraServerApi as serverApi

interfaces = serverApi.ImportModule(
    "skybluetech_scripts.skybluetech.server.machinery.interfaces"
)

EnergyInputInterface = interfaces.EnergyInputInterface
EnergyOutputInterface = interfaces.EnergyOutputInterface
FluidInputInterface = interfaces.FluidInputInterface
FluidOutputInterface = interfaces.FluidOutputInterface
ItemInputInterface = interfaces.ItemInputInterface
ItemOutputInterface = interfaces.ItemOutputInterface

__all__ = [
    "EnergyInputInterface",
    "EnergyOutputInterface",
    "FluidInputInterface",
    "FluidOutputInterface",
    "ItemInputInterface",
    "ItemOutputInterface",
]

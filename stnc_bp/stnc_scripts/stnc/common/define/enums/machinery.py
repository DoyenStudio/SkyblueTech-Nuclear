# coding=utf-8
from ...dependencies.machinery import SimpleEnum


class STNCMachinery(SimpleEnum):
    NUCLEAR_MATTER_CENTRIFUGE = "stnc:nuclear_matter_centrifuge"
    COMPACT_REACTOR_VESSEL = "stnc:compact_reactor_vessel"
    LIQUID_PRESSURIZER = "stnc:liquid_pressurizer"
    PRESSURIZED_WATER_DRAIN = "stnc:pressurized_water_drain"

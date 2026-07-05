# coding=utf-8
from ...dependencies.machinery import SimpleEnum


class FissionReactor(SimpleEnum):
    FRAME = "stnc:fission_reactor_frame"
    GLASS = "stnc:hardened_reactor_glass"
    CONTROLLER = "stnc:fission_reactor_controller"
    COOLANT_IN = "stnc:fission_reactor_fluid_io1"
    COOLANT_OUT = "stnc:fission_reactor_fluid_io2"
    FUEL_IN = "stnc:fission_reactor_item_io1"
    FUEL_OUT = "stnc:fission_reactor_item_io2"
    COOLANT_COL = "stnc:fr_coolant_column"
    FUEL_COL = "stnc:fr_fuel_column"
    HEAT_SPREADER = "stnc:fr_heat_spreader"
    NEUTRON_COL = "stnc:fr_neutron_reflector_col"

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

class LightFissionReactor(SimpleEnum):
    FRAME = "stnc:lfr_frame"
    GLASS = "stnc:hardened_reactor_glass"
    CONTROLLER = "stnc:lfr_controller"
    COOLANT_IN = "stnc:lfr_fluid_io1"
    COOLANT_OUT = "stnc:lfr_fluid_io2"
    FUEL_IN = "stnc:lfr_item_io1"
    FUEL_OUT = "stnc:lfr_item_io2"
    FUEL_COL = "stnc:lfr_fuel_column"


class TurbineGenerator(SimpleEnum):
    FRAME = "stnc:tg_frame"
    GLASS = "stnc:hardened_reactor_glass"
    CONTROLLER = "stnc:tg_controller"
    GAS_IN = "stnc:tg_fluid_io1"
    CONDENSATE_OUT = "stnc:tg_fluid_io2"
    CONDENSATOR = "stnc:tg_condensator"
    ENERGY_OUT = "stnc:tg_energy_io2"
    ROTOR_SUPPORTER = "stnc:tg_rotor_supporter"
    ROTOR = "stnc:tg_rotor"
    ELECTROMAGNETIC_GENERATOR = "stnc:tg_elecmagnetic_generator"

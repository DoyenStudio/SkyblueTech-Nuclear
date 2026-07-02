# coding=utf-8
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta
from ...common.define.enums.machinery import STNCMachinery
from ...common.machinery_def.compact_reactor_vessel import (
    recipes as Recipes,
    STORE_RF_MAX,
    MAX_FLUID_VOLUMES,
)
from ..dependencies.machinery.basic import (
    RegisterMachine,
    Processor,
    MultiFluidContainer,
)


@RegisterMachine
class CompactReactorVessel(MultiFluidContainer, Processor):
    block_name = STNCMachinery.COMPACT_REACTOR_VESSEL
    store_rf_max = STORE_RF_MAX
    dump_progress_to_block_entity_data = True
    process_item = True
    process_fluid = True
    recipes = Recipes
    input_slots = (0,)
    output_slots = (1,)
    upgrade_slot_start = 2
    upgrade_slots = 4
    fluid_input_slots = {0, 1, 2}
    fluid_output_slots = {3, 4, 5}
    fluid_slot_max_volumes = MAX_FLUID_VOLUMES

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        pass

    @SuperExecutorMeta.execute_super
    def OnAddedFluid(self, slot, fluid_id, fluid_volume, is_final):
        pass

    @SuperExecutorMeta.execute_super
    def OnReducedFluid(self, slot, fluid_id, reduced_fluid_volume, is_final):
        pass

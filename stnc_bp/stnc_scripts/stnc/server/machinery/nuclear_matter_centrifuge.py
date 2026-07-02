# coding=utf-8
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta
from ...common.define.enums.machinery import STNCMachinery
from ...common.machinery_def.nuclear_matter_centrifuge import (
    recipes as Recipes,
    STORE_RF_MAX,
    MAX_INPUT_FLUID_VOLUME,
    MAX_OUTPUT_FLUID_1_VOLUME,
    MAX_OUTPUT_FLUID_2_VOLUME,
)
from ..dependencies.machinery.basic import (
    RegisterMachine,
    Processor,
    MultiFluidContainer,
)


@RegisterMachine
class NuclearMatterCentrifuge(MultiFluidContainer, Processor):
    block_name = STNCMachinery.NUCLEAR_MATTER_CENTRIFUGE
    store_rf_max = STORE_RF_MAX
    dump_progress_to_block_entity_data = True
    process_fluid = True
    recipes = Recipes
    upgrade_slot_start = 0
    upgrade_slots = 4
    fluid_input_slots = {0}
    fluid_output_slots = {1, 2}
    fluid_slot_max_volumes = (
        MAX_INPUT_FLUID_VOLUME,
        MAX_OUTPUT_FLUID_1_VOLUME,
        MAX_OUTPUT_FLUID_2_VOLUME,
    )

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        pass

    @SuperExecutorMeta.execute_super
    def OnAddedFluid(self, slot, fluid_id, fluid_volume, is_final):
        pass

    @SuperExecutorMeta.execute_super
    def OnReducedFluid(self, slot, fluid_id, reduced_fluid_volume, is_final):
        pass

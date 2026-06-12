# coding=utf-8
from ...common.define.enums.machinery import NUCLEAR_MATTER_CENTRIFUGE as MACHINE_ID
from ...common.machinery_def.nuclear_matter_centrifuge import (
    recipes as Recipes,
    STORE_RF_MAX,
)
from .basic import RegisterMachine, Processor


@RegisterMachine
class NuclearMatterCentrifugeProcessor(Processor):
    block_name = MACHINE_ID
    store_rf_max = STORE_RF_MAX
    dump_progress_to_block_entity_data = True
    process_item = True
    recipes = Recipes
    input_slots = (0,)
    output_slots = (1, 2)
    upgrade_slot_start = 3
    upgrade_slots = 4

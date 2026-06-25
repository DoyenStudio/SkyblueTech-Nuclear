# coding=utf-8
from ..dependencies.enum_lib import id_enum as dep_enum, tag_enum as dep_tag_enum
from ..define import enums
from ..dependencies.mini_jei import RecipesCollection
from ..mini_jei.machinery.compact_reactor_vessel import (
    MachineRecipe,
    CompactReactorVesselRecipe,
    Input,
    Output,
)

recipes = RecipesCollection(
    enums.machinery.STNCMachinery.COMPACT_REACTOR_VESSEL,
    CompactReactorVesselRecipe(
        input_item=Input(dep_enum.items.Dusts.CONCRETE, 4),
        input_fluid_1=Input(dep_enum.fluids.CommonLiquid.DISTILLED_WATER, 1000),
        output_fluid_1=Output(enums.stnc_fluids.STNCCommon.FLUID_CONCRETE, 1000),
    ),
    CompactReactorVesselRecipe(
        input_fluid_1=Input(enums.stnc_fluids.STNCAcidLike.UF6_235, 200),
        input_fluid_2=Input(dep_enum.fluids.CommonGas.WATER_VAPOR, 100),
        input_fluid_3=Input(dep_enum.fluids.CommonGas.HYDROGEN, 200),
        output_item=Output(enums.items.STNCItems.TINYDUST_UO2_235, 1),
        output_fluid_1=Output(enums.stnc_fluids.STNCAcid.ACID_HF, 384),
    ),
    CompactReactorVesselRecipe(
        input_fluid_1=Input(enums.stnc_fluids.STNCAcidLike.UF6_238, 200),
        input_fluid_2=Input(dep_enum.fluids.CommonGas.WATER_VAPOR, 100),
        input_fluid_3=Input(dep_enum.fluids.CommonGas.HYDROGEN, 200),
        output_item=Output(enums.items.STNCItems.TINYDUST_UO2_238, 1),
        output_fluid_1=Output(enums.stnc_fluids.STNCAcid.ACID_HF, 384),
    ),
    CompactReactorVesselRecipe(
        input_fluid_1=Input(dep_enum.fluids.Acid.SULFURIC_ACID, 100),
        input_fluid_2=Input(dep_enum.fluids.Acid.SO3, 100),
        output_fluid_1=Output(dep_enum.fluids.Acid.CONCENTRATED_SULFURIC_ACID, 200),
    ),
    CompactReactorVesselRecipe(
        input_item=Input("minecraft:glowstone_dust", 1),
        input_fluid_1=Input(dep_enum.fluids.Acid.CONCENTRATED_SULFURIC_ACID, 400),
        output_item=Output(enums.items.STNCItems.GYPSUM_DUST, 1),
        output_fluid_1=Output(enums.stnc_fluids.STNCAcid.ACID_HF, 100),
        output_fluid_2=Output(dep_enum.fluids.Acid.CONCENTRATED_SULFURIC_ACID, 300),
    ),
    CompactReactorVesselRecipe(
        input_item=Input(dep_tag_enum.items.DustTag.URANIUM, 1, is_tag=True),
        input_fluid_1=Input(enums.stnc_fluids.STNCAcid.ACID_HF, 400),
        output_fluid_1=Output(enums.stnc_fluids.STNCAcidLike.UF6, 200),
    ),
)  # type: RecipesCollection[MachineRecipe]

STORE_RF_MAX = 14400
MAX_INPUT_FLUID_1_VOLUME = 1500
MAX_INPUT_FLUID_2_VOLUME = 1500
MAX_INPUT_FLUID_3_VOLUME = 2000
MAX_OUTPUT_FLUID_1_VOLUME = 1500
MAX_OUTPUT_FLUID_2_VOLUME = 1500
MAX_OUTPUT_FLUID_3_VOLUME = 2000
MAX_FLUID_VOLUMES = (
    MAX_INPUT_FLUID_1_VOLUME,
    MAX_INPUT_FLUID_2_VOLUME,
    MAX_INPUT_FLUID_3_VOLUME,
    MAX_OUTPUT_FLUID_1_VOLUME,
    MAX_OUTPUT_FLUID_2_VOLUME,
    MAX_OUTPUT_FLUID_3_VOLUME,
)

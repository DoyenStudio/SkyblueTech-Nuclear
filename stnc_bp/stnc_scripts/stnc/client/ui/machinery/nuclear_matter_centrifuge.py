# coding=utf-8
from stnc_scripts.tooldelta.api.client import GetBlockEntityData
from stnc_scripts.tooldelta.ui import RegistToolDeltaScreen, ToolDeltaScreen
from stnc_scripts.tooldelta.utils.nbt import GetValueWithDefault as GetValue
from stnc_scripts.stnc.common.machinery_def.basic import (
    K_STORE_RF,
    K_PROGRESS,
    FluidSlotClient,
)
from stnc_scripts.stnc.common.machinery_def.nuclear_matter_centrifuge import (
    recipes,
    STORE_RF_MAX,
    MAX_INPUT_FLUID_VOLUME,
    MAX_OUTPUT_FLUID_1_VOLUME,
    MAX_OUTPUT_FLUID_2_VOLUME,
)
from ...dependencies.define_ex import MachinePanelUIProxyEx, MAIN_PATH
from ...dependencies.utils import (
    UpdateGenericProgressL2R,
    UpdatePowerBar,
    FluidDisplayer,
)
from ..machinery_extra_pages import PipeSettingsPageIndirectional
from ..recipe_checker import AsRecipeCheckerBtn


POWER_PATH = MAIN_PATH / "power_bar"
INPUT_FLUID_PATH = MAIN_PATH / "input_fluid"
OUTPUT_FLUID_1_PATH = MAIN_PATH / "output_fluid1"
OUTPUT_FLUID_2_PATH = MAIN_PATH / "output_fluid2"
PROGRESS_PATH = MAIN_PATH / "progress"


@RegistToolDeltaScreen("NuclearMatterCentrifugeUI.main", is_proxy=True)  # pyright: ignore[reportArgumentType]
class NuclearMatterCentrifugeUI(MachinePanelUIProxyEx):
    available_extra_pages = (PipeSettingsPageIndirectional,)

    def OnCreate(self):
        self.power_bar = self.GetElement(POWER_PATH)
        self.input_fluid_displayer = FluidDisplayer(self.GetElement(INPUT_FLUID_PATH))
        self.output_fluid_1_displayer = FluidDisplayer(
            self.GetElement(OUTPUT_FLUID_1_PATH)
        )
        self.output_fluid_2_displayer = FluidDisplayer(
            self.GetElement(OUTPUT_FLUID_2_PATH)
        )
        self.progress = self.GetElement(PROGRESS_PATH)
        AsRecipeCheckerBtn(
            self.GetElement(MAIN_PATH / "recipe_check_btn").asButton(),
            recipes,
        )

    def OnTicking(self):
        data = GetBlockEntityData(*self.pos[1:])
        if data is None:
            return
        data = data["exData"]
        store_rf = GetValue(data, K_STORE_RF, 0)
        progress = GetValue(data, K_PROGRESS, 0)
        input_gas = FluidSlotClient(data, 0)
        output_gas = FluidSlotClient(data, 1)
        UpdatePowerBar(self.power_bar, store_rf, STORE_RF_MAX)
        UpdateGenericProgressL2R(self.progress, progress)
        self.input_fluid_displayer.update(
            input_gas.fluid_id, input_gas.volume, MAX_INPUT_FLUID_VOLUME
        )
        self.output_fluid_1_displayer.update(
            output_gas.fluid_id, output_gas.volume, MAX_OUTPUT_FLUID_1_VOLUME
        )
        self.output_fluid_2_displayer.update(
            output_gas.fluid_id, output_gas.volume, MAX_OUTPUT_FLUID_2_VOLUME
        )

# coding=utf-8
"""涡轮发电机控制器面板。"""

import math

from stnc_scripts.tooldelta.api.client import GetBlockEntityData
from stnc_scripts.tooldelta.ui import Binder, RegistToolDeltaScreen
from stnc_scripts.tooldelta.ui.utils import SCREEN_BASE_PATH
from stnc_scripts.tooldelta.utils.nbt import (
    GetValueWithDefault as GetValue,
    NBT2Py,
)
from stnc_scripts.stnc.common.machinery_def.basic import (
    K_FLUID_ID,
    K_FLUID_VOLUME,
    K_MAX_VOLUME,
)
from stnc_scripts.stnc.common.machinery_def.turbine_generator import (
    K_CONDENSATION_RATE,
    K_ENERGY_RATE,
    K_FAIL_POS,
    K_FAIL_REASON,
    K_FORMED,
    K_GAS_INPUT_RATE,
    K_MAX_CONDENSATION_RATE,
    STRUCTURE_FAIL_TEXT,
)
from ...dependencies.define import MachinePanelUIProxy
from ...dependencies.utils import (
    FluidDisplayer,
    FormatFluidVolume,
    FormatNum,
    FormatRF,
)


MAIN_PATH = SCREEN_BASE_PATH / "root_panel/bg_upper/main"
GAS_TIP_PATH = MAIN_PATH / "input_gas_disp_tip"
GAS_DISPLAY_PATH = MAIN_PATH / "input_gas_display"
INPUT_RATE_PATH = MAIN_PATH / "databoard/input_rate_speed"
CONDENSATION_RATE_PATH = MAIN_PATH / "databoard/coolant_rate"
ENERGY_RATE_PATH = MAIN_PATH / "databoard/power_output"
RATE_BAR_PATH = MAIN_PATH / "databoard/rate_bar_disp/bar"
STRUCTURE_TIP_PATH = MAIN_PATH / "structure_not_found_tip"
STRUCTURE_DESC_PATH = STRUCTURE_TIP_PATH / "desc_label"


def _format_fluid_rate(rate):
    # type: (float) -> str
    return "%smB/t" % FormatNum(rate, "%g%s")


@RegistToolDeltaScreen(  # pyright: ignore[reportArgumentType]
    "TurbineGeneratorUI.main", is_proxy=True
)
class TurbineGeneratorUI(MachinePanelUIProxy):
    def OnCreate(self):
        self.gas_displayer = FluidDisplayer(self.GetElement(GAS_DISPLAY_PATH))
        self.gas_tip_label = self.GetElement(GAS_TIP_PATH).asLabel()
        self.input_rate_label = self.GetElement(INPUT_RATE_PATH).asLabel()
        self.condensation_rate_label = self.GetElement(
            CONDENSATION_RATE_PATH
        ).asLabel()
        self.energy_rate_label = self.GetElement(ENERGY_RATE_PATH).asLabel()
        self.rate_bar = self.GetElement(RATE_BAR_PATH).asImage()
        self.structure_tip = self.GetElement(STRUCTURE_TIP_PATH)
        self.structure_desc_label = self.GetElement(
            STRUCTURE_DESC_PATH
        ).asLabel()
        self._blade_rotation = 0.0
        self._last_structure_failure = None

    def OnTicking(self):
        data = GetBlockEntityData(*self.pos[1:])
        if data is None:
            return
        data = data["exData"]
        formed = bool(GetValue(data, K_FORMED, False))
        gas_input_rate = max(0.0, GetValue(data, K_GAS_INPUT_RATE, 0.0))
        condensation_rate = max(
            0.0, GetValue(data, K_CONDENSATION_RATE, 0.0)
        )
        energy_rate = max(0, GetValue(data, K_ENERGY_RATE, 0))
        max_condensation_rate = max(
            0.0, GetValue(data, K_MAX_CONDENSATION_RATE, 0.0)
        )

        if formed:
            gas_volume = GetValue(data, K_FLUID_VOLUME, 0.0)
            self.gas_displayer.update(
                GetValue(data, K_FLUID_ID, None),
                gas_volume,
                max(GetValue(data, K_MAX_VOLUME, 0.0), 1.0),
            )
            self.gas_tip_label.SetText(FormatFluidVolume(gas_volume))
        else:
            self.gas_displayer.update(None, 0.0, 1.0)
            self.gas_tip_label.SetText(FormatFluidVolume(0.0))
        self.input_rate_label.SetText(_format_fluid_rate(gas_input_rate))
        self.condensation_rate_label.SetText(
            _format_fluid_rate(condensation_rate)
        )
        self.energy_rate_label.SetText("%s/t" % FormatRF(energy_rate))
        rate_ratio = 0.0
        if max_condensation_rate > 0:
            rate_ratio = min(1.0, condensation_rate / max_condensation_rate)
        self.rate_bar.SetSpriteClipRatio("fromTopToBottom", 1.0 - rate_ratio)
        self._update_blade_rotation(condensation_rate)
        self._update_structure_tip(data, formed)

    def _update_blade_rotation(self, condensation_rate):
        # 100 mB/t 和 1000 mB/t 分别对应每 tick 4 度与 8 度。
        if condensation_rate <= 0:
            return
        degrees_per_tick = (
            4.0
            * math.log(1.0 + condensation_rate / 12.5)
            / math.log(9.0)
        )
        self._blade_rotation = (
            self._blade_rotation + degrees_per_tick
        ) % 360.0

    def _update_structure_tip(self, data, formed):
        reason = GetValue(data, K_FAIL_REASON, "")
        fail_pos = tuple(NBT2Py(data.get(K_FAIL_POS)) or ())
        failure = (formed, reason, fail_pos)
        if failure == self._last_structure_failure:
            return
        self._last_structure_failure = failure
        self.structure_tip.SetVisible(not formed)
        if formed:
            return
        text = STRUCTURE_FAIL_TEXT.get(reason, "多方块结构未完成")
        if fail_pos and fail_pos != tuple(self.pos[1:]):
            text += "\n位于 (%d, %d, %d)" % fail_pos
        self.structure_desc_label.SetText(text)

    @Binder.binding(Binder.BF_BindFloat, "#TurbineGeneratorUI.blade_rotation")
    def get_blade_rotation(self):
        # type: () -> float
        print(self._blade_rotation, "°")
        return self._blade_rotation

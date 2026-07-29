# coding=utf-8
from stnc_scripts.tooldelta.api.client import GetBlockEntityData
from stnc_scripts.tooldelta.ui import RegistToolDeltaScreen
from stnc_scripts.tooldelta.ui.utils import SCREEN_BASE_PATH
from stnc_scripts.tooldelta.utils.nbt import (
    GetValueWithDefault as GetValue,
    NBT2Py,
)
from stnc_scripts.stnc.common.events.machinery.light_fission_reactor import (
    LightFissionReactorSetRunningRequest,
)
from stnc_scripts.stnc.common.machinery_def.basic import (
    K_FLUID_ID,
    K_FLUID_VOLUME,
    K_MAX_VOLUME,
)
from stnc_scripts.stnc.common.machinery_def.light_fission_reactor import (
    K_COOLANT_CONSUMPTION_RATE,
    K_FAIL_POS,
    K_FAIL_REASON,
    K_FORMED,
    K_HEAT,
    MELTDOWN_TEMPERATURE,
    STRUCTURE_FAIL_TEXT,
)
from ...dependencies.define import MachinePanelUIProxy
from ...dependencies.utils import FluidDisplayer


MAIN_PATH = SCREEN_BASE_PATH / "root_panel/bg_upper/main"
COOLANT_PATH = MAIN_PATH / "coolant_display"
TEMP_PATH = MAIN_PATH / "databoard/reactor_temperature"
COOL_RATE_PATH = MAIN_PATH / "databoard/steam_gen_speed"
DAMAGE_PATH = MAIN_PATH / "databoard/broken_progress"
TEMP_BAR_PATH = MAIN_PATH / "databoard/kelvin_disp/bar"
STRUCTURE_TIP_PATH = MAIN_PATH / "structure_not_found_tip"
STRUCTURE_DESC_PATH = STRUCTURE_TIP_PATH / "desc_label"
LAUNCH_BTN_PATH = MAIN_PATH / "launch_btn"
STOP_BTN_PATH = MAIN_PATH / "stop_btn"


@RegistToolDeltaScreen("LightFissionReactorUI.main", is_proxy=True)  # pyright: ignore[reportArgumentType]
class LightFissionReactorUI(MachinePanelUIProxy):
    def OnCreate(self):
        self.coolant_displayer = FluidDisplayer(
            self.GetElement(COOLANT_PATH)
        )
        self.temperature_label = self.GetElement(TEMP_PATH).asLabel()
        self.cool_rate_label = self.GetElement(COOL_RATE_PATH).asLabel()
        self.damage_label = self.GetElement(DAMAGE_PATH).asLabel()
        self.temperature_bar = self.GetElement(TEMP_BAR_PATH).asImage()
        self.structure_tip = self.GetElement(STRUCTURE_TIP_PATH)
        self.structure_desc_label = self.GetElement(
            STRUCTURE_DESC_PATH
        ).asLabel()
        self._last_structure_failure = None
        self.GetElement(LAUNCH_BTN_PATH).asButton().SetCallback(
            self.on_launch
        )
        self.GetElement(STOP_BTN_PATH).asButton().SetCallback(self.on_stop)

    def OnTicking(self):
        data = GetBlockEntityData(*self.pos[1:])
        if data is None:
            return
        data = data["exData"]
        formed = bool(GetValue(data, K_FORMED, False))
        fluid_id = GetValue(data, K_FLUID_ID, None)
        fluid_volume = GetValue(data, K_FLUID_VOLUME, 0.0)
        max_fluid_volume = GetValue(data, K_MAX_VOLUME, 0.0)
        temperature = max(0.0, GetValue(data, K_HEAT, 0.0) / 20.0)
        coolant_rate = max(
            0.0, GetValue(data, K_COOLANT_CONSUMPTION_RATE, 0.0)
        )

        if formed:
            self.coolant_displayer.update(
                fluid_id,
                fluid_volume,
                max(max_fluid_volume, 1.0),
            )
        else:
            self.coolant_displayer.update(None, 0.0, 1.0)
        self.temperature_label.SetText("%.0fK/1.6kK" % temperature)
        self.cool_rate_label.SetText("%d mB/s" % int(coolant_rate))
        self.damage_label.SetText("0%")
        temperature_ratio = min(
            1.0, temperature / MELTDOWN_TEMPERATURE
        )
        self.temperature_bar.SetSpriteClipRatio(
            "fromTopToBottom", 1.0 - temperature_ratio
        )
        self._update_structure_tip(data, formed)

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

    def on_launch(self, _):
        _, x, y, z = self.pos
        LightFissionReactorSetRunningRequest(x, y, z, True).send()

    def on_stop(self, _):
        _, x, y, z = self.pos
        LightFissionReactorSetRunningRequest(x, y, z, False).send()

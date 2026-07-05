# coding=utf-8
from stnc_scripts.tooldelta.api.client import GetBlockEntityData
from stnc_scripts.tooldelta.ui import RegistToolDeltaScreen
from stnc_scripts.tooldelta.utils.nbt import GetValueWithDefault as GetValue
from stnc_scripts.stnc.common.machinery_def.basic import (
    K_STORE_RF,
    K_FLUID_ID,
    K_FLUID_VOLUME,
)
from stnc_scripts.stnc.common.machinery_def.liquid_pressurizer import (
    STORE_RF_MAX,
    MAX_FLUID_VOLUME,
    K_TARGET_STATE,
    K_PUMP_RATE,
    STATE_NO_TARGET,
    STATE_IDLE,
    STATE_WORKING,
)
from ...dependencies.define_ex import MachinePanelUIProxyEx, MAIN_PATH
from ...dependencies.utils import UpdatePowerBar, FluidDisplayer
from ..machinery_extra_pages import PipeSettingsPage


POWER_PATH = MAIN_PATH / "power_bar"
FLUID_PATH = MAIN_PATH / "fluid_display"
TARGET_TIP_PATH = MAIN_PATH / "target_tip"
RATE_LABEL_PATH = MAIN_PATH / "rate_label"

STATE_TEXTS = {
    STATE_NO_TARGET: "无抽取目标",
    STATE_IDLE: "就绪",
    STATE_WORKING: "抽取中",
}


@RegistToolDeltaScreen("LiquidPressurizerUI.main", is_proxy=True)  # pyright: ignore[reportArgumentType]
class LiquidPressurizerUI(MachinePanelUIProxyEx):
    available_extra_pages = (PipeSettingsPage,)

    def OnCreate(self):
        self.power_bar = self.GetElement(POWER_PATH)
        self.fluid_displayer = FluidDisplayer(self.GetElement(FLUID_PATH))
        self.target_tip = self.GetElement(TARGET_TIP_PATH).asLabel()
        self.rate_label = self.GetElement(RATE_LABEL_PATH).asLabel()

    def OnTicking(self):
        data = GetBlockEntityData(*self.pos[1:])
        if data is None:
            return
        data = data["exData"]
        store_rf = GetValue(data, K_STORE_RF, 0)
        fluid_id = GetValue(data, K_FLUID_ID, None)
        fluid_volume = GetValue(data, K_FLUID_VOLUME, 0)
        target_state = GetValue(data, K_TARGET_STATE, STATE_NO_TARGET)
        pump_rate = GetValue(data, K_PUMP_RATE, 0.0)
        UpdatePowerBar(self.power_bar, store_rf, STORE_RF_MAX)
        self.fluid_displayer.update(fluid_id, fluid_volume, MAX_FLUID_VOLUME)
        self.target_tip.SetText(STATE_TEXTS.get(target_state, "未知状态"))
        self.rate_label.SetText("%.1fmB/t" % pump_rate)

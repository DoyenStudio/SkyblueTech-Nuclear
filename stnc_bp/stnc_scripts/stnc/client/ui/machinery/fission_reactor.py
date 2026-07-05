# coding=utf-8
"""裂变反应堆控制器面板: 轮询控制器 bdata 渲染冷却液罐/数据板/结构俯视网格。"""

from stnc_scripts.tooldelta.api.client import GetBlockEntityData, GetItemHoverName
from stnc_scripts.tooldelta.define import Item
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
from stnc_scripts.stnc.common.machinery_def.fission_reactor import (
    AMBIENT_KELVIN,
    CELL_AIR,
    CELL_COOLANT,
    CELL_FUEL,
    CELL_HEAT,
    CELL_NEUTRON,
    K_FAIL_POS,
    K_FAIL_REASON,
    K_STRUCT_OK,
    K_UI_COOL_RATE,
    K_UI_ITEMS,
    K_UI_MAX_TEMP,
    K_UI_SIDE,
    K_UI_TYPES,
    STRUCTURE_FAIL_TEXT,
    coolant_recipes,
    fuel_recipes,
)
from ...dependencies.define import MachinePanelUIProxy
from ...dependencies.utils import FluidDisplayer

# 本 UI 的布局为 root_panel/bg_upper/main(上下分体背景), 不用基础 mod 的 MAIN_PATH
FR_MAIN_PATH = SCREEN_BASE_PATH / "root_panel/bg_upper/main"
COOLANT_PATH = FR_MAIN_PATH / "coolant_display"
TEMP_PATH = FR_MAIN_PATH / "databoard/reactor_temperature"
RATE_PATH = FR_MAIN_PATH / "databoard/steam_gen_speed"
STRUCTURE_TIP_PATH = FR_MAIN_PATH / "structure_not_found_tip"
STRUCTURE_DESC_PATH = STRUCTURE_TIP_PATH / "desc_label"

GRID_COLLECTION = "fission_reactor_view_grid"
# inventory_item_renderer 的空物品 id_aux(不渲染)
EMPTY_ITEM_ID_AUX = 131072


@RegistToolDeltaScreen("FissionReactorUI.main", is_proxy=True)  # pyright: ignore[reportArgumentType]
class FissionReactorUI(MachinePanelUIProxy):
    def OnCreate(self):
        self._side = 0
        self._types = []  # type: list[int]
        self._item_ids = []  # type: list[str]
        self._item_auxes = []  # type: list[int]
        self._aux_cache = {}  # type: dict[str, int]
        self.coolant_displayer = FluidDisplayer(self.GetElement(COOLANT_PATH))
        self.temp_label = self.GetElement(TEMP_PATH)
        self.rate_label = self.GetElement(RATE_PATH)
        self.structure_tip = self.GetElement(STRUCTURE_TIP_PATH)
        self.structure_desc_label = self.GetElement(STRUCTURE_DESC_PATH).asLabel()
        self._last_fail = None  # type: tuple | None

    def OnTicking(self):
        data = GetBlockEntityData(*self.pos[1:])
        if data is None:
            return
        data = data["exData"]
        self._side = GetValue(data, K_UI_SIDE, 0)
        self._types = NBT2Py(data.get(K_UI_TYPES)) or []
        item_ids = NBT2Py(data.get(K_UI_ITEMS)) or []
        self._item_ids = item_ids
        self._item_auxes = [self._get_id_aux(item_id) for item_id in item_ids]
        struct_ok = GetValue(data, K_STRUCT_OK, 0)
        if struct_ok:
            self.coolant_displayer.update(
                GetValue(data, K_FLUID_ID, None),
                GetValue(data, K_FLUID_VOLUME, 0),
                max(GetValue(data, K_MAX_VOLUME, 0), 1),
            )
        else:
            # 未成型时罐容量为 0 而存量保留, 体积/容量比失真, 不渲染液柱
            self.coolant_displayer.update(None, 0, 1)
        self.temp_label.asLabel().SetText(
            "%.1f K" % GetValue(data, K_UI_MAX_TEMP, AMBIENT_KELVIN)
        )
        self.rate_label.asLabel().SetText(
            "%d mB/s" % int(GetValue(data, K_UI_COOL_RATE, 0) * 20)
        )
        self._update_structure_tip(data, struct_ok)

    def _update_structure_tip(self, data, struct_ok):
        reason = GetValue(data, K_FAIL_REASON, "")
        fail_pos = tuple(NBT2Py(data.get(K_FAIL_POS)) or ())
        fail = (struct_ok, reason, fail_pos)
        if fail == self._last_fail:
            return
        self._last_fail = fail
        self.structure_tip.SetVisible(struct_ok == 0)
        if struct_ok != 0:
            return
        text = STRUCTURE_FAIL_TEXT.get(reason, "多方块结构未完成")
        # 尺寸/朝向类失败的 fail_pos 即控制器自身, 无定位价值不显示
        if fail_pos and fail_pos != tuple(self.pos[1:]):
            text += "\n位于 (%d, %d, %d)" % fail_pos
        self.structure_desc_label.SetText(text)

    def _get_id_aux(self, item_id):
        # type: (str) -> int
        if not item_id:
            return EMPTY_ITEM_ID_AUX
        cached = self._aux_cache.get(item_id)
        if cached is None:
            try:
                cached = Item(item_id).GetBasicInfo().id_aux
            except Exception:
                cached = EMPTY_ITEM_ID_AUX
            self._aux_cache[item_id] = cached
        return cached

    def _cell_type(self, index):
        # type: (int) -> int
        if 0 <= index < len(self._types):
            return self._types[index]
        return CELL_AIR

    # ==== 结构视图网格绑定 ====

    @Binder.binding(Binder.BF_BindGridSize, "#FissionReactorUI.view_gridsize")
    def get_view_gridsize(self):
        side = self._side if self._side > 0 else 1
        return (side, side)

    @Binder.binding_collection(
        Binder.BF_BindBool, GRID_COLLECTION, "#FissionReactorUI.cell_air_visible"
    )
    def get_cell_air_visible(self, index):
        return self._cell_type(index) == CELL_AIR

    @Binder.binding_collection(
        Binder.BF_BindBool, GRID_COLLECTION, "#FissionReactorUI.cell_fuel_visible"
    )
    def get_cell_fuel_visible(self, index):
        return self._cell_type(index) == CELL_FUEL

    @Binder.binding_collection(
        Binder.BF_BindBool, GRID_COLLECTION, "#FissionReactorUI.cell_coolant_visible"
    )
    def get_cell_coolant_visible(self, index):
        return self._cell_type(index) == CELL_COOLANT

    @Binder.binding_collection(
        Binder.BF_BindBool, GRID_COLLECTION, "#FissionReactorUI.cell_neutron_visible"
    )
    def get_cell_neutron_visible(self, index):
        return self._cell_type(index) == CELL_NEUTRON

    @Binder.binding_collection(
        Binder.BF_BindBool, GRID_COLLECTION, "#FissionReactorUI.cell_heat_visible"
    )
    def get_cell_heat_visible(self, index):
        return self._cell_type(index) == CELL_HEAT

    @Binder.binding_collection(
        Binder.BF_BindInt, GRID_COLLECTION, "#FissionReactorUI.cell_item_id_aux"
    )
    def get_cell_item_id_aux(self, index):
        if 0 <= index < len(self._item_auxes):
            return self._item_auxes[index]
        return EMPTY_ITEM_ID_AUX

    @Binder.binding_collection(
        Binder.BF_BindBool, GRID_COLLECTION, "#FissionReactorUI.cell_item_visible"
    )
    def get_cell_item_visible(self, index):
        return (
            0 <= index < len(self._item_auxes)
            and self._item_auxes[index] != EMPTY_ITEM_ID_AUX
        )

    @Binder.binding(Binder.BF_ButtonClickUp, "#FissionReactorUI.cell_click")
    def on_cell_click(self, params):
        # type: (dict) -> None
        index = params["#collection_index"]
        cell = self._cell_type(index)
        if cell != CELL_FUEL and cell != CELL_COOLANT:
            return  # 仅燃料/冷却液柱格响应点击
        button_path = (
            SCREEN_BASE_PATH
            / "root_panel/bg_upper/main/reactor_view_board"
            / params["ButtonPath"].strip("/")
        )
        button = self.GetElement(button_path)
        # 复用基础 mod FluidDisplayer 的信息板屏变量约定, 与罐体信息板互斥
        screen_vars = button._root._vars
        prev_board = screen_vars.get("disp_board")
        prev_src = screen_vars.pop("disp_board_src", None)
        if prev_board is not None:
            prev_board.Remove()
            del screen_vars["disp_board"]
            if prev_src == ("fr_cell", index):
                return  # 同格再点: 仅关闭
        board = button._root.AddElement(
            "SkybluePanelLib.DataTextScreen", "fr_cell_board"
        )
        board.SetPos(button.GetRootPos())
        board.SetLayer(100)
        (board / "image/label").asLabel().SetText(self._cell_board_text(index, cell))
        screen_vars["disp_board"] = board
        screen_vars["disp_board_src"] = ("fr_cell", index)

    def _cell_board_text(self, index, cell):
        # type: (int, int) -> str
        item_id = self._item_ids[index] if 0 <= index < len(self._item_ids) else ""
        if cell == CELL_FUEL:
            if not item_id:
                return "§6燃料棒柱： §7未装填"
            lines = ["§6燃料棒： §f" + (GetItemHoverName(item_id) or item_id)]
            recipe = fuel_recipes.get(item_id)
            if recipe is not None:
                lines.append("§a中子产率： §f%g/t·面" % recipe.neutron_produce_rate)
                lines.append("§a单中子产热： §f%g" % recipe.heat_per_neutron)
                lines.append("§a可吸收中子： §f%d" % recipe.durability)
            return "\n".join(lines)
        if not item_id:
            return "§d冷却液柱： §7空"
        lines = ["§9§l冷却液： §f" + (GetItemHoverName(item_id) or item_id)]
        recipe = coolant_recipes.get(item_id)
        if recipe is not None:
            out_id = recipe.output_coolant_fluid_id
            lines.append("§r§c沸点： §f%gK" % recipe.boiling_point)
            lines.append("§b产物： §f%s" % (GetItemHoverName(out_id) or out_id))
            lines.append("§7气化潜热： §f%g/mB" % recipe.heat_absorb_per_mb)
        return "\n".join(lines)

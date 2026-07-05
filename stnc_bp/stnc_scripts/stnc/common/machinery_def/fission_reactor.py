# coding=utf-8
from ..define.enums import STNCItems, FissionReactor
from ..define.enums.stnc_fluids import STNCCommonGas
from ..dependencies.enum_lib import id_enum as dep_enum
from ..dependencies.mini_jei import RecipesCollection
from ..mini_jei.machinery.fission_reactor import (
    FissionReactorFuelRecipe,
    FissionReactorCoolantRecipe,
)

recipes = RecipesCollection(
    FissionReactor.CONTROLLER,
    FissionReactorFuelRecipe(
        STNCItems.URANIUM_FUEL_BAR,
        STNCItems.URANIUM_FUEL_BAR_DEPLETED,
        neutron_produce_rate=4,
        heat_per_neutron=25,
        # 单根棒 2 面反射(8 中子/t)下运行 8h = 576000t
        durability=4608000,
    ),
    FissionReactorCoolantRecipe(
        dep_enum.fluids.CommonLiquid.WATER,
        STNCCommonGas.STEAM,
        boiling_point=400,
        heat_absorb_per_mb=1,
        output_mb_per_input_mb=8,
    ),
)

# 环境温度(K), 各柱初始/最低温度
AMBIENT_KELVIN = 300
# 每对相邻功能柱每 tick 由高温柱向低温柱传输 本值 * 温差 的热量
HEAT_TRANSFER_PER_KELVIN_PAIR = 25
# 燃料柱与冷却液柱直接相邻时传热系数的折扣
DIRECT_FUEL_COOLANT_FACTOR = 0.5
# 冷却液柱每格高度每 tick 每高于沸点 1K 可气化的冷却液量(mB),
# 气化能力 = 本值 * 内部高度 * (T - 沸点)
# 基准配平: 每根装填燃料棒 2 面邻接反射柱(吸收 8 中子/t, 产热 8*25=200 热/t/根,
#     即耗水 200 mB/t/根); 装满的燃料柱 + 同高水冷却柱:
#     T_c = 400 + 200N / (1 * 0.5N) = 800K, 与堆高无关;
#     内部高度 8 时耗水 1600 mB/t, 产蒸汽 12800 mB/t
COOLANT_BOIL_MB_PER_KELVIN_PER_BLOCK = 0.5
# 柱热容: 柱温度变化 = 净热量 / (内部高度 * 本值)
HEAT_CAPACITY_PER_COLUMN_BLOCK = 1000
# 冷却液罐容量 = 反应堆内部空气格数 * 本值, 由控制器计算与记账
COOLANT_VOLUME_PER_AIR_BLOCK = 32000
# 每个冷却液输入口自身流体槽的容量(控制器罐满时冷却液暂存于此)
MAX_COOLANT_VOLUME_PER_INPUT_PORT = 64000
# 每个冷却液输出口 fluid_io_2 槽的蒸汽容量
MAX_STEAM_VOLUME_PER_PORT = 64000

# 反应堆结构视图格类型码(UI 网格用)
CELL_AIR = 0
CELL_FUEL = 1
CELL_COOLANT = 2
CELL_NEUTRON = 3
CELL_HEAT = 4

# 结构未成型停机标志, 与基础 mod flags.DEACTIVE_FLAG_STRUCTURE_BROKEN 同值
DEACTIVE_FLAG_STRUCTURE_BROKEN = 1 << 3

# 燃料棒物品 userData 中记录剩余可吸收中子数的键(无此键视为全新棒)
K_FUEL_LEFT_USERDATA = "stnc_fuel_left"

# --- 控制器 bdata 键 ---
K_STRUCT_OK = "fr_ok"
K_FAIL_REASON = "fr_fail"
K_FAIL_POS = "fr_fail_pos"  # list[int] 失败方块坐标 [x, y, z], 无则为空列表
# 有燃料记账的柱列表(list["x,z"]); 记账按柱平铺存键: 前缀 + "x,z"
K_FUEL_COLS = "fr_fuel_cols"
K_FUEL_CELLS_PREFIX = "fr_fuel:"  # -> list[int] 自底向上每棒剩余可吸收中子数, 0 为枯竭滞留
K_FUEL_IDS_PREFIX = "fr_fids:"  # -> list[str] 与剩余量平行的燃料物品 ID
K_TEMPS = "fr_temps"  # dict["x,z", float] 各功能柱温度(K)
# UI 聚合数据
K_UI_SIDE = "fr_ui_side"  # int 内部边长
K_UI_TYPES = "fr_ui_types"  # list[int] 行主序(z 为行, x 为列)格类型, 取值 CELL_*
K_UI_ITEMS = "fr_ui_items"  # list[str] 每格 extra 渲染物品 ID, 空串不显示
K_UI_MAX_TEMP = "fr_ui_maxt"  # float 燃料柱最高温度(K)
K_UI_COOL_RATE = "fr_ui_cool"  # float 冷却液消耗速率(mB/t)

# 结构检测失败原因码(structure_helper.Reason) -> 玩家提示文案
STRUCTURE_FAIL_TEXT = {
    "not_controller": "控制器方块缺失",
    "bad_facing": "控制器朝向数据异常, 请重新放置控制器",
    "chunk_not_loaded": "反应堆区域尚未完全加载",
    "too_large": "结构过大: 边长上限 12, 高度上限 16",
    "too_small": "结构过小: 最小 5x5x5",
    "not_square": "反应堆底面必须为正方形",
    "out_of_range": "结构尺寸超出范围(边长 5-12, 高度 5-16)",
    "bad_edge": "棱边只能为裂变反应堆框架",
    "bad_bottom": "底面只能为框架或燃料输出口",
    "bad_top": "顶面只能为框架/硬化反应堆玻璃/冷却液输出口/燃料输入口",
    "bad_side": "侧面只能为框架/硬化反应堆玻璃/冷却液输入口/控制器",
    "bad_interior": "内部只能为空气或整列的功能柱",
    "fuel_mismatch": "燃料输入口须与底部燃料输出口对应且中间填满燃料棒柱",
    "coolant_mismatch": "冷却液输出口下方须以冷却液柱填满整列",
    "controller_count": "单个反应堆只能有一个控制器",
}

# 按输入 ID 索引的配方表
fuel_recipes = {}  # type: dict[str, FissionReactorFuelRecipe]
coolant_recipes = {}  # type: dict[str, FissionReactorCoolantRecipe]
for _recipe in recipes:
    if isinstance(_recipe, FissionReactorFuelRecipe):
        fuel_recipes[_recipe.fuel_bar_id] = _recipe
    elif isinstance(_recipe, FissionReactorCoolantRecipe):
        coolant_recipes[_recipe.coolant_fluid_id] = _recipe

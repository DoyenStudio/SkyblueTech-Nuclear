# coding=utf-8
"""涡轮发电机共享配方和 UI 同步字段。"""

K_FORMED = "tg_formed"
K_FAIL_REASON = "tg_fail_reason"
K_FAIL_POS = "tg_fail_pos"
K_GAS_INPUT_RATE = "tg_gas_input_rate"
K_CONDENSATION_RATE = "tg_condensation_rate"
K_ENERGY_RATE = "tg_energy_rate"
K_MAX_CONDENSATION_RATE = "tg_max_condensation_rate"
K_MAX_ENERGY_RATE = "tg_max_energy_rate"


class TurbineRecipe(object):
    __slots__ = ("gas_volume", "energy", "condensation_multiplier")

    def __init__(self, gas_volume, energy, condensation_multiplier):
        self.gas_volume = float(gas_volume)
        self.energy = int(energy)
        self.condensation_multiplier = float(condensation_multiplier)


TURBINE_RECIPES = {
    "stnc:steam": TurbineRecipe(5, 1, 1.0),
}


STRUCTURE_FAIL_TEXT = {
    "not_controller": "控制器方块缺失",
    "bad_facing": "控制器朝向数据异常, 请重新放置控制器",
    "chunk_not_loaded": "涡轮区域尚未完全加载",
    "too_large": "结构过大: X/Z 边长上限为 11, 高度上限为 12",
    "too_small": "结构过小: 最小尺寸为 5x5x5",
    "bad_xz_size": "X/Z 边长必须为奇数",
    "bad_edge": "棱边只能使用涡轮框架",
    "bad_bottom": "底面只能使用框架、流体端口或能量输出口",
    "bad_top": "顶面只能使用框架、流体端口、冷凝模块或能量输出口",
    "bad_side": "侧面存在不允许的涡轮结构方块",
    "controller_count": "单个涡轮只能有一个控制器",
    "bad_interior": "涡轮内部转子、轴承或空气结构错误",
}


__all__ = [
    "K_FORMED",
    "K_FAIL_REASON",
    "K_FAIL_POS",
    "K_GAS_INPUT_RATE",
    "K_CONDENSATION_RATE",
    "K_ENERGY_RATE",
    "K_MAX_CONDENSATION_RATE",
    "K_MAX_ENERGY_RATE",
    "TurbineRecipe",
    "TURBINE_RECIPES",
    "STRUCTURE_FAIL_TEXT",
]

# coding=utf-8

MELTDOWN_TEMPERATURE = 1600.0

K_RUNNING = "lfr_running"
K_HEAT = "lfr_heat_value"
K_FORMED = "lfr_formed"
K_FAIL_REASON = "lfr_fail_reason"
K_FAIL_POS = "lfr_fail_pos"
K_MELTED = "lfr_melted"
K_AUTO_RELEASE_COOLANT_PRODUCT = "lfr_auto_release_coolant_product"
K_COOLANT_CONSUMPTION_RATE = "lfr_coolant_consumption_rate"

STRUCTURE_FAIL_TEXT = {
    "not_controller": "控制器方块缺失",
    "bad_facing": "控制器朝向数据异常, 请重新放置控制器",
    "chunk_not_loaded": "反应堆区域尚未完全加载",
    "too_large": "结构过大: 各边长度上限为 12",
    "too_small": "结构过小: 最小尺寸为 5x5x5",
    "bad_edge": "棱边只能使用轻量裂变反应堆框架",
    "bad_bottom": "底面只能使用框架或冷却液端口",
    "bad_top": "顶面只能使用框架或冷却液端口",
    "bad_side": "侧面只能使用框架/硬化反应堆玻璃/冷却液端口/控制器",
    "bad_interior": "内部只能为空气或填满高度的燃料柱",
    "controller_count": "单个反应堆只能有一个控制器",
}


__all__ = [
    "MELTDOWN_TEMPERATURE",
    "K_RUNNING",
    "K_HEAT",
    "K_FORMED",
    "K_FAIL_REASON",
    "K_FAIL_POS",
    "K_MELTED",
    "K_AUTO_RELEASE_COOLANT_PRODUCT",
    "K_COOLANT_CONSUMPTION_RATE",
    "STRUCTURE_FAIL_TEXT",
]

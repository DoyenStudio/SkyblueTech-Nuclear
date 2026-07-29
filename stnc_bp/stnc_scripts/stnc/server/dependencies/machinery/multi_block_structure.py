# coding=utf-8
"""前置模组多方块结构检测区域的服务端包装。"""

from stnc_scripts.stnc.common.dependencies.utils import ImportModule


multi_block_structure = ImportModule(
    "skybluetech_scripts.skybluetech.server.machinery.basic.multi_block_structure"
)

DetectArea = multi_block_structure.DetectArea
DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK = (
    multi_block_structure.DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK
)
add_detect_area = multi_block_structure.add_detect_area
remove_detect_area = multi_block_structure.remove_detect_area

__all__ = [
    "DetectArea",
    "DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK",
    "add_detect_area",
    "remove_detect_area",
]

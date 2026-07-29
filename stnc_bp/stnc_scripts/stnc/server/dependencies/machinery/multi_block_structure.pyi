from type_completion.SkyblueTech_Mod.behavior_pack.skybluetech_scripts.skybluetech.server.machinery.basic.multi_block_structure import (
    DetectArea as DetectArea,
)

DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK: int

def add_detect_area(dim: int, area: DetectArea) -> None: ...
def remove_detect_area(dim: int, area: DetectArea) -> None: ...

__all__: list[str]

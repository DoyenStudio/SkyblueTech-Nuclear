# coding=utf-8
"""裂变反应堆多方块结构检测。

给定控制器所在维度与坐标，判断以其为基准的反应堆能否成型，
返回结构化结果（是否成型、包围盒、各功能端口坐标、失败原因）。
规则见同目录 fission_reactor.md。
"""

from stnc_scripts.tooldelta.api.server import GetBlockName, GetBlockCardinalFacing
from stnc_scripts.stnc.common.define.enums.multiblock import FissionReactor

# TYPE_CHECKING
if 0:
    import typing

    Pos = typing.Tuple[int, int, int]  # 世界坐标 (x, y, z)
    Column = typing.Tuple[int, int]  # 内部柱的 (x, z)
# TYPE_CHECKING END


# --- 方块 ID（定义见 common/define/enums/multiblock.py::FissionReactor）---
FRAME = FissionReactor.FRAME
GLASS = FissionReactor.GLASS
CONTROLLER = FissionReactor.CONTROLLER
COOLANT_IN = FissionReactor.COOLANT_IN
COOLANT_OUT = FissionReactor.COOLANT_OUT
FUEL_IN = FissionReactor.FUEL_IN
FUEL_OUT = FissionReactor.FUEL_OUT
COOLANT_COL = FissionReactor.COOLANT_COL
FUEL_COL = FissionReactor.FUEL_COL
HEAT_SPREADER = FissionReactor.HEAT_SPREADER
NEUTRON_COL = FissionReactor.NEUTRON_COL

AIR = "minecraft:air"

# --- 各位置允许出现的方块集合 ---
SIDE_SHELL = frozenset((FRAME, GLASS, COOLANT_IN, CONTROLLER))  # type: frozenset[str]
TOP_SHELL = frozenset((FRAME, GLASS, COOLANT_OUT, FUEL_IN))  # type: frozenset[str]
BOTTOM_SHELL = frozenset((FRAME, FUEL_OUT))  # type: frozenset[str]
EDGE_SHELL = frozenset((FRAME,))  # type: frozenset[str]
ALL_REACTOR_BLOCKS = frozenset(FissionReactor.all())  # type: frozenset[str]

# 控制器 minecraft:cardinal_direction -> 指向反应堆内部的单位向量。
# 已实测：控制器 JSON 含 y_rotation_offset=180，state 值与渲染朝向相差 180°，
# 正常放置(面板朝向玩家)时 state 指向堆外，故本表相对 state 值取反。
DIR = {
    "north": (0, 0, 1),
    "south": (0, 0, -1),
    "east": (-1, 0, 0),
    "west": (1, 0, 0),
}  # type: dict[str, tuple[int, int, int]]

MIN_EDGE = 5
MAX_HORIZONTAL = 12
MAX_HEIGHT = 16


class Reason(object):
    """失败原因码。"""

    NOT_CONTROLLER = "not_controller"
    BAD_FACING = "bad_facing"
    CHUNK_NOT_LOADED = "chunk_not_loaded"
    TOO_LARGE = "too_large"
    TOO_SMALL = "too_small"
    NOT_SQUARE = "not_square"
    OUT_OF_RANGE = "out_of_range"
    BAD_EDGE = "bad_edge"
    BAD_BOTTOM = "bad_bottom"
    BAD_TOP = "bad_top"
    BAD_SIDE = "bad_side"
    BAD_INTERIOR = "bad_interior"
    FUEL_MISMATCH = "fuel_mismatch"
    COOLANT_MISMATCH = "coolant_mismatch"
    CONTROLLER_COUNT = "controller_count"


class ReactorStructure(object):
    """结构检测结果。"""

    __slots__ = (
        "ok",
        "reason",
        "fail_pos",
        "facing",
        "min_pos",
        "max_pos",
        "controller",
        "coolant_inputs",
        "coolant_outputs",
        "fuel_inputs",
        "fuel_outputs",
        "neutron_columns",
        "heat_columns",
    )

    def __init__(self):
        # type: () -> None
        self.ok = False  # type: bool
        self.reason = None  # type: str | None
        self.fail_pos = None  # type: Pos | None
        self.facing = None  # type: str | None
        self.min_pos = None  # type: Pos | None
        self.max_pos = None  # type: Pos | None
        self.controller = None  # type: Pos | None
        self.coolant_inputs = []  # type: list[Pos]
        self.coolant_outputs = []  # type: list[Pos]
        self.fuel_inputs = []  # type: list[Pos]
        self.fuel_outputs = []  # type: list[Pos]
        self.neutron_columns = []  # type: list[Column]
        self.heat_columns = []  # type: list[Column]

    @classmethod
    def failed(cls, reason, pos=None):
        # type: (str, Pos | None) -> ReactorStructure
        r = cls()
        r.reason = reason
        r.fail_pos = pos
        return r

    def __repr__(self):
        # type: () -> str
        if self.ok:
            return "<ReactorStructure ok min=%r max=%r>" % (self.min_pos, self.max_pos)
        return "<ReactorStructure failed reason=%s pos=%r>" % (
            self.reason,
            self.fail_pos,
        )


class _ChunkNotLoaded(Exception):
    def __init__(self, pos):
        # type: (Pos) -> None
        self.pos = pos  # type: Pos


class _BlockReader(object):
    """按坐标读取方块名并缓存；区块未加载时抛 _ChunkNotLoaded。"""

    def __init__(self, dim):
        # type: (int) -> None
        self.dim = dim  # type: int
        self._cache = {}  # type: dict[Pos, str]

    def get(self, pos):
        # type: (Pos) -> str
        name = self._cache.get(pos)
        if name is None:
            name = GetBlockName(self.dim, pos)
            if name is None:
                raise _ChunkNotLoaded(pos)
            self._cache[pos] = name
        return name


def _step(pos, axis, n):
    # type: (Pos, int, int) -> Pos
    p = list(pos)
    p[axis] += n
    return (p[0], p[1], p[2])


def _scan_extent(reader, start, axis, sign, allowed, max_span):
    # type: (_BlockReader, Pos, int, int, frozenset[str], int) -> tuple[int, bool]
    """从 start 沿 axis 方向连续扫描 allowed 集合，返回 (末端坐标, 是否越限)。

    单方向延伸达到 max_span 格仍在集合内即判越限（结构过大）。
    """
    last = start[axis]
    pos = start
    for _ in range(max_span):
        nxt = _step(pos, axis, sign)
        if reader.get(nxt) not in allowed:
            return last, False
        last = nxt[axis]
        pos = nxt
    return last, True


def detect_reactor_structure(dim, cx, cy, cz):
    # type: (int, int, int, int) -> ReactorStructure
    """给定控制器维度与坐标，返回 ReactorStructure 检测结果。"""
    reader = _BlockReader(dim)
    try:
        return _detect(reader, (cx, cy, cz))
    except _ChunkNotLoaded as e:
        return ReactorStructure.failed(Reason.CHUNK_NOT_LOADED, e.pos)


def _detect(reader, cpos):
    # type: (_BlockReader, Pos) -> ReactorStructure
    if reader.get(cpos) != CONTROLLER:
        return ReactorStructure.failed(Reason.NOT_CONTROLLER, cpos)

    cardinal = GetBlockCardinalFacing(reader.dim, cpos)
    interior = DIR.get(cardinal)
    if interior is None:
        return ReactorStructure.failed(Reason.BAD_FACING, cpos)

    # 深度轴 = 内部方向所在水平轴；宽度轴 = 另一水平轴；竖直轴恒为 1(Y)。
    d_ax = 0 if interior[0] != 0 else 2
    w_ax = 2 if d_ax == 0 else 0
    d_sign = interior[d_ax]

    # 步骤1：控制器所在近侧墙的宽度、高度范围。
    w_neg, o1 = _scan_extent(reader, cpos, w_ax, -1, ALL_REACTOR_BLOCKS, MAX_HORIZONTAL)
    w_pos, o2 = _scan_extent(reader, cpos, w_ax, +1, ALL_REACTOR_BLOCKS, MAX_HORIZONTAL)
    y_neg, o3 = _scan_extent(reader, cpos, 1, -1, ALL_REACTOR_BLOCKS, MAX_HEIGHT)
    y_pos, o4 = _scan_extent(reader, cpos, 1, +1, ALL_REACTOR_BLOCKS, MAX_HEIGHT)
    if o1 or o2 or o3 or o4:
        return ReactorStructure.failed(Reason.TOO_LARGE, cpos)
    w_lo, w_hi = min(w_neg, w_pos), max(w_neg, w_pos)
    y_lo, y_hi = min(y_neg, y_pos), max(y_neg, y_pos)

    # 步骤2：沿近侧墙一条底棱求深度（对侧墙），棱边只允许框架。
    corner = [0, 0, 0]
    corner[w_ax] = w_lo
    corner[1] = y_lo
    corner[d_ax] = cpos[d_ax]
    d_far, o5 = _scan_extent(
        reader,
        (corner[0], corner[1], corner[2]),
        d_ax,
        d_sign,
        EDGE_SHELL,
        MAX_HORIZONTAL,
    )
    if o5:
        return ReactorStructure.failed(Reason.TOO_LARGE, cpos)
    d_lo, d_hi = min(cpos[d_ax], d_far), max(cpos[d_ax], d_far)

    # 步骤3：尺寸校验。
    width = w_hi - w_lo + 1
    height = y_hi - y_lo + 1
    depth = d_hi - d_lo + 1
    if width < MIN_EDGE or height < MIN_EDGE or depth < MIN_EDGE:
        return ReactorStructure.failed(Reason.TOO_SMALL, cpos)
    if width > MAX_HORIZONTAL or depth > MAX_HORIZONTAL or height > MAX_HEIGHT:
        return ReactorStructure.failed(Reason.OUT_OF_RANGE, cpos)
    if width != depth:
        return ReactorStructure.failed(Reason.NOT_SQUARE, cpos)

    bounds = {1: (y_lo, y_hi), w_ax: (w_lo, w_hi), d_ax: (d_lo, d_hi)}
    min_pos = (bounds[0][0], bounds[1][0], bounds[2][0])  # type: Pos
    max_pos = (bounds[0][1], bounds[1][1], bounds[2][1])  # type: Pos

    result = ReactorStructure()
    result.facing = cardinal
    result.min_pos = min_pos
    result.max_pos = max_pos

    check = _check_cells(reader, result, min_pos, max_pos, cpos)
    if check is not None:
        return check

    result.ok = True
    return result


def _check_cells(reader, result, min_pos, max_pos, cpos):
    # type: (_BlockReader, ReactorStructure, Pos, Pos, Pos) -> ReactorStructure | None
    """逐格校验外壳/端口与内部整列规则；成功返回 None，失败返回 ReactorStructure。"""
    xmin, ymin, zmin = min_pos
    xmax, ymax, zmax = max_pos
    controller_count = 0

    # 外壳（面/棱）校验。
    for x in range(xmin, xmax + 1):
        on_x = (x == xmin) or (x == xmax)
        for y in range(ymin, ymax + 1):
            on_y = (y == ymin) or (y == ymax)
            for z in range(zmin, zmax + 1):
                on_z = (z == zmin) or (z == zmax)
                fc = int(on_x) + int(on_y) + int(on_z)
                if fc == 0:
                    continue
                pos = (x, y, z)  # type: Pos
                name = reader.get(pos)
                if fc >= 2:
                    if name != FRAME:
                        return ReactorStructure.failed(Reason.BAD_EDGE, pos)
                    continue
                if y == ymin:
                    if name not in BOTTOM_SHELL:
                        return ReactorStructure.failed(Reason.BAD_BOTTOM, pos)
                    if name == FUEL_OUT:
                        result.fuel_outputs.append(pos)
                elif y == ymax:
                    if name not in TOP_SHELL:
                        return ReactorStructure.failed(Reason.BAD_TOP, pos)
                    if name == FUEL_IN:
                        result.fuel_inputs.append(pos)
                    elif name == COOLANT_OUT:
                        result.coolant_outputs.append(pos)
                else:
                    if name not in SIDE_SHELL:
                        return ReactorStructure.failed(Reason.BAD_SIDE, pos)
                    if name == COOLANT_IN:
                        result.coolant_inputs.append(pos)
                    elif name == CONTROLLER:
                        controller_count += 1
                        result.controller = pos

    if controller_count != 1 or result.controller != cpos:
        return ReactorStructure.failed(Reason.CONTROLLER_COUNT, cpos)

    # 内部整列校验。
    for x in range(xmin + 1, xmax):
        for z in range(zmin + 1, zmax):
            top = reader.get((x, ymax, z))
            bot = reader.get((x, ymin, z))
            mid = [reader.get((x, yy, z)) for yy in range(ymin + 1, ymax)]  # type: list[str]
            if top == FUEL_IN:
                if bot != FUEL_OUT or any(m != FUEL_COL for m in mid):
                    return ReactorStructure.failed(Reason.FUEL_MISMATCH, (x, ymax, z))
            elif top == COOLANT_OUT:
                if bot != FRAME or any(m != COOLANT_COL for m in mid):
                    return ReactorStructure.failed(
                        Reason.COOLANT_MISMATCH, (x, ymax, z)
                    )
            else:
                # 普通顶面(框架/玻璃)：底面须为框架，内部须整列为空气/中子柱/热扩散柱之一。
                if bot != FRAME:
                    return ReactorStructure.failed(Reason.FUEL_MISMATCH, (x, ymin, z))
                if all(m == AIR for m in mid):
                    pass
                elif all(m == NEUTRON_COL for m in mid):
                    result.neutron_columns.append((x, z))
                elif all(m == HEAT_SPREADER for m in mid):
                    result.heat_columns.append((x, z))
                else:
                    return ReactorStructure.failed(
                        Reason.BAD_INTERIOR, (x, ymin + 1, z)
                    )

    return None


__all__ = ["detect_reactor_structure", "ReactorStructure", "Reason"]

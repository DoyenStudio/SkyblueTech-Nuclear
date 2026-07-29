# coding=utf-8
"""轻量裂变反应堆多方块结构检测。"""

from stnc_scripts.tooldelta.api.server import GetBlockCardinalFacing, GetBlockName
from stnc_scripts.stnc.common.define.enums.multiblock import LightFissionReactor as LFR


AIR = "minecraft:air"
FRAME = LFR.FRAME
GLASS = LFR.GLASS
CONTROLLER = LFR.CONTROLLER
COOLANT_IN = LFR.COOLANT_IN
COOLANT_OUT = LFR.COOLANT_OUT
FUEL_COLUMN = LFR.FUEL_COL

MIN_SIZE = 5
MAX_SIZE = 12

# 控制器 JSON 使用 y_rotation_offset=180，与大型裂变堆采用相同的朝向修正。
INTERIOR_DIRECTION = {
    "north": (0, 0, 1),
    "south": (0, 0, -1),
    "east": (-1, 0, 0),
    "west": (1, 0, 0),
}


def _debug(reason, controller_pos, fail_pos=None, detail=""):
    print(
        "[STNC|light_fission_reactor][structure] controller=%r reason=%s fail_pos=%r %s"
        % (controller_pos, reason, fail_pos, detail)
    )


def _failed(controller_pos, reason, fail_pos=None, detail=""):
    _debug(reason, controller_pos, fail_pos, detail)
    return LightFissionReactorStructure.failed(reason, fail_pos)


class Reason(object):
    NOT_CONTROLLER = "not_controller"
    BAD_FACING = "bad_facing"
    CHUNK_NOT_LOADED = "chunk_not_loaded"
    TOO_LARGE = "too_large"
    TOO_SMALL = "too_small"
    BAD_EDGE = "bad_edge"
    BAD_BOTTOM = "bad_bottom"
    BAD_TOP = "bad_top"
    BAD_SIDE = "bad_side"
    BAD_INTERIOR = "bad_interior"
    CONTROLLER_COUNT = "controller_count"


class LightFissionReactorStructure(object):
    __slots__ = (
        "ok",
        "reason",
        "fail_pos",
        "min_pos",
        "max_pos",
        "coolant_inputs",
        "coolant_outputs",
        "fuel_columns",
    )

    def __init__(self, min_pos=None, max_pos=None):
        self.ok = min_pos is not None and max_pos is not None
        self.reason = None
        self.fail_pos = None
        self.min_pos = min_pos
        self.max_pos = max_pos
        self.coolant_inputs = []
        self.coolant_outputs = []
        self.fuel_columns = []

    @classmethod
    def failed(cls, reason, pos=None):
        result = cls()
        result.reason = reason
        result.fail_pos = pos
        return result


class _ChunkNotLoaded(Exception):
    def __init__(self, pos):
        self.pos = pos


class _BlockReader(object):
    def __init__(self, dim):
        self.dim = dim
        self._cache = {}

    def __call__(self, pos):
        name = self._cache.get(pos)
        if name is None:
            name = GetBlockName(self.dim, pos)
            if name is None:
                raise _ChunkNotLoaded(pos)
            self._cache[pos] = name
        return name


def _step(pos, axis, amount):
    p = list(pos)
    p[axis] += amount
    return tuple(p)


def _scan(reader, start, axis, sign, allowed):
    last = start
    for _ in range(MAX_SIZE):
        nxt = _step(last, axis, sign)
        name = reader(nxt)
        if name not in allowed:
            print(
                "[STNC|light_fission_reactor][scan] start=%r axis=%d sign=%d boundary=%r block=%r last=%r"
                % (start, axis, sign, nxt, name, last)
            )
            return last, False
        last = nxt
    print(
        "[STNC|light_fission_reactor][scan] start=%r axis=%d sign=%d exceeded_max=%d"
        % (start, axis, sign, MAX_SIZE)
    )
    return last, True


def detect_structure(dim, controller_pos):
    """返回包含成功数据或失败原因的结构检测结果。"""
    reader = _BlockReader(dim)
    try:
        return _detect_structure(reader, controller_pos)
    except _ChunkNotLoaded as err:
        return _failed(
            controller_pos, Reason.CHUNK_NOT_LOADED, err.pos
        )


def _detect_structure(reader, controller_pos):
    if reader(controller_pos) != CONTROLLER:
        return _failed(
            controller_pos, Reason.NOT_CONTROLLER, controller_pos
        )
    facing = INTERIOR_DIRECTION.get(
        GetBlockCardinalFacing(reader.dim, controller_pos)
    )
    if facing is None:
        return _failed(
            controller_pos, Reason.BAD_FACING, controller_pos
        )

    depth_axis = 0 if facing[0] else 2
    width_axis = 2 if depth_axis == 0 else 0
    depth_sign = facing[depth_axis]
    _debug(
        "scan_start",
        controller_pos,
        detail="facing=%r depth_axis=%d width_axis=%d depth_sign=%d"
        % (facing, depth_axis, width_axis, depth_sign),
    )
    shell_ids = frozenset(
        (FRAME, GLASS, CONTROLLER, COOLANT_IN, COOLANT_OUT)
    )

    width_neg, too_wide_neg = _scan(
        reader, controller_pos, width_axis, -1, shell_ids
    )
    width_pos, too_wide_pos = _scan(
        reader, controller_pos, width_axis, 1, shell_ids
    )
    y_neg, too_tall_neg = _scan(reader, controller_pos, 1, -1, shell_ids)
    y_pos, too_tall_pos = _scan(reader, controller_pos, 1, 1, shell_ids)
    if too_wide_neg or too_wide_pos or too_tall_neg or too_tall_pos:
        return _failed(
            controller_pos,
            Reason.TOO_LARGE,
            controller_pos,
            "scan exceeded: width_neg=%s width_pos=%s y_neg=%s y_pos=%s"
            % (too_wide_neg, too_wide_pos, too_tall_neg, too_tall_pos),
        )

    width_min = min(width_neg[width_axis], width_pos[width_axis])
    width_max = max(width_neg[width_axis], width_pos[width_axis])
    y_min = min(y_neg[1], y_pos[1])
    y_max = max(y_neg[1], y_pos[1])

    corner = list(controller_pos)
    corner[width_axis] = width_min
    corner[1] = y_min
    depth_far, too_deep = _scan(
        reader, tuple(corner), depth_axis, depth_sign, frozenset((FRAME,))
    )
    if too_deep:
        return _failed(
            controller_pos,
            Reason.TOO_LARGE,
            controller_pos,
            "scan exceeded: depth_axis=%d depth_sign=%d"
            % (depth_axis, depth_sign),
        )

    depth_min = min(controller_pos[depth_axis], depth_far[depth_axis])
    depth_max = max(controller_pos[depth_axis], depth_far[depth_axis])
    sizes = (
        width_max - width_min + 1,
        y_max - y_min + 1,
        depth_max - depth_min + 1,
    )
    if any(size < MIN_SIZE or size > MAX_SIZE for size in sizes):
        reason = (
            Reason.TOO_SMALL
            if any(size < MIN_SIZE for size in sizes)
            else Reason.TOO_LARGE
        )
        return _failed(
            controller_pos,
            reason,
            controller_pos,
            "sizes=%r bounds=(%r,%r,%r)-(%r,%r,%r)"
            % (
                sizes,
                width_min,
                y_min,
                depth_min,
                width_max,
                y_max,
                depth_max,
            ),
        )

    bounds = [(0, 0), (y_min, y_max), (0, 0)]
    bounds[width_axis] = (width_min, width_max)
    bounds[depth_axis] = (depth_min, depth_max)
    min_pos = (bounds[0][0], bounds[1][0], bounds[2][0])
    max_pos = (bounds[0][1], bounds[1][1], bounds[2][1])
    result = LightFissionReactorStructure(min_pos, max_pos)
    controller_count = 0

    xmin, ymin, zmin = min_pos
    xmax, ymax, zmax = max_pos
    for x in range(xmin, xmax + 1):
        for y in range(ymin, ymax + 1):
            for z in range(zmin, zmax + 1):
                on_x = x in (xmin, xmax)
                on_y = y in (ymin, ymax)
                on_z = z in (zmin, zmax)
                face_count = int(on_x) + int(on_y) + int(on_z)
                if face_count == 0:
                    continue
                pos = (x, y, z)
                name = reader(pos)
                if face_count >= 2:
                    if name != FRAME:
                        return _failed(
                            controller_pos, Reason.BAD_EDGE, pos,
                            "block=%r" % name,
                        )
                    continue
                if y == ymin or y == ymax:
                    if name not in (FRAME, COOLANT_IN, COOLANT_OUT):
                        reason = (
                            Reason.BAD_BOTTOM
                            if y == ymin
                            else Reason.BAD_TOP
                        )
                        return _failed(
                            controller_pos, reason, pos,
                            "block=%r" % name,
                        )
                    if name == COOLANT_IN:
                        result.coolant_inputs.append(pos)
                    elif name == COOLANT_OUT:
                        result.coolant_outputs.append(pos)
                else:
                    if name not in (
                        FRAME,
                        GLASS,
                        COOLANT_IN,
                        COOLANT_OUT,
                        CONTROLLER,
                    ):
                        return _failed(
                            controller_pos, Reason.BAD_SIDE, pos,
                            "block=%r" % name,
                        )
                    if name == COOLANT_IN:
                        result.coolant_inputs.append(pos)
                    elif name == COOLANT_OUT:
                        result.coolant_outputs.append(pos)
                    elif name == CONTROLLER:
                        controller_count += 1
                        if pos != controller_pos:
                            return _failed(
                                controller_pos, Reason.CONTROLLER_COUNT, pos,
                                "block=%r" % name,
                            )

    if controller_count != 1:
        return _failed(
            controller_pos, Reason.CONTROLLER_COUNT, controller_pos,
        )

    for x in range(xmin + 1, xmax):
        for z in range(zmin + 1, zmax):
            names = [
                reader((x, y, z)) for y in range(ymin + 1, ymax)
            ]
            if all(name == AIR for name in names):
                continue
            if all(name == FUEL_COLUMN for name in names):
                result.fuel_columns.append((x, z))
                continue
            return _failed(
                controller_pos,
                Reason.BAD_INTERIOR,
                (x, ymin + 1, z),
                "column=%r names=%r" % ((x, z), names),
            )
    _debug(
        "ok",
        controller_pos,
        detail="sizes=%r bounds=(%r,%r,%r)-(%r,%r,%r) inputs=%d outputs=%d fuel_columns=%d"
        % (
            sizes,
            xmin,
            ymin,
            zmin,
            xmax,
            ymax,
            zmax,
            len(result.coolant_inputs),
            len(result.coolant_outputs),
            len(result.fuel_columns),
        ),
    )
    return result


__all__ = ["detect_structure", "LightFissionReactorStructure", "Reason"]

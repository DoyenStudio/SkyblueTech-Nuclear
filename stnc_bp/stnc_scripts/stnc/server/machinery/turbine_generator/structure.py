# coding=utf-8
"""涡轮发电机可变尺寸多方块结构检测。"""

from stnc_scripts.tooldelta.api.server import GetBlockCardinalFacing, GetBlockName
from stnc_scripts.stnc.common.define.enums.multiblock import (
    TurbineGenerator as TG,
)


AIR = "minecraft:air"
MIN_XZ_SIZE = 5
MAX_XZ_SIZE = 11
MIN_Y_SIZE = 5
MAX_Y_SIZE = 12
MAX_SCAN = 12

INTERIOR_DIRECTION = {
    "north": (0, 0, 1),
    "south": (0, 0, -1),
    "east": (-1, 0, 0),
    "west": (1, 0, 0),
}


class Reason(object):
    NOT_CONTROLLER = "not_controller"
    BAD_FACING = "bad_facing"
    CHUNK_NOT_LOADED = "chunk_not_loaded"
    TOO_LARGE = "too_large"
    TOO_SMALL = "too_small"
    BAD_XZ_SIZE = "bad_xz_size"
    BAD_EDGE = "bad_edge"
    BAD_BOTTOM = "bad_bottom"
    BAD_TOP = "bad_top"
    BAD_SIDE = "bad_side"
    CONTROLLER_COUNT = "controller_count"
    BAD_INTERIOR = "bad_interior"


class TurbineGeneratorStructure(object):
    __slots__ = (
        "ok",
        "reason",
        "fail_pos",
        "min_pos",
        "max_pos",
        "gas_inputs",
        "condensate_outputs",
        "energy_outputs",
        "condensator_count",
        "generator_count",
        "lowest_rotor_pos",
        "rotor_height",
    )

    def __init__(self, min_pos=None, max_pos=None):
        self.ok = min_pos is not None and max_pos is not None
        self.reason = None
        self.fail_pos = None
        self.min_pos = min_pos
        self.max_pos = max_pos
        self.gas_inputs = []
        self.condensate_outputs = []
        self.energy_outputs = []
        self.condensator_count = 0
        self.generator_count = 0
        self.lowest_rotor_pos = None
        self.rotor_height = 0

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


def _failed(reason, pos=None):
    return TurbineGeneratorStructure.failed(reason, pos)


def _step(pos, axis, amount):
    value = list(pos)
    value[axis] += amount
    return tuple(value)


def _scan(reader, start, axis, sign, allowed):
    last = start
    for _ in range(MAX_SCAN):
        nxt = _step(last, axis, sign)
        if reader(nxt) not in allowed:
            return last, False
        last = nxt
    return last, True


def detect_structure(dim, controller_pos):
    reader = _BlockReader(dim)
    try:
        return _detect_structure(reader, controller_pos)
    except _ChunkNotLoaded as err:
        return _failed(Reason.CHUNK_NOT_LOADED, err.pos)


def _detect_structure(reader, controller_pos):
    if reader(controller_pos) != TG.CONTROLLER:
        return _failed(Reason.NOT_CONTROLLER, controller_pos)
    facing = INTERIOR_DIRECTION.get(
        GetBlockCardinalFacing(reader.dim, controller_pos)
    )
    if facing is None:
        return _failed(Reason.BAD_FACING, controller_pos)

    depth_axis = 0 if facing[0] else 2
    width_axis = 2 if depth_axis == 0 else 0
    depth_sign = facing[depth_axis]
    shell_ids = frozenset((
        TG.FRAME,
        TG.GLASS,
        TG.CONTROLLER,
        TG.GAS_IN,
        TG.CONDENSATE_OUT,
        TG.CONDENSATOR,
        TG.ENERGY_OUT,
    ))

    width_neg, wide_neg = _scan(
        reader, controller_pos, width_axis, -1, shell_ids
    )
    width_pos, wide_pos = _scan(
        reader, controller_pos, width_axis, 1, shell_ids
    )
    y_neg, tall_neg = _scan(reader, controller_pos, 1, -1, shell_ids)
    y_pos, tall_pos = _scan(reader, controller_pos, 1, 1, shell_ids)
    if wide_neg or wide_pos or tall_neg or tall_pos:
        return _failed(Reason.TOO_LARGE, controller_pos)

    width_min = min(width_neg[width_axis], width_pos[width_axis])
    width_max = max(width_neg[width_axis], width_pos[width_axis])
    y_min = min(y_neg[1], y_pos[1])
    y_max = max(y_neg[1], y_pos[1])
    corner = list(controller_pos)
    corner[width_axis] = width_min
    corner[1] = y_min
    depth_far, too_deep = _scan(
        reader, tuple(corner), depth_axis, depth_sign, frozenset((TG.FRAME,))
    )
    if too_deep:
        return _failed(Reason.TOO_LARGE, controller_pos)

    depth_min = min(controller_pos[depth_axis], depth_far[depth_axis])
    depth_max = max(controller_pos[depth_axis], depth_far[depth_axis])
    sizes = (
        width_max - width_min + 1,
        y_max - y_min + 1,
        depth_max - depth_min + 1,
    )
    if sizes[0] < MIN_XZ_SIZE or sizes[2] < MIN_XZ_SIZE or sizes[1] < MIN_Y_SIZE:
        return _failed(Reason.TOO_SMALL, controller_pos)
    if sizes[0] > MAX_XZ_SIZE or sizes[2] > MAX_XZ_SIZE or sizes[1] > MAX_Y_SIZE:
        return _failed(Reason.TOO_LARGE, controller_pos)
    if sizes[0] % 2 == 0 or sizes[2] % 2 == 0:
        return _failed(Reason.BAD_XZ_SIZE, controller_pos)

    bounds = [(0, 0), (y_min, y_max), (0, 0)]
    bounds[width_axis] = (width_min, width_max)
    bounds[depth_axis] = (depth_min, depth_max)
    min_pos = (bounds[0][0], bounds[1][0], bounds[2][0])
    max_pos = (bounds[0][1], bounds[1][1], bounds[2][1])
    result = TurbineGeneratorStructure(min_pos, max_pos)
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
                    if name != TG.FRAME:
                        return _failed(Reason.BAD_EDGE, pos)
                    continue
                if y == ymin:
                    allowed = (TG.FRAME, TG.GAS_IN, TG.CONDENSATE_OUT, TG.ENERGY_OUT)
                    if name not in allowed:
                        return _failed(Reason.BAD_BOTTOM, pos)
                elif y == ymax:
                    allowed = (
                        TG.FRAME,
                        TG.GAS_IN,
                        TG.CONDENSATE_OUT,
                        TG.CONDENSATOR,
                        TG.ENERGY_OUT,
                    )
                    if name not in allowed:
                        return _failed(Reason.BAD_TOP, pos)
                else:
                    allowed = (
                        TG.FRAME,
                        TG.GLASS,
                        TG.GAS_IN,
                        TG.CONDENSATE_OUT,
                        TG.CONDENSATOR,
                        TG.ENERGY_OUT,
                        TG.CONTROLLER,
                    )
                    if name not in allowed:
                        return _failed(Reason.BAD_SIDE, pos)
                    if name == TG.CONTROLLER:
                        controller_count += 1
                        if pos != controller_pos:
                            return _failed(Reason.CONTROLLER_COUNT, pos)
                if name == TG.GAS_IN:
                    result.gas_inputs.append(pos)
                elif name == TG.CONDENSATE_OUT:
                    result.condensate_outputs.append(pos)
                elif name == TG.ENERGY_OUT:
                    result.energy_outputs.append(pos)
                elif name == TG.CONDENSATOR:
                    result.condensator_count += 1

    if controller_count != 1:
        return _failed(Reason.CONTROLLER_COUNT, controller_pos)

    center_x = (xmin + xmax) // 2
    center_z = (zmin + zmax) // 2
    supporter_count = 0
    rotor_count = 0
    in_rotor_section = False
    for y in range(ymax - 1, ymin, -1):
        center_pos = (center_x, y, center_z)
        center_name = reader(center_pos)
        if not in_rotor_section and center_name == TG.ROTOR_SUPPORTER:
            supporter_count += 1
            allowed = (AIR, TG.ELECTROMAGNETIC_GENERATOR)
            for x in range(xmin + 1, xmax):
                for z in range(zmin + 1, zmax):
                    if x == center_x and z == center_z:
                        continue
                    if reader((x, y, z)) not in allowed:
                        return _failed(Reason.BAD_INTERIOR, (x, y, z))
                    if reader((x, y, z)) == TG.ELECTROMAGNETIC_GENERATOR:
                        result.generator_count += 1
            continue
        if center_name != TG.ROTOR:
            return _failed(Reason.BAD_INTERIOR, center_pos)
        if supporter_count == 0:
            return _failed(Reason.BAD_INTERIOR, center_pos)
        in_rotor_section = True
        rotor_count += 1
        for x in range(xmin + 1, xmax):
            for z in range(zmin + 1, zmax):
                if x == center_x and z == center_z:
                    continue
                if reader((x, y, z)) != AIR:
                    return _failed(Reason.BAD_INTERIOR, (x, y, z))

    if supporter_count == 0 or rotor_count == 0:
        return _failed(Reason.BAD_INTERIOR, (center_x, ymin + 1, center_z))
    result.lowest_rotor_pos = (center_x, ymin + 1, center_z)
    result.rotor_height = rotor_count
    return result


__all__ = ["detect_structure", "TurbineGeneratorStructure", "Reason"]

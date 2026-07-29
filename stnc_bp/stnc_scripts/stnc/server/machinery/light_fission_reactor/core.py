# coding=utf-8
"""轻量裂变反应堆控制器及事件驱动结构检测。"""

from stnc_scripts.tooldelta.api.server import (
    CreateEntity,
    CreateExplosion,
    GetPlayerDimensionId,
    GetPos,
    SetBlock,
    UpdateBlockStates,
    GetAllPlayers,
)
from stnc_scripts.tooldelta.define import Item
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta
from stnc_scripts.stnc.common.events.machinery.light_fission_reactor import (
    LightFissionReactorSetRunningRequest,
)
from stnc_scripts.stnc.common.define.enums.multiblock import LightFissionReactor as LFR
from stnc_scripts.stnc.common.machinery_def.basic import K_MAX_VOLUME
from stnc_scripts.stnc.common.machinery_def.light_fission_reactor import (
    K_AUTO_RELEASE_COOLANT_PRODUCT,
    K_COOLANT_CONSUMPTION_RATE,
    K_FAIL_POS,
    K_FAIL_REASON,
    K_FORMED,
    K_HEAT,
    K_MELTED,
    K_RUNNING,
    MELTDOWN_TEMPERATURE,
)
from ...dependencies.machinery.basic import (
    BaseMachine,
    FluidContainer,
    GUIControl,
    ItemContainer,
    RegisterMachine,
)
from ...dependencies.machinery.multi_block_structure import (
    DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK,
    DetectArea,
    add_detect_area,
    remove_detect_area,
)
from ...dependencies.machinery.pool import GetMachineStrict, GetMachineWithoutCls
from .interfaces import (
    LightFissionCoolantInputPort,
    LightFissionCoolantOutputPort,
)
from .structure import Reason, detect_structure


CONTROLLER = LFR.CONTROLLER
WATER = "minecraft:water"
STEAM = "stnc:steam"
FUEL = "stnc:uranium_fuel_bar"
DEPLETED_FUEL = "stnc:uranium_fuel_bar_depleted"

MAX_FUEL_RODS = 16
MAX_FUEL_DURABILITY = 512
TICKS_PER_SECOND = 20
HEAT_PER_ROD_PER_TICK = 200
HEAT_PER_MB_WATER = 8
BOILING_TEMPERATURE = 353.0
COOLANT_VOLUME_PER_AIR_BLOCK = 80000
EXPLOSION_RADIUS = 262144 # 爆炸威力


class _LightFissionReactorDetectionBounds(object):
    """可变尺寸结构相对控制器可能占用的最大范围。"""

    min_x = -10
    min_y = -10
    min_z = 0
    max_x = 10
    max_y = 10
    max_z = 11
    palette_data = {0: tuple(LFR.all())}


DETECTION_BOUNDS = _LightFissionReactorDetectionBounds()


class LightFissionReactorDetectArea(DetectArea):
    """复用前置事件索引，并以轻量堆的动态尺寸检测器校验区域。"""

    def __init__(self, dim, center_x, center_y, center_z, bound_machine):
        self.enabled = True
        DetectArea.__init__(
            self, dim, center_x, center_y, center_z, bound_machine
        )

    def flush_status(self):
        if not self.enabled:
            return
        machine = self.bound
        if not isinstance(machine, LightFissionReactor):
            return
        if self.inited:
            machine._redetect()
        else:
            machine._set_unformed(Reason.CHUNK_NOT_LOADED)


@RegisterMachine
class LightFissionReactor(
    BaseMachine, ItemContainer, FluidContainer, GUIControl
):
    block_name = CONTROLLER
    is_non_energy_machine = True
    input_slots = tuple(range(MAX_FUEL_RODS))
    output_slots = ()
    fluid_io_mode = (2, 2, 2, 2, 2, 2)
    max_fluid_volume = 0
    structure_palette = DETECTION_BOUNDS

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        self._tick = 0
        self._formed = False
        # 前置监听在 FLAG_OK 时忽略放置事件；轻量堆内部空气也属于结构，
        # 因此保持可恢复的非零标志，让放置与挖掘都持续触发动态检测。
        self._last_destroy_flag = DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK
        self._detect_area_registered = False
        self._melted = bool(block_entity_data[K_MELTED])
        self._structure = None
        self._fuel_capacity = 0
        self._coolant_inputs = []
        self._coolant_outputs = []
        self._heat = float(block_entity_data[K_HEAT] or 0.0)
        self._running = bool(block_entity_data[K_RUNNING])
        self._auto_release_coolant_product = bool(
            block_entity_data[K_AUTO_RELEASE_COOLANT_PRODUCT]
        )
        self.bdata[K_HEAT] = self._heat
        self.bdata[K_RUNNING] = self._running
        self.bdata[K_FORMED] = False
        self.bdata[K_FAIL_REASON] = ""
        self.bdata[K_FAIL_POS] = []
        self.bdata[K_AUTO_RELEASE_COOLANT_PRODUCT] = (
            self._auto_release_coolant_product
        )
        self.bdata[K_COOLANT_CONSUMPTION_RATE] = 0.0
        self._palette = self.structure_palette
        self.area = LightFissionReactorDetectArea(
            self.dim, self.x, self.y, self.z, self
        )
        if not self.area.inited:
            self.bdata[K_FAIL_REASON] = Reason.CHUNK_NOT_LOADED
        add_detect_area(self.dim, self.area)
        self._detect_area_registered = True

    @property
    def running(self):
        return self._running

    @property
    def heat_value(self):
        return self._heat

    @heat_value.setter
    def heat_value(self, value):
        self._heat = max(0.0, float(value))
        self.bdata[K_HEAT] = self._heat

    @property
    def temperature(self):
        return self.heat_value / 20.0

    @property
    def auto_release_coolant_product(self):
        return self._auto_release_coolant_product

    def SetRunning(self, running):
        self._running = bool(running) and not self._melted
        self.bdata[K_RUNNING] = self._running
        self._update_active_state()

    def Start(self):
        self.SetRunning(True)

    def Stop(self):
        self.SetRunning(False)

    def SetAutoReleaseCoolantProduct(self, enabled):
        self._auto_release_coolant_product = bool(enabled)
        self.bdata[K_AUTO_RELEASE_COOLANT_PRODUCT] = (
            self._auto_release_coolant_product
        )

    def OnTicking(self):
        self.bdata[K_COOLANT_CONSUMPTION_RATE] = 0.0
        if self._melted:
            return
        self._tick = (self._tick + 1) % TICKS_PER_SECOND
        if not self._formed:
            return
        self._coolant_in()
        if self._running:
            self._consume_fuel()
            if self._tick == 0:
                self._damage_fuel()
        self._provide_steam()
        if self._tick == 0:
            self._broken_test()

    @SuperExecutorMeta.execute_super
    def OnDestroy(self):
        self._remove_detect_area()
        self.DropAllItems()

    @SuperExecutorMeta.execute_super
    def OnUnload(self):
        self._remove_detect_area()

    def _remove_detect_area(self):
        if not self._detect_area_registered:
            return
        self.area.enabled = False
        remove_detect_area(self.dim, self.area)
        self._detect_area_registered = False

    def _set_unformed(self, reason="", fail_pos=None):
        self._formed = False
        self._structure = None
        self._fuel_capacity = 0
        self._coolant_inputs = []
        self._coolant_outputs = []
        self.bdata[K_FORMED] = False
        self.bdata[K_FAIL_REASON] = reason or ""
        self.bdata[K_FAIL_POS] = list(fail_pos) if fail_pos else []
        self.max_fluid_volume = 0
        self.bdata[K_MAX_VOLUME] = 0
        self._update_active_state()

    def _redetect(self):
        result = detect_structure(self.dim, (self.x, self.y, self.z))
        if not result.ok:
            self._set_unformed(result.reason, result.fail_pos)
            return False

        self._formed = True
        self._structure = result
        self._fuel_capacity = min(MAX_FUEL_RODS, len(result.fuel_columns))
        self._coolant_inputs = list(result.coolant_inputs)
        self._coolant_outputs = list(result.coolant_outputs)
        xmin, ymin, zmin = result.min_pos
        xmax, ymax, zmax = result.max_pos
        inner_width = xmax - xmin - 1
        inner_height = ymax - ymin - 1
        inner_depth = zmax - zmin - 1
        inner_blocks = inner_width * inner_height * inner_depth
        occupied = len(result.fuel_columns) * inner_height
        self.max_fluid_volume = max(
            0, (inner_blocks - occupied) * COOLANT_VOLUME_PER_AIR_BLOCK
        )
        self.bdata[K_MAX_VOLUME] = self.max_fluid_volume
        self.bdata[K_FORMED] = True
        self.bdata[K_FAIL_REASON] = ""
        self.bdata[K_FAIL_POS] = []
        self._update_active_state()
        return True

    def _update_active_state(self):
        active = self._formed and self._running and not self._melted
        UpdateBlockStates(
            self.dim,
            (self.x, self.y, self.z),
            {"skybluetech:active": active},
        )

    def IsValidInput(self, slot, item):
        return (
            slot < self._fuel_capacity
            and item is not None
            and item.newItemName == FUEL
        )

    def CanAddFluid(self, fluid_id):
        return fluid_id == WATER and FluidContainer.CanAddFluid(self, fluid_id)

    def _coolant_in(self):
        free = self.max_fluid_volume - self.fluid_volume
        if free <= 0:
            return
        for pos in self._coolant_inputs:
            port = GetMachineWithoutCls(self.dim, pos[0], pos[1], pos[2])
            if not isinstance(port, LightFissionCoolantInputPort):
                continue
            if port.fluid_id != WATER or port.fluid_volume <= 0:
                continue
            if self.fluid_id not in (None, WATER):
                continue
            move = min(free, port.fluid_volume)
            if self.fluid_id is None:
                self.fluid_id = WATER
            port.fluid_volume -= move
            self.fluid_volume += move
            free -= move
            if free <= 0:
                return

    def _consume_fuel(self):
        for slot in range(self._fuel_capacity):
            item = self.GetSlotItem(slot, get_user_data=True)
            if item is None or item.newItemName != FUEL:
                continue
            self.heat_value += HEAT_PER_ROD_PER_TICK * max(1, item.count)

    def _damage_fuel(self):
        for slot in range(self._fuel_capacity):
            item = self.GetSlotItem(slot, get_user_data=True)
            if item is None or item.newItemName != FUEL:
                continue
            durability = (
                MAX_FUEL_DURABILITY
                if item.durability is None
                else int(item.durability)
            )
            durability -= 1
            if durability <= 0:
                self.SetSlotItem(
                    slot, Item(DEPLETED_FUEL, count=max(1, item.count)) # pyright: ignore[reportArgumentType]
                )
            else:
                item.durability = durability
                self.SetSlotItem(slot, item)

    def _provide_steam(self):
        if self.fluid_id != WATER or self.fluid_volume <= 0:
            return
        available_heat = self.heat_value - BOILING_TEMPERATURE * 20.0
        if available_heat <= 0:
            return
        input_volume = min(
            self.fluid_volume,
            available_heat / float(HEAT_PER_MB_WATER),
        )
        moved = 0.0
        has_valid_output = False
        for pos in self._coolant_outputs:
            if moved >= input_volume:
                break
            port = GetMachineWithoutCls(self.dim, pos[0], pos[1], pos[2])
            if not isinstance(port, LightFissionCoolantOutputPort):
                continue
            if port.fluid_id not in (None, STEAM):
                continue
            has_valid_output = True
            space = max(0.0, port.max_fluid_volume - port.fluid_volume)
            stored_input = min(
                input_volume - moved,
                space / float(HEAT_PER_MB_WATER),
            )
            if stored_input <= 0:
                continue
            _, overflow = port.AddFluid(
                STEAM, stored_input * HEAT_PER_MB_WATER
            )
            moved += max(
                0.0, stored_input - overflow / HEAT_PER_MB_WATER
            )
        if self.auto_release_coolant_product and has_valid_output:
            moved = input_volume
        if moved <= 0:
            return
        self.fluid_volume -= moved
        self.heat_value -= moved * HEAT_PER_MB_WATER
        self.bdata[K_COOLANT_CONSUMPTION_RATE] = (
            moved * TICKS_PER_SECOND
        )

    def _broken_test(self):
        if self.temperature < MELTDOWN_TEMPERATURE:
            return
        self._melted = True
        self._running = False
        self.bdata[K_MELTED] = True
        self.bdata[K_RUNNING] = False
        self._update_active_state()
        self._bomb()

    def _bomb(self):
        structure = self._structure
        if structure is None:
            return
        xmin, ymin, zmin = structure.min_pos
        xmax, ymax, zmax = structure.max_pos
        explosion_pos = (self.x + 0.5, self.y + 0.5, self.z + 0.5)
        source_id = CreateEntity(
            self.dim, explosion_pos, "minecraft:chicken"
        )
        if source_id is not None:
            allplayers = GetAllPlayers()
            if allplayers == []:
                src_player = ""
            else:
                src_player = allplayers[0]
            res = CreateExplosion(
                explosion_pos,
                EXPLOSION_RADIUS,
                fire=False,
                breaks=True,
                sourceId=source_id,
                playerId=src_player,
            )
            print("BOMB?", res)
        else:
            print("SOURCE ID IS NONE")
        for x in range(xmin, xmax + 1):
            for y in range(ymin, ymax + 1):
                for z in range(zmin, zmax + 1):
                    SetBlock(self.dim, (x, y, z), "minecraft:lava")


@LightFissionReactorSetRunningRequest.Listen()
def on_set_running_request(event):
    # type: (LightFissionReactorSetRunningRequest) -> None
    player_pos = GetPos(event.player_id)
    if player_pos is None or not all(
        abs(a - b) < 10
        for a, b in zip(player_pos, (event.x, event.y, event.z))
    ):
        return
    machine = GetMachineStrict(
        GetPlayerDimensionId(event.player_id),
        event.x,
        event.y,
        event.z,
    )
    if not isinstance(machine, LightFissionReactor):
        return
    if not machine.ui_sync.PlayerInSync(event.player_id):
        return
    machine.SetRunning(event.running)


__all__ = [
    "LightFissionReactor",
]

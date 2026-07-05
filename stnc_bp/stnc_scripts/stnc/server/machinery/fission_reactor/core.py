# coding=utf-8
"""裂变反应堆控制器。

结构检测事件驱动标脏, 5t 热模拟步(中子产热/同步传热/温度驱动气化),
20t 容器步(冷却液转运/燃料装填/枯竭弹出)与 UI 数据聚合。
运行模型与数值配平见同目录 fission_reactor.md。
"""

from stnc_scripts.tooldelta.api.common import Delay
from stnc_scripts.tooldelta.api.server import (
    AddBlocksToBlockRemoveListener,
    GetBlockPaletteBetweenPos,
    SpawnDroppedItem,
)
from stnc_scripts.tooldelta.define import Item
from stnc_scripts.tooldelta.events.server import (
    BlockRemoveServerEvent,
    ChunkLoadedServerEvent,
    EntityPlaceBlockAfterServerEvent,
)
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta
from stnc_scripts.tooldelta.utils import nbt
from stnc_scripts.tooldelta.utils.nbt import GetValueWithDefault
from stnc_scripts.stnc.common.define.enums.multiblock import FissionReactor
from stnc_scripts.stnc.common.machinery_def.basic import K_MAX_VOLUME
from stnc_scripts.stnc.common.machinery_def.fission_reactor import (
    AMBIENT_KELVIN,
    CELL_AIR,
    CELL_COOLANT,
    CELL_FUEL,
    CELL_HEAT,
    CELL_NEUTRON,
    COOLANT_BOIL_MB_PER_KELVIN_PER_BLOCK,
    COOLANT_VOLUME_PER_AIR_BLOCK,
    DEACTIVE_FLAG_STRUCTURE_BROKEN,
    DIRECT_FUEL_COOLANT_FACTOR,
    HEAT_CAPACITY_PER_COLUMN_BLOCK,
    HEAT_TRANSFER_PER_KELVIN_PAIR,
    K_FAIL_POS,
    K_FAIL_REASON,
    K_FUEL_CELLS_PREFIX,
    K_FUEL_COLS,
    K_FUEL_IDS_PREFIX,
    K_FUEL_LEFT_USERDATA,
    K_STRUCT_OK,
    K_TEMPS,
    K_UI_COOL_RATE,
    K_UI_ITEMS,
    K_UI_MAX_TEMP,
    K_UI_SIDE,
    K_UI_TYPES,
    coolant_recipes,
    fuel_recipes,
)
from ...dependencies.machinery.basic import (
    FluidContainer,
    GUIControl,
    ItemContainer,
    RegisterMachine,
    WorkRenderer,
)
from ...dependencies.machinery.pool import GetMachineWithoutCls
from .structure_helper import (
    MAX_HEIGHT,
    MAX_HORIZONTAL,
    Reason,
    detect_reactor_structure,
)

# TYPE_CHECKING
if 0:
    import typing
    from .structure_helper import ReactorStructure

    Pos = typing.Tuple[int, int, int]
    Column = typing.Tuple[int, int]
# TYPE_CHECKING END

STEP = 5  # 热模拟步长(t), 数值稳定性要求不可超过 5t
CONTAINER_STEP = 20  # 容器步/UI 同步周期(t)

AIR = "minecraft:air"

# 已加载的控制器实例, 供全局方块变更监听按区域标脏
_controllers = {}  # type: dict[int, dict[Pos, FissionReactorController]]

# 让框架/玻璃/柱等无 netease:listen_block_remove 的方块也触发 BlockRemoveServerEvent。
# 本模块在服务端脚本加载期导入, 引擎组件此时已可用。
AddBlocksToBlockRemoveListener(set(FissionReactor.all()))


def _register_controller(machine):
    # type: (FissionReactorController) -> None
    _controllers.setdefault(machine.dim, {})[(machine.x, machine.y, machine.z)] = (
        machine
    )


def _unregister_controller(machine):
    # type: (FissionReactorController) -> None
    dim_map = _controllers.get(machine.dim)
    if dim_map is not None:
        dim_map.pop((machine.x, machine.y, machine.z), None)
        if not dim_map:
            _controllers.pop(machine.dim, None)


def _col_key(col):
    # type: (Column) -> str
    return "%d,%d" % col


@RegisterMachine
class FissionReactorController(FluidContainer, GUIControl, WorkRenderer):
    block_name = FissionReactor.CONTROLLER
    is_non_energy_machine = True
    # netease 自定义容器屏由引擎打开, 客户端以代理附着
    bound_ui = None
    # 冷却液共享罐: 未成型时容量 0 不可注入, 成型后按内部空气格数覆盖实例属性
    max_fluid_volume = 0
    fluid_io_mode = (2, 2, 2, 2, 2, 2)

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        self._tick = -1
        self._dirty = True
        self._formed = False
        self._pending = False  # 区块未加载齐的暂态停摆, 不判损坏
        self._min_pos = None  # type: Pos | None
        self._max_pos = None  # type: Pos | None
        self._inner_h = 0
        self._grid = {}  # type: dict[Column, int]
        self._fuel_cols = []  # type: list[Column]
        self._coolant_cols = []  # type: list[Column]
        self._coolant_inputs = []  # type: list[Pos]
        self._coolant_outputs = []  # type: list[Pos]
        self._pairs = []  # type: list[tuple[Column, Column, float]]
        self._refl_count = {}  # type: dict[Column, int]
        self._fuel_neighbors = {}  # type: dict[Column, list[Column]]
        self._temps = {}  # type: dict[Column, float]
        self._fuel_cells = {}  # type: dict[Column, list[int]]
        self._fuel_ids = {}  # type: dict[Column, list[str]]
        self._consumed_acc = 0.0
        self._cool_rate = 0.0
        _register_controller(self)

    # ==== 事件 ====

    @SuperExecutorMeta.execute_super
    def OnTicking(self):
        self._tick = (self._tick + 1) % CONTAINER_STEP
        if self._tick % STEP == 0:
            self._heat_step()
        if self._tick == 0:
            self._container_step()

    @SuperExecutorMeta.execute_super
    def OnDestroy(self):
        # 控制器被破坏: bdata 将随方块消亡, 归还全部虚拟记账的燃料棒
        for key in self.bdata[K_FUEL_COLS] or []:
            self._eject_column_key(key)
        self.bdata[K_FUEL_COLS] = []

    @SuperExecutorMeta.execute_super
    def OnUnload(self):
        # 区块卸载仅注销区域监听, 记账保留在 bdata
        _unregister_controller(self)

    # ==== 结构检测 ====

    def mark_dirty(self):
        self._dirty = True

    def _is_inside(self, x, y, z):
        # type: (int, int, int) -> bool
        if self._formed and self._min_pos is not None:
            mn = self._min_pos
            mx = self._max_pos
            return mn[0] <= x <= mx[0] and mn[1] <= y <= mx[1] and mn[2] <= z <= mx[2]
        # 未成型: 控制器可能位于反应堆任一侧壁, 取保守包围盒
        return (
            abs(x - self.x) < MAX_HORIZONTAL
            and abs(y - self.y) < MAX_HEIGHT
            and abs(z - self.z) < MAX_HORIZONTAL
        )

    def _redetect(self):
        # type: () -> bool
        self._dirty = False
        res = detect_reactor_structure(self.dim, self.x, self.y, self.z)
        if res.ok:
            self._pending = False
            self._apply_structure(res)
            return True
        if res.reason == Reason.CHUNK_NOT_LOADED:
            # 加载竞态暂态: 保留 bdata 状态(含温度/成型标记), 停摆等区块齐后复检
            self._pending = True
            self._formed = False
            return False
        self._pending = False
        self._set_unformed(res.reason, res.fail_pos)
        return False

    def _apply_structure(self, res):
        # type: (ReactorStructure) -> None
        self._formed = True
        self._min_pos = res.min_pos
        self._max_pos = res.max_pos
        self._inner_h = res.max_pos[1] - res.min_pos[1] - 1
        self._coolant_inputs = list(res.coolant_inputs)
        self._coolant_outputs = list(res.coolant_outputs)
        self._fuel_cols = [(p[0], p[2]) for p in res.fuel_inputs]
        self._coolant_cols = [(p[0], p[2]) for p in res.coolant_outputs]
        grid = {}  # type: dict[Column, int]
        for col in res.neutron_columns:
            grid[col] = CELL_NEUTRON
        for col in res.heat_columns:
            grid[col] = CELL_HEAT
        for col in self._coolant_cols:
            grid[col] = CELL_COOLANT
        for col in self._fuel_cols:
            grid[col] = CELL_FUEL
        self._grid = grid

        # 传热邻接表: 燃料/冷却/热扩散柱两两相邻对, 反射柱与空气不传热;
        # 燃料柱与冷却液柱直接相邻时传热系数打五折
        heat_cells = {}  # type: dict[Column, int]
        for col, cell in grid.items():
            if cell != CELL_NEUTRON:
                heat_cells[col] = cell
        pairs = []  # type: list[tuple[Column, Column, float]]
        for col, cell in heat_cells.items():
            x, z = col
            for nb in ((x + 1, z), (x, z + 1)):
                nb_cell = heat_cells.get(nb)
                if nb_cell is None:
                    continue
                k = float(HEAT_TRANSFER_PER_KELVIN_PAIR)
                if (cell == CELL_FUEL and nb_cell == CELL_COOLANT) or (
                    cell == CELL_COOLANT and nb_cell == CELL_FUEL
                ):
                    k *= DIRECT_FUEL_COOLANT_FACTOR
                pairs.append((col, nb, k))
        self._pairs = pairs

        fuel_set = set(self._fuel_cols)
        neutron_set = set(res.neutron_columns)
        self._refl_count = {}
        self._fuel_neighbors = {}
        for col in self._fuel_cols:
            x, z = col
            nbs = ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1))
            self._refl_count[col] = sum(1 for nb in nbs if nb in neutron_set)
            self._fuel_neighbors[col] = [nb for nb in nbs if nb in fuel_set]

        # 冷却液罐容量 = 内部空气格数 * 单格容量, 用方块调色板统计
        air_blocks = self._count_air_blocks(res)
        self.max_fluid_volume = air_blocks * COOLANT_VOLUME_PER_AIR_BLOCK
        self.bdata[K_MAX_VOLUME] = self.max_fluid_volume

        self._restore_fuel_accounting()

        stored_temps = self.bdata[K_TEMPS] or {}
        temps = {}  # type: dict[Column, float]
        for col in heat_cells:
            temps[col] = float(stored_temps.get(_col_key(col), AMBIENT_KELVIN))
        self._temps = temps
        self._persist_temps()

        self.bdata[K_STRUCT_OK] = 1
        self.bdata[K_FAIL_REASON] = ""
        self.bdata[K_FAIL_POS] = []
        self.ResetDeactiveFlags()

    def _count_air_blocks(self, res):
        # type: (ReactorStructure) -> int
        inner_min = (res.min_pos[0] + 1, res.min_pos[1] + 1, res.min_pos[2] + 1)
        inner_max = (res.max_pos[0] - 1, res.max_pos[1] - 1, res.max_pos[2] - 1)
        palette = GetBlockPaletteBetweenPos(
            self.dim, inner_min, inner_max, eliminateAir=False
        )
        if palette is not None:
            return len(palette.GetLocalPosListOfBlocks(AIR))
        # 调色板不可用时按检测结论推导: 内部非空气格恰为各功能柱整列
        side = res.max_pos[0] - res.min_pos[0] - 1
        column_count = len(self._grid)
        return (side * side - column_count) * self._inner_h

    def _set_unformed(self, reason, fail_pos=None):
        # type: (str | None, Pos | None) -> None
        self._formed = False
        self._min_pos = None
        self._max_pos = None
        self._inner_h = 0
        self._grid = {}
        self._fuel_cols = []
        self._coolant_cols = []
        self._coolant_inputs = []
        self._coolant_outputs = []
        self._pairs = []
        self._refl_count = {}
        self._fuel_neighbors = {}
        # 燃料记账保留在 bdata(暂态失效常见, 修复后恢复); 温度清回环境
        self._fuel_cells = {}
        self._fuel_ids = {}
        self._temps = {}
        self.bdata[K_TEMPS] = {}
        self.bdata[K_STRUCT_OK] = 0
        self.bdata[K_FAIL_REASON] = reason or ""
        self.bdata[K_FAIL_POS] = list(fail_pos) if fail_pos else []
        # 罐停止进液, 存量保留
        self.max_fluid_volume = 0
        self.bdata[K_MAX_VOLUME] = 0
        self.SetDeactiveFlag(DEACTIVE_FLAG_STRUCTURE_BROKEN)

    def _restore_fuel_accounting(self):
        # type: () -> None
        new_keys = set(_col_key(col) for col in self._fuel_cols)
        for key in self.bdata[K_FUEL_COLS] or []:
            if key not in new_keys:
                # 记账柱已不在结构中: 按剩余量归还为掉落物
                self._eject_column_key(key)
        cells_map = {}  # type: dict[Column, list[int]]
        ids_map = {}  # type: dict[Column, list[str]]
        for col in self._fuel_cols:
            key = _col_key(col)
            cells = list(self.bdata[K_FUEL_CELLS_PREFIX + key] or [])
            ids = list(self.bdata[K_FUEL_IDS_PREFIX + key] or [])
            if len(ids) > len(cells):
                del ids[len(cells) :]
            elif len(cells) > len(ids):
                del cells[len(ids) :]
            # 结构变矮时容纳不下的棒弹出
            while len(cells) > self._inner_h:
                self._drop_fuel_item(ids.pop(), cells.pop())
            cells_map[col] = cells
            ids_map[col] = ids
        self._fuel_cells = cells_map
        self._fuel_ids = ids_map
        self._persist_fuel()

    # ==== 热模拟步(每 5t) ====

    def _heat_step(self):
        # type: () -> None
        if self._dirty:
            self._redetect()
        if not self._formed:
            return
        self._neutron_step()
        self._transfer_step()
        self._boil_step()
        for col in self._temps:
            if self._temps[col] < AMBIENT_KELVIN:
                self._temps[col] = AMBIENT_KELVIN
        self._persist_temps()

    def _neutron_step(self):
        # type: () -> None
        if not self._fuel_cols:
            return
        cap = self._inner_h * HEAT_CAPACITY_PER_COLUMN_BLOCK
        # 相互增强按步首快照结算, 避免遍历顺序偏差
        snapshot = {}  # type: dict[Column, list[int]]
        for col, cells in self._fuel_cells.items():
            snapshot[col] = list(cells)
        changed = False
        for col in self._fuel_cols:
            cells = self._fuel_cells.get(col)
            if not cells:
                continue
            ids = self._fuel_ids[col]
            refl = self._refl_count.get(col, 0)
            nb_cols = self._fuel_neighbors.get(col, [])
            heat = 0.0
            for i in range(len(cells)):
                left = cells[i]
                if left <= 0:
                    continue  # 枯竭滞留棒: 不产不吸
                recipe = fuel_recipes.get(ids[i])
                if recipe is None:
                    continue
                # 邻接反射柱把本层发射的中子全数弹回
                rate = recipe.neutron_produce_rate * refl
                # 相邻燃料柱: 吸收对方同层发射的中子(对方该层需在产)
                for nb in nb_cols:
                    nb_cells = snapshot.get(nb)
                    if not nb_cells or i >= len(nb_cells) or nb_cells[i] <= 0:
                        continue
                    nb_recipe = fuel_recipes.get(self._fuel_ids[nb][i])
                    if nb_recipe is not None:
                        rate += nb_recipe.neutron_produce_rate
                if rate <= 0:
                    continue
                consume = min(left, rate * STEP)
                cells[i] = left - consume
                heat += consume * recipe.heat_per_neutron
                changed = True
            if heat > 0:
                self._temps[col] = self._temps.get(col, AMBIENT_KELVIN) + heat / cap
        if changed:
            self._persist_fuel()

    def _transfer_step(self):
        # type: () -> None
        if not self._pairs:
            return
        cap = self._inner_h * HEAT_CAPACITY_PER_COLUMN_BLOCK
        t0 = dict(self._temps)
        net = {}  # type: dict[Column, float]
        for a, b, k in self._pairs:
            q = k * (t0.get(a, AMBIENT_KELVIN) - t0.get(b, AMBIENT_KELVIN)) * STEP
            net[a] = net.get(a, 0.0) - q
            net[b] = net.get(b, 0.0) + q
        for col, dq in net.items():
            self._temps[col] = t0.get(col, AMBIENT_KELVIN) + dq / cap

    def _boil_step(self):
        # type: () -> None
        if not self._coolant_cols or self.fluid_volume <= 0:
            return
        recipe = coolant_recipes.get(self.fluid_id)
        if recipe is None:
            return
        steam_id = recipe.output_coolant_fluid_id
        ports = []  # type: list[FluidContainer]
        for pos in self._coolant_outputs:
            port = GetMachineWithoutCls(self.dim, pos[0], pos[1], pos[2])
            if isinstance(port, FluidContainer):
                ports.append(port)
        cap = self._inner_h * HEAT_CAPACITY_PER_COLUMN_BLOCK
        for col in self._coolant_cols:
            temp = self._temps.get(col, AMBIENT_KELVIN)
            over = temp - recipe.boiling_point
            if over <= 0:
                continue
            boil_cap = (
                COOLANT_BOIL_MB_PER_KELVIN_PER_BLOCK * self._inner_h * over * STEP
            )
            space = 0.0
            for port in ports:
                if port.fluid_id is None:
                    space += port.max_fluid_volume
                elif port.fluid_id == steam_id:
                    space += max(0.0, port.max_fluid_volume - port.fluid_volume)
            volume = min(
                self.fluid_volume, boil_cap, space / recipe.output_mb_per_input_mb
            )
            if volume <= 0:
                continue
            produce = volume * recipe.output_mb_per_input_mb
            for port in ports:
                _, produce = port.AddFluid(steam_id, produce)
                if produce <= 0:
                    break
            self.fluid_volume = self.fluid_volume - volume
            self._temps[col] = temp - volume * recipe.heat_absorb_per_mb / cap
            self._consumed_acc += volume
            if self.fluid_volume <= 0:
                break

    # ==== 容器步(每 20t) ====

    def _container_step(self):
        # type: () -> None
        if not self._formed:
            # 未成型时兜底重检: 覆盖收不到移除事件的非反应堆杂物与区块加载竞态
            self._redetect()
        if self._formed:
            self._pull_coolant()
            self._eject_depleted()
            self._load_fuel()
            self._persist_fuel()
        self._cool_rate = self._consumed_acc / float(CONTAINER_STEP)
        self._consumed_acc = 0.0
        self.CallSync()

    def _pull_coolant(self):
        # type: () -> None
        free = self.max_fluid_volume - self.fluid_volume
        if free <= 0:
            return
        for pos in self._coolant_inputs:
            port = GetMachineWithoutCls(self.dim, pos[0], pos[1], pos[2])
            if not isinstance(port, FluidContainer):
                continue
            pid = port.fluid_id
            if pid is None or pid not in coolant_recipes:
                continue
            if self.fluid_id is not None and pid != self.fluid_id:
                continue
            move = min(port.fluid_volume, free)
            if move <= 0:
                continue
            if self.fluid_id is None:
                self.fluid_id = pid
            port.fluid_volume = port.fluid_volume - move
            self.fluid_volume = self.fluid_volume + move
            free -= move
            if free <= 0:
                return

    def _eject_depleted(self):
        # type: () -> None
        for col in self._fuel_cols:
            cells = self._fuel_cells.get(col)
            if not cells or cells[0] > 0:
                continue
            port = GetMachineWithoutCls(self.dim, col[0], self._min_pos[1], col[1])
            if not isinstance(port, ItemContainer):
                continue
            while cells and cells[0] <= 0:
                ids = self._fuel_ids[col]
                recipe = fuel_recipes.get(ids[0]) if ids else None
                out_id = recipe.output_fuel_bar_id if recipe is not None else None
                if out_id:
                    rest = port.OutputItem(Item(out_id, count=1))
                    if rest is not None:
                        break  # 输出口满: 枯竭棒滞留原格, 柱功率随之下降
                # 弹出后上方棒整体下移
                cells.pop(0)
                if ids:
                    ids.pop(0)

    def _load_fuel(self):
        # type: () -> None
        for col in self._fuel_cols:
            cells = self._fuel_cells.setdefault(col, [])
            ids = self._fuel_ids.setdefault(col, [])
            space = self._inner_h - len(cells)
            if space <= 0:
                continue
            port = GetMachineWithoutCls(self.dim, col[0], self._max_pos[1], col[1])
            if not isinstance(port, ItemContainer):
                continue
            item = port.GetSlotItem(0, get_user_data=True)
            if item is None:
                continue
            recipe = fuel_recipes.get(item.newItemName)
            if recipe is None:
                continue
            left = recipe.durability
            if item.userData:
                left = GetValueWithDefault(
                    item.userData, K_FUEL_LEFT_USERDATA, recipe.durability
                )
            count = min(space, item.count)
            for _ in range(count):
                cells.append(int(left))
                ids.append(item.newItemName)
            item.count -= count
            port.SetSlotItem(0, item if item.count > 0 else None)

    # ==== 持久化与归还 ====

    def _persist_fuel(self):
        # type: () -> None
        keys = []
        for col in self._fuel_cols:
            key = _col_key(col)
            keys.append(key)
            self.bdata[K_FUEL_CELLS_PREFIX + key] = list(
                self._fuel_cells.get(col) or []
            )
            self.bdata[K_FUEL_IDS_PREFIX + key] = list(self._fuel_ids.get(col) or [])
        self.bdata[K_FUEL_COLS] = keys

    def _persist_temps(self):
        # type: () -> None
        self.bdata[K_TEMPS] = {_col_key(col): temp for col, temp in self._temps.items()}

    def _eject_column_key(self, key):
        # type: (str) -> None
        cells = self.bdata[K_FUEL_CELLS_PREFIX + key] or []
        ids = self.bdata[K_FUEL_IDS_PREFIX + key] or []
        for i in range(len(ids)):
            left = cells[i] if i < len(cells) else 0
            self._drop_fuel_item(ids[i], left)
        self.bdata[K_FUEL_CELLS_PREFIX + key] = []
        self.bdata[K_FUEL_IDS_PREFIX + key] = []

    def _drop_fuel_item(self, fuel_id, left):
        # type: (str, int) -> None
        recipe = fuel_recipes.get(fuel_id)
        if left <= 0 and recipe is not None and recipe.output_fuel_bar_id:
            item = Item(recipe.output_fuel_bar_id, count=1)
        else:
            user_data = None
            if recipe is not None and left < recipe.durability:
                user_data = {K_FUEL_LEFT_USERDATA: nbt.Int(int(left))}
            item = Item(fuel_id, count=1, userData=user_data)
        SpawnDroppedItem(self.dim, (self.x, self.y + 1, self.z), item)

    # ==== UI 数据聚合 ====

    def OnSync(self):
        # type: () -> None
        if self._pending:
            return  # 暂态停摆期间保留上次聚合数据, 避免 UI 闪空
        if not self._formed or self._min_pos is None:
            self.bdata[K_UI_SIDE] = 0
            self.bdata[K_UI_TYPES] = []
            self.bdata[K_UI_ITEMS] = []
            self.bdata[K_UI_MAX_TEMP] = float(AMBIENT_KELVIN)
            self.bdata[K_UI_COOL_RATE] = 0.0
            return
        types = []  # type: list[int]
        items = []  # type: list[str]
        for z in range(self._min_pos[2] + 1, self._max_pos[2]):
            for x in range(self._min_pos[0] + 1, self._max_pos[0]):
                col = (x, z)
                cell = self._grid.get(col, CELL_AIR)
                types.append(cell)
                if cell == CELL_FUEL:
                    items.append(self._fuel_port_item_id(col))
                elif cell == CELL_COOLANT:
                    items.append(self.fluid_id or "")
                else:
                    items.append("")
        max_temp = float(AMBIENT_KELVIN)
        for col in self._fuel_cols:
            temp = self._temps.get(col, AMBIENT_KELVIN)
            if temp > max_temp:
                max_temp = temp
        self.bdata[K_UI_SIDE] = self._max_pos[0] - self._min_pos[0] - 1
        self.bdata[K_UI_TYPES] = types
        self.bdata[K_UI_ITEMS] = items
        self.bdata[K_UI_MAX_TEMP] = max_temp
        self.bdata[K_UI_COOL_RATE] = self._cool_rate

    def _fuel_port_item_id(self, col):
        # type: (Column) -> str
        port = GetMachineWithoutCls(self.dim, col[0], self._max_pos[1], col[1])
        if isinstance(port, ItemContainer):
            item = port.GetSlotItem(0, get_user_data=False)
            if item is not None:
                return item.newItemName
        return ""


# ==== 全局方块变更监听: 区域内变更标脏/重检 ====


@EntityPlaceBlockAfterServerEvent.Listen(0)
@Delay(0)  # 延迟一拍, 确保新方块的实体与机器实例就绪
def _on_block_placed(event):
    # type: (EntityPlaceBlockAfterServerEvent) -> None
    is_controller = event.fullName == FissionReactor.CONTROLLER
    dim_map = _controllers.get(event.dimensionId)
    if dim_map:
        pos = (event.x, event.y, event.z)
        for machine in list(dim_map.values()):
            if (machine.x, machine.y, machine.z) == pos:
                continue
            if machine._is_inside(event.x, event.y, event.z):
                machine.mark_dirty()
                if not machine._formed:
                    machine._redetect()  # 建造中即时反馈 active 状态
    if is_controller:
        machine = GetMachineWithoutCls(event.dimensionId, event.x, event.y, event.z)
        if isinstance(machine, FissionReactorController):
            # 失败原因与坐标写入 bdata, 由控制器面板 structure_not_found_tip 展示
            machine._redetect()


@ChunkLoadedServerEvent.Listen(0)
def _on_chunk_loaded(event):
    # type: (ChunkLoadedServerEvent) -> None
    # 未成型(含暂态停摆)且区域触及新加载区块的控制器尽快复检, 免等 20t 兜底
    dim_map = _controllers.get(event.dimension)
    if not dim_map:
        return
    x_lo = event.chunkPosX * 16
    z_lo = event.chunkPosZ * 16
    for machine in list(dim_map.values()):
        if machine._formed:
            continue
        near_x = min(max(machine.x, x_lo), x_lo + 15)
        near_z = min(max(machine.z, z_lo), z_lo + 15)
        if machine._is_inside(near_x, machine.y, near_z):
            machine.mark_dirty()


@BlockRemoveServerEvent.Listen(1)
@Delay(0)  # 事件触发时原方块仍在, 延迟一拍再标脏
def _on_block_removed(event):
    # type: (BlockRemoveServerEvent) -> None
    dim_map = _controllers.get(event.dimension)
    if not dim_map:
        return
    pos = (event.x, event.y, event.z)
    for machine in list(dim_map.values()):
        if (machine.x, machine.y, machine.z) == pos:
            continue  # 控制器自身破坏由 OnDestroy 处理
        if machine._is_inside(event.x, event.y, event.z):
            machine.mark_dirty()

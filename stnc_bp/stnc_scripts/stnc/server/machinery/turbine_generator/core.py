# coding=utf-8
"""涡轮发电机控制器与事件驱动结构生命周期。"""
from math import log10
from stnc_scripts.tooldelta.api.server import UpdateBlockStates, GetBlockEntityData
from stnc_scripts.tooldelta.extensions.super_executor import SuperExecutorMeta
from stnc_scripts.stnc.common.define.enums.multiblock import (
    TurbineGenerator as TG,
)
from stnc_scripts.stnc.common.machinery_def.basic import K_MAX_VOLUME
from stnc_scripts.stnc.common.machinery_def.turbine_generator import (
    K_CONDENSATION_RATE,
    K_ENERGY_RATE,
    K_FAIL_POS,
    K_FAIL_REASON,
    K_FORMED,
    K_GAS_INPUT_RATE,
    K_MAX_CONDENSATION_RATE,
    K_MAX_ENERGY_RATE,
    TURBINE_RECIPES,
)
from ...dependencies.machinery.basic import (
    BaseMachine,
    FluidContainer,
    GUIControl,
    RegisterMachine,
)
from ...dependencies.machinery.multi_block_structure import (
    DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK,
    DetectArea,
    add_detect_area,
    remove_detect_area,
)
from ...dependencies.machinery.pool import GetMachineWithoutCls
from .interfaces import (
    TurbineCondensateOutputPort,
    TurbineEnergyOutputPort,
    TurbineGasInputPort,
)
from .structure import Reason, detect_structure


WATER = "minecraft:water"
VOLUME_PER_INTERIOR_BLOCK = 64000
RF_STORAGE_PER_INTERIOR_BLOCK = 120000
CONDENSATION_PER_MODULE = 2000.0
ENERGY_PER_GENERATOR = 8000


class _TurbineDetectionBounds(object):
    min_x = -10
    min_y = -10
    min_z = 0
    max_x = 10
    max_y = 10
    max_z = 11
    palette_data = {0: tuple(TG.all())}


DETECTION_BOUNDS = _TurbineDetectionBounds()


class TurbineGeneratorDetectArea(DetectArea):
    def __init__(self, dim, center_x, center_y, center_z, bound_machine):
        self.enabled = True
        DetectArea.__init__(
            self, dim, center_x, center_y, center_z, bound_machine
        )

    def flush_status(self):
        if not self.enabled:
            return
        machine = self.bound
        if not isinstance(machine, TurbineGenerator):
            return
        if self.inited:
            machine._redetect()
        else:
            machine._set_unformed(Reason.CHUNK_NOT_LOADED)


@RegisterMachine
class TurbineGenerator(BaseMachine, FluidContainer, GUIControl):
    block_name = TG.CONTROLLER
    is_non_energy_machine = True
    store_rf_max = 0
    energy_io_mode = (2, 2, 2, 2, 2, 2)
    fluid_io_mode = (2, 2, 2, 2, 2, 2)
    max_fluid_volume = 0
    structure_palette = DETECTION_BOUNDS

    @SuperExecutorMeta.execute_super
    def __init__(self, dim, x, y, z, block_entity_data):
        self._formed = False
        self._structure = None
        self._gas_inputs = []
        self._condensate_outputs = []
        self._energy_outputs = []
        self._bound_gas_inputs = []
        self._bound_energy_outputs = []
        self._condensator_count = 0
        self._generator_count = 0
        self._lowest_rotor_pos = None
        self._rotor_height = 0
        self._active = False
        self._last_destroy_flag = DEACTIVE_FLAG_STRUCTURE_BLOCK_LACK
        self._detect_area_registered = False
        self._last_gas_input_rate = None
        self.bdata[K_FORMED] = False
        self.bdata[K_FAIL_REASON] = ""
        self.bdata[K_FAIL_POS] = []
        self.bdata[K_GAS_INPUT_RATE] = 0.0
        self.bdata[K_CONDENSATION_RATE] = 0.0
        self.bdata[K_ENERGY_RATE] = 0
        self.bdata[K_MAX_CONDENSATION_RATE] = 0.0
        self.bdata[K_MAX_ENERGY_RATE] = 0
        self._palette = self.structure_palette
        self.area = TurbineGeneratorDetectArea(
            self.dim, self.x, self.y, self.z, self
        )
        if not self.area.inited:
            self.bdata[K_FAIL_REASON] = Reason.CHUNK_NOT_LOADED
        add_detect_area(self.dim, self.area)
        self._detect_area_registered = True

    @property
    def formed(self):
        return self._formed

    @property
    def lowest_rotor_pos(self):
        return self._lowest_rotor_pos

    @property
    def rotor_height(self):
        return self._rotor_height

    def CanAddFluid(self, fluid_id):
        return (
            self._formed
            and fluid_id in TURBINE_RECIPES
            and FluidContainer.CanAddFluid(self, fluid_id)
        )

    def AddFluid(self, fluid_id, fluid_volume):
        if not self.CanAddFluid(fluid_id):
            return False, fluid_volume
        return FluidContainer.AddFluid(self, fluid_id, fluid_volume)

    def OnTicking(self):
        self._set_rates(0.0, 0.0, 0)
        if not self._formed:
            self._update_active_state(False)
            return
        if self.fluid_id is None:
            self._pull_gas_from_inputs()
        if self.fluid_id is None or self.fluid_volume <= 0:
            self._update_active_state(False)
            return
        recipe = TURBINE_RECIPES.get(self.fluid_id)
        if recipe is None:
            self._update_active_state(False)
            return

        max_condensation = self._condensator_count * CONDENSATION_PER_MODULE
        max_energy = self._generator_count * ENERGY_PER_GENERATOR
        if max_condensation <= 0:
            self._update_active_state(False)
            return
        gas_volume = min(
            self.fluid_volume,
            max_condensation / recipe.condensation_multiplier,
        )
        if gas_volume <= 0:
            self._update_active_state(False)
            return

        energy = int(gas_volume * recipe.energy / recipe.gas_volume)
        energy = min(energy, max_energy)
        condensate = gas_volume * recipe.condensation_multiplier
        self._reduce_gas(gas_volume)
        _, overflow = self.AddPower(energy)
        self._output_energy(energy)
        if overflow > 0:
            self.AddPower(overflow)
        self._output_condensate(condensate)
        self._set_rates(gas_volume, condensate, energy)
        self._update_active_state(True)

    def OnReducedFluid(self, fluid_id, reduced_fluid_volume):
        if self.fluid_id is None:
            self._pull_gas_from_inputs()

    @SuperExecutorMeta.execute_super
    def OnDestroy(self):
        self._update_rotor_rot_speed(0.0)
        self._unbind_gas_inputs()
        self._unbind_energy_outputs()
        self._remove_detect_area()

    @SuperExecutorMeta.execute_super
    def OnUnload(self):
        self._unbind_gas_inputs()
        self._unbind_energy_outputs()
        self._remove_detect_area()

    def _remove_detect_area(self):
        if not self._detect_area_registered:
            return
        self.area.enabled = False
        remove_detect_area(self.dim, self.area)
        self._detect_area_registered = False

    def _set_rates(self, gas_input, condensation, energy):
        # type: (float, float, float) -> None
        self.bdata[K_GAS_INPUT_RATE] = float(gas_input)
        self.bdata[K_CONDENSATION_RATE] = float(condensation)
        self.bdata[K_ENERGY_RATE] = int(energy)

        if self._last_gas_input_rate != gas_input:
            self._update_rotor_rot_speed(log10(1 + gas_input) / 2.0)
            self._last_gas_input_rate = gas_input

    def _update_rotor_rot_speed(self, speed):
        # type: (float) -> None
        if self.lowest_rotor_pos is None or self.rotor_height <= 0:
            return
        rotor_x, rotor_min_y, rotor_z = self.lowest_rotor_pos
        for y in range(rotor_min_y, rotor_min_y + self.rotor_height):
            rotor_bdata = GetBlockEntityData(self.dim, (rotor_x, y, rotor_z))
            if rotor_bdata is not None:
                rotor_bdata["st:rot_speed"] = float(speed)

    def _set_unformed(self, reason="", fail_pos=None):
        self._update_rotor_rot_speed(0.0)
        self._unbind_gas_inputs()
        self._unbind_energy_outputs()
        self._formed = False
        self._structure = None
        self._gas_inputs = []
        self._condensate_outputs = []
        self._energy_outputs = []
        self._condensator_count = 0
        self._generator_count = 0
        self._lowest_rotor_pos = None
        self._rotor_height = 0
        self.max_fluid_volume = 0
        self.store_rf_max = 0
        self.bdata[K_MAX_VOLUME] = 0
        self.bdata[K_FORMED] = False
        self.bdata[K_FAIL_REASON] = reason or ""
        self.bdata[K_FAIL_POS] = list(fail_pos) if fail_pos else []
        self.bdata[K_MAX_CONDENSATION_RATE] = 0.0
        self.bdata[K_MAX_ENERGY_RATE] = 0
        self._set_rates(0.0, 0.0, 0)
        self._update_active_state(False)

    def _redetect(self):
        result = detect_structure(self.dim, (self.x, self.y, self.z))
        if not result.ok:
            self._set_unformed(result.reason, result.fail_pos)
            return False

        self._unbind_gas_inputs()
        self._unbind_energy_outputs()
        self._formed = True
        self._structure = result
        self._gas_inputs = list(result.gas_inputs)
        self._condensate_outputs = list(result.condensate_outputs)
        self._energy_outputs = list(result.energy_outputs)
        self._condensator_count = result.condensator_count
        self._generator_count = result.generator_count
        self._lowest_rotor_pos = result.lowest_rotor_pos
        self._rotor_height = result.rotor_height
        xmin, ymin, zmin = result.min_pos
        xmax, ymax, zmax = result.max_pos
        interior_volume = (
            (xmax - xmin - 1)
            * (ymax - ymin - 1)
            * (zmax - zmin - 1)
        )
        self.max_fluid_volume = interior_volume * VOLUME_PER_INTERIOR_BLOCK
        self.store_rf_max = interior_volume * RF_STORAGE_PER_INTERIOR_BLOCK
        self.store_rf = min(self.store_rf, self.store_rf_max)
        self.bdata[K_MAX_VOLUME] = self.max_fluid_volume
        self.bdata[K_FORMED] = True
        self.bdata[K_FAIL_REASON] = ""
        self.bdata[K_FAIL_POS] = []
        self.bdata[K_MAX_CONDENSATION_RATE] = (
            self._condensator_count * CONDENSATION_PER_MODULE
        )
        self.bdata[K_MAX_ENERGY_RATE] = (
            self._generator_count * ENERGY_PER_GENERATOR
        )
        self._bind_gas_inputs()
        self._bind_energy_outputs()
        if self.fluid_id is None:
            self._pull_gas_from_inputs()
        self._update_active_state(False)
        return True

    def _bind_gas_inputs(self):
        for pos in self._gas_inputs:
            machine = GetMachineWithoutCls(self.dim, pos[0], pos[1], pos[2])
            if not isinstance(machine, TurbineGasInputPort):
                continue
            machine.SetMachineRef(self)
            self._bound_gas_inputs.append(machine)

    def _unbind_gas_inputs(self):
        for machine in self._bound_gas_inputs:
            if machine.getMachineRef() is self:
                machine.UnsetMachineRef()
        self._bound_gas_inputs = []

    def _bind_energy_outputs(self):
        for pos in self._energy_outputs:
            machine = GetMachineWithoutCls(self.dim, pos[0], pos[1], pos[2])
            if not isinstance(machine, TurbineEnergyOutputPort):
                continue
            machine.SetMachineRef(self)
            self._bound_energy_outputs.append(machine)

    def _unbind_energy_outputs(self):
        for machine in self._bound_energy_outputs:
            if machine.getMachineRef() is self:
                machine.UnsetMachineRef()
        self._bound_energy_outputs = []

    def _pull_gas_from_inputs(self):
        free = self.max_fluid_volume - self.fluid_volume
        if free <= 0:
            return
        for machine in self._bound_gas_inputs:
            if machine.fluid_id not in TURBINE_RECIPES or machine.fluid_volume <= 0:
                continue
            if self.fluid_id not in (None, machine.fluid_id):
                continue
            moved = min(free, machine.fluid_volume)
            if self.fluid_id is None:
                self.fluid_id = machine.fluid_id
            machine.fluid_volume -= moved
            self.fluid_volume += moved
            free -= moved
            if free <= 0:
                return

    def _reduce_gas(self, volume):
        if volume <= 0 or self.fluid_id is None:
            return
        fluid_id = self.fluid_id
        self.fluid_volume -= volume
        self._on_reduced_fluid(fluid_id, volume)

    def _output_energy(self, energy):
        remaining = min(energy, self.store_rf)
        for machine in self._bound_energy_outputs:
            if remaining <= 0:
                break
            _, remaining = machine.OutputPower(remaining)

    def _output_condensate(self, volume):
        remaining = volume
        for pos in self._condensate_outputs:
            if remaining <= 0:
                break
            machine = GetMachineWithoutCls(self.dim, pos[0], pos[1], pos[2])
            if not isinstance(machine, TurbineCondensateOutputPort):
                continue
            if not machine.CanAddFluid(WATER):
                continue
            _, remaining = machine.OutputFluid(WATER, remaining)

    def _update_active_state(self, active):
        active = bool(active) and self._formed
        if active == self._active:
            return
        self._active = active
        UpdateBlockStates(
            self.dim,
            (self.x, self.y, self.z),
            {"skybluetech:active": active},
        )


__all__ = ["TurbineGenerator"]

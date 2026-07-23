# coding=utf-8
from stnc_scripts.tooldelta.api.server import (
    GetBlockEntityData,
    GetBlockStates,
    UpdateBlockStates,
)
from ....common.define.enums.stnc_fluids import STNCGas
from ....common.define.enums.transmitters import STNCTransmitters
from ....common.dependencies.fluids import Common
from ....common.dependencies.transmitter import TransmitterType
from ...dependencies.transmitters.base import (
    AP_MODE_OUTPUT,
    BaseAccessPoint,
    BaseNetwork,
)
from ...dependencies.transmitters.constants import FACING_EN

INT32 = 1 << 32

TRANSFER_SPEED = 16000
# 每 5t 一个运输周期, 容量需容纳一整个周期的流量, 否则会限制实际速率
CAPACITY = TRANSFER_SPEED * 5

# 仿照前置模组 pipe 的运输限制: 加压管道在青铜流体管道(Common)的基础上,
# 额外允许运输 STNCGas 类气体(六氟化铀等)
PIPE_CAN_TRANSMIT_FLUID_MAPPING = {
    STNCTransmitters.PIPE_PRESSURIZED: lambda f: (
        f in Common.all_sub() or f in STNCGas.all_sub()
    ),
}


class PressurizedPipeNetwork(BaseNetwork["PressurizedPipeAccessPoint"]):
    network_type = TransmitterType.PIPE

    def __init__(self, dim, group_inputs, group_outputs, nodes, transmitter_id):
        super(PressurizedPipeNetwork, self).__init__(
            dim, group_inputs, group_outputs, nodes, transmitter_id
        )
        self.capacity = CAPACITY
        self.pumped_this_cycle = False
        self.load_network_data()

    @classmethod
    def calc_transfer_speed(cls, block_name):
        return TRANSFER_SPEED * 5

    @classmethod
    def calc_capacity(cls, block_name):
        return CAPACITY

    def get_data_store_node(self):
        return min(
            self.nodes, key=lambda pos: pos[0] * INT32 * INT32 + pos[1] * INT32 + pos[2]
        )

    def load_network_data(self):
        b = GetBlockEntityData(self.dim, self.get_data_store_node())
        if b is not None:
            self.fluid_id = b["fluid_id"]
            self.fluid_volume = b["fluid_volume"] or 0.0
            if self.fluid_id is None or self.fluid_volume <= 0:
                self.fluid_id = None
                self.fluid_volume = 0.0

    def save_network_data(self):
        b = GetBlockEntityData(self.dim, self.get_data_store_node())
        if b is not None:
            if self.fluid_id is None or self.fluid_volume <= 0:
                self.fluid_id = None
                self.fluid_volume = 0.0
            b["fluid_id"] = self.fluid_id
            b["fluid_volume"] = self.fluid_volume

    def __repr__(self):
        return "PressurizedPipeNetwork({}, {}, {})".format(
            self.dim, self.group_inputs, self.group_outputs
        )


class PressurizedPipeAccessPoint(BaseAccessPoint["PressurizedPipeNetwork"]):
    def __init__(self, dim, x, y, z, access_facing, io_mode):
        # type: (int, int, int, int, int, int) -> None
        super(PressurizedPipeAccessPoint, self).__init__(
            dim, x, y, z, access_facing, io_mode
        )
        # io_mode 为 -1 时是仅用于集合比对的临时接入点, 不能据其改写方块状态
        if io_mode != -1:
            self._sync_io_mode_state()

    def _sync_io_mode_state(self):
        # 把提取模式同步到 cable_io 方块状态, 仅用于显示提取口模型
        key = "skybluetech:cable_io_" + FACING_EN[self.access_facing]
        io_state = bool(self.io_mode & AP_MODE_OUTPUT)
        states = GetBlockStates(self.dim, (self.x, self.y, self.z))
        if states is not None and states.get(key) != io_state:
            UpdateBlockStates(self.dim, (self.x, self.y, self.z), {key: io_state})

    def __repr__(self):
        return "PressurizedPipeAP({}, {}, {}, {}, {})".format(
            self.dim, self.x, self.y, self.z, self.access_facing
        )

# coding=utf-8
import time
from stnc_scripts.tooldelta.api.client import (
    SetBlockEntityMolangValue,
    GetBlockEntityData,
)
from stnc_scripts.tooldelta.events.client import (
    ModBlockEntityLoadedClientEvent,
    ModBlockEntityTickClientEvent,
)
from stnc_scripts.tooldelta.utils.nbt import GetValueWithDefault


@ModBlockEntityLoadedClientEvent.Listen()
def onModBlockLoaded(event):
    # type: (ModBlockEntityLoadedClientEvent) -> None
    if event.blockName == "stnc:tg_rotor":
        SetBlockEntityMolangValue(
            (event.posX, event.posY, event.posZ),
            "variable.rot_time",
            1.0 + time.time() % 3600 - (event.posY / 5.0) % 1.0,
        )


@ModBlockEntityTickClientEvent.Listen()
def onModBlockTick(event):
    # type: (ModBlockEntityTickClientEvent) -> None
    if event.blockName == "stnc:tg_rotor":
        data = GetBlockEntityData(event.posX, event.posY, event.posZ)
        if data is None:
            return
        rot_speed = GetValueWithDefault(data.get("exData", {}), "st:rot_speed", 0.0)
        SetBlockEntityMolangValue(
            (event.posX, event.posY, event.posZ),
            "variable.rot_speed",
            rot_speed,
        )

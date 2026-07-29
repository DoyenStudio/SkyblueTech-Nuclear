# coding=utf-8
from stnc_scripts.tooldelta.events.basic import CustomC2SEvent


class LightFissionReactorSetRunningRequest(CustomC2SEvent):
    name = "stnc:LFRSetRunning"

    def __init__(self, x, y, z, running, player_id=""):
        # type: (int, int, int, bool, str) -> None
        self.x = x
        self.y = y
        self.z = z
        self.running = bool(running)
        self.player_id = player_id

    def marshal(self):
        return {
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "running": self.running,
        }

    @classmethod
    def unmarshal(cls, data):
        return cls(
            data["x"],
            data["y"],
            data["z"],
            data["running"],
            data["__id__"],
        )


__all__ = ["LightFissionReactorSetRunningRequest"]


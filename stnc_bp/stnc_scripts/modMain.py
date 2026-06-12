# coding=utf-8

from .tooldelta.mod_main import ToolDeltaMod, RegisterMod
from . import entry


@RegisterMod()
class SkyblueTech(ToolDeltaMod):
    name = "SkyblueTech-nuclear"
    version = (1, 0, 0)

    def OnClientInited(self):
        entry.init_client()

    def OnServerInited(self):
        entry.init_server()

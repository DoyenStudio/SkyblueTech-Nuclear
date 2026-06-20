# coding=utf-8
from .tooldelta.mod_main import ToolDeltaMod, RegisterMod
from .tooldelta.events import LoadClientAddonScriptsAfter, LoadServerAddonScriptsAfter
from . import entry


@RegisterMod()
class SkyblueTechNuclear(ToolDeltaMod):
    name = "SkyblueTech-nuclear"
    version = (1, 0, 0)


@LoadClientAddonScriptsAfter.Listen()
def OnClientInited(self):
    entry.init_client()


@LoadServerAddonScriptsAfter.Listen()
def OnServerInited(self):
    entry.init_server()

# coding=utf-8
from stnc_scripts.tooldelta.internal import InServerEnv


if InServerEnv():
    import mod.server.extraServerApi as api
else:
    import mod.client.extraClientApi as api

extra_pages_module = api.ImportModule(
    "skybluetech_scripts.skybluetech.client.ui.machinery_extra_pages"
)

CableSettingsPage = extra_pages_module.CableSettingsPage
CableSettingsPageIndirectional = extra_pages_module.CableSettingsPageIndirectional
PipeSettingsPage = extra_pages_module.PipeSettingsPage
PipeSettingsPageIndirectional = extra_pages_module.PipeSettingsPageIndirectional

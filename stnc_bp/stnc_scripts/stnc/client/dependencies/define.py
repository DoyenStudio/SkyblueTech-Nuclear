# coding=utf-8
import mod.client.extraClientApi as api

define_module = api.ImportModule(
    "skybluetech_scripts.skybluetech.client.ui.machinery.define"
)

MachinePanelUI = define_module.MachinePanelUI
MachinePanelUIProxy = define_module.MachinePanelUIProxy

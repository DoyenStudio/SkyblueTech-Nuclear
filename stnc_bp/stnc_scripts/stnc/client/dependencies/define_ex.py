# coding=utf-8
import mod.client.extraClientApi as api

define_ex_module = api.ImportModule(
    "skybluetech_scripts.skybluetech.client.ui.machinery.define_ex"
)

MAIN_PATH = define_ex_module.MAIN_PATH
MachinePanelUIProxyEx = define_ex_module.MachinePanelUIProxyEx

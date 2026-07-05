# coding=utf-8
from ...dependencies.transmitters.base import ActionModule
from .logic import logic_module

# 禁用扳手切换输入/提取模式, 接入点模式由 logic 中的检测函数自动决定
action_module = ActionModule(logic_module, enable_io_mode_settings=False)

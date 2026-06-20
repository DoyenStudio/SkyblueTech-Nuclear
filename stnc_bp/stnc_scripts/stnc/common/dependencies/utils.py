# coding=utf-8
from stnc_scripts.tooldelta.internal import InServerEnv


def ImportModule(
    module_name,  # type: str
):
    if InServerEnv():
        import mod.server.extraServerApi as api
    else:
        import mod.client.extraClientApi as api

    return api.ImportModule(module_name)

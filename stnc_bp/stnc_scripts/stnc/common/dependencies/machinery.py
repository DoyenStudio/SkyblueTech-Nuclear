# coding=utf-8
from .utils import ImportModule

utils_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.define.id_enum.utils"
)

SimpleEnum = utils_module.SimpleEnum

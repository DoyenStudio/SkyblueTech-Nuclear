# coding=utf-8
from .utils import ImportModule

transmitter_module = ImportModule(
    "skybluetech_scripts.skybluetech.common.misc.transmitter"
)

TransmitterType = transmitter_module.TransmitterType

# coding=utf-8

# TYPE_CHECKING
if 0:
    from ..liquid_pressurizer import LiquidPressurizer
# TYPE_CHECKING END


class PressureDriven(object):
    """
    被动加压机器基类。

    这类机器自身不主动运转, 需要由其正上方的加压泵驱动。加压泵在 OnTicking
    中检测到向下的抽取目标为本类实例时, 会每 tick 调用一次它的
    OnPressurizedTicking, 并把驱动它的加压泵作为参数传入。
    """

    def __init__(self, dim, x, y, z, block_entity_data):
        pass

    def OnPressurizedTicking(self, pump):
        # type: (LiquidPressurizer) -> float
        """由上方加压泵每 tick 调用一次, 子类覆写具体行为。

        Args:
            pump (LiquidPressurizer): 驱动本机器的加压泵

        Returns:
            float: 本 tick 实际泵送的流体量, 供加压泵判定是否计入工作/耗能周期
        """
        return 0.0

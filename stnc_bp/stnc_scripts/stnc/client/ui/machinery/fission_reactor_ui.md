# 裂变反应堆 UI 逻辑

## 冷却液显示 (coolant_display)
实现的功能：
- 显示 (裂变反应堆控制器中所存储的数据) 冷却液的体积 / 反应堆冷却液总容积。

## 裂变反应堆结构视图 (reactor_view)
实现的功能：
- 显示裂变反应堆俯视图下各(功能性柱体)的位置与状态。
- 对于以下方块构成的柱体：
    - 空气：
        - item_img: uv=(0, 0)
        - extra_item_renderer: 不显示
        - interact_button: 点击无反应
    - 燃料棒柱:
        - item_img: uv=(16, 0)
        - extra_item_renderer: 渲染对应位置的反应堆燃料棒输入口的燃料棒物品，如果没有燃料棒则不显示
        - interact_button: 点击后创建 SkybluePanelLib.DataTextScreen 作为信息板(下同)显示燃料棒信息，再点一次关闭信息板(下同)
    - 热冷却液柱：
        - item_img: uv=(32, 0)
        - extra_item_renderer: 渲染对应位置的反应堆冷却液输入口的冷却液液体ID对应的物品，如果没有冷却液液体则不显示
        - interact_button: 点击后创建信息板显示冷却液信息
    - 中子反射柱：
        - item_img: uv=(48, 0)
        - extra_item_renderer: 不显示
        - interact_button: 点击无反应
    - 热扩散柱：
        - item_img: uv=(64, 0)
        - extra_item_renderer: 不显示
        - interact_button: 点击无反应

代码说明：
- 网格内元素**一定要使用绑定 (@Binder.binding_collection / @Binder.binding)**来进行 UI 渲染。
- 对于不确定的绑定用法，可参照前置模组 type_completion\SkyblueTech_Mod\resource_pack\ui 下的实现。

## 数据显示板 (databoard)
实现的功能：
- 最高堆温：显示反应堆中最高堆温的燃料棒柱的堆温
- 冷却速率：冷却液消耗速率 (不是冷却液产物产出速率)
- 损坏程度：暂时保持为 0%
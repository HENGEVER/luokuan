"""Blender 起步场景：倒角、有变化的粗糙度、一盏主光、有内容的地面、机位、省时的渲染设置。
复制一份再改，把「主角」换成自己的模型。
运行：blender -b --factory-startup --python blender_start.py -- 输出.png [采样数]"""
import math
import sys

import bpy
from mathutils import Vector

# ---------- 参数 ----------
宽, 高, 比例 = 1080, 1440, 50          # 比例 50 是半尺寸，看布局够用；定稿改 100
焦距, 光圈 = 60, 4.0                   # 产品 50–85mm；场景单位不是米时，光圈按比例改
主光方向 = (-3.5, -2.5, 4.5)           # 全场只有这一个主光方向
品牌色要准 = False                     # True：颜色和色值一致；False：写实的明暗


def 材质(名, 色, 粗糙=.5, 金属=0., 变化=.12, 尺度=6.):
    """粗糙度带一点不均匀，东西才不像塑料片"""
    m = bpy.data.materials.new(名)
    m.use_nodes = True
    点, 线 = m.node_tree.nodes, m.node_tree.links
    体 = 点.get("Principled BSDF")
    体.inputs["Base Color"].default_value = (*色, 1)
    体.inputs["Metallic"].default_value = 金属
    噪, 映 = 点.new("ShaderNodeTexNoise"), 点.new("ShaderNodeMapRange")
    噪.inputs["Scale"].default_value = 尺度
    噪.inputs["Detail"].default_value = 8
    映.inputs["To Min"].default_value = max(.03, 粗糙 - 变化)
    映.inputs["To Max"].default_value = min(1, 粗糙 + 变化)
    线.new(噪.outputs[0], 映.inputs["Value"])
    线.new(映.outputs[0], 体.inputs["Roughness"])
    return m


def 倒角(物, 宽度=None):
    """所有看得见的硬边都要有；不给宽度就取最长边的 0.5%"""
    改 = 物.modifiers.new("倒角", "BEVEL")
    改.width = 宽度 or max(物.dimensions) * .005
    改.segments = 3
    改.limit_method = "ANGLE"
    改.harden_normals = True
    for 面 in 物.data.polygons:
        面.use_smooth = True


def 盒(名, 位, 尺, 材, 棱=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=位)
    物 = bpy.context.object
    物.name, 物.scale = 名, 尺
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    物.data.materials.append(材)
    倒角(物, 棱)
    return 物


def 面光(位, 看, 功率, 大小, 色=(1, 1, 1)):
    灯 = bpy.data.lights.new("面光", "AREA")
    灯.energy, 灯.size, 灯.color = 功率, 大小, 色
    物 = bpy.data.objects.new("面光", 灯)
    物.location = 位
    物.rotation_euler = (Vector(看) - Vector(位)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(物)


def 机位(位, 看):
    镜 = bpy.data.cameras.new("镜")
    镜.lens = 焦距
    镜.dof.use_dof = True
    镜.dof.aperture_fstop = 光圈
    镜.dof.focus_distance = (Vector(看) - Vector(位)).length
    物 = bpy.data.objects.new("镜", 镜)
    物.location = 位
    物.rotation_euler = (Vector(看) - Vector(位)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(物)
    bpy.context.scene.camera = 物


def 渲染设置(出, 采样):
    景 = bpy.context.scene
    渲 = 景.render
    可选 = {x.identifier for x in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    渲.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in 可选 else "BLENDER_EEVEE"
    渲.resolution_x, 渲.resolution_y, 渲.resolution_percentage = 宽, 高, 比例
    景.eevee.taa_render_samples = 采样
    景.eevee.use_raytracing = True
    景.view_settings.view_transform = "Standard" if 品牌色要准 else "AgX"
    渲.filepath = 出


def 主角():
    """换成自己的模型。这里只示范一个有结构的小盒子"""
    壳, 钢 = 材质("漆", (.05, .16, .22), .42), 材质("钢", (.62, .62, .60), .24, 1.)
    盒("机身", (0, 0, .5), (1.5, .9, .9), 壳)
    盒("上盖", (0, 0, .98), (1.56, .96, .07), 钢)
    for x in (-.68, .68):
        for y in (-.4, .4):
            bpy.ops.mesh.primitive_cylinder_add(radius=.035, depth=.03, location=(x, y, 1.025), vertices=32)
            bpy.context.object.data.materials.append(钢)
            倒角(bpy.context.object, .006)


def main():
    参 = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    bpy.ops.wm.read_factory_settings(use_empty=True)
    世 = bpy.data.worlds.new("天")
    bpy.context.scene.world = 世
    世.use_nodes = True
    底 = 世.node_tree.nodes.get("Background")
    底.inputs[0].default_value, 底.inputs[1].default_value = (.32, .40, .50, 1), .35      # 环境压暗，主光才有用
    地 = 材质("地面", (.23, .22, .20), .6, 变化=.22, 尺度=2.5)
    for i in range(-3, 4):                                                                   # 地面有接缝，才有尺度
        盒(f"地板{i}", (0, i * 1.2, -.05), (14, 1.192, .1), 地, .006)
    主角()
    面光(主光方向, (0, 0, .5), 950, 1.0, (1, .93, .84))
    面光((4, 1.5, 2.2), (0, 0, .6), 45, 3, (.75, .86, 1))
    机位((2.9, -4.4, 2.3), (0, 0, .5))
    渲染设置(参[0] if 参 else "//起步.png", int(参[1]) if len(参) > 1 else 32)
    bpy.ops.render.render(write_still=True)


main()

"""Takes flat pictures of the figure in the open file, with Blender's workbench: quick, without any
light to set up, and every colour as it was chosen. The painted shade does not show. It needs a screen, a virtual one will do."""
import math

import bpy
import numpy as np
from mathutils import Vector

from kit.output.paints import Painted
from kit.rig import record

FAR = 8.0
## Degrees around the figure from its front, toward its left hand.
VIEWS = {"front": 0, "half": 35, "left": 90, "back": 180, "backhalf": 145, "right": -90, "righthalf": -35}


class Camera:
    """Frames are RGBA rows from the top, 0 to 255."""

    def __init__(self, width, height, metres, middle=1.0, outline=True, shell=True):
        """[metres] is how much of the world fits into the height, [middle] the height above the
        floor in the middle of the picture. Without its [shell], what breaks off is left out."""
        self.rig, self.scene = record.rig(), bpy.context.scene
        shown, self.face = [each for each in (record.model(self.rig), shell and record.shell(self.rig)) if each], record.face(self.rig)
        if self.face: # its colours are painted on its points, so the body needs the same to be shown
            paint = Painted()
            shown = [*(paint.put_on(each) for each in shown), paint.put_on_face(self.face)]
            self.face = shown[-1]
        self.middle = middle
        data = bpy.data.cameras.new("preview")
        data.type, data.clip_end = "ORTHO", FAR * 2
        data.sensor_fit, data.ortho_scale = "VERTICAL", metres
        self.camera = bpy.data.objects.new("preview", data)
        self.scene.collection.objects.link(self.camera)
        self.scene.camera = self.camera
        render = self.scene.render
        render.engine, render.film_transparent = "BLENDER_WORKBENCH", True
        render.resolution_x, render.resolution_y, render.resolution_percentage = width, height, 100
        self.scene.view_settings.view_transform = "Standard"
        self.scene.display.render_aa = "8"
        look = self.scene.display.shading
        look.light, look.color_type, look.show_object_outline, look.show_shadows, look.show_cavity = "FLAT", "VERTEX" if self.face else "TEXTURE", outline, False, False
        look.object_outline_color = (0.10, 0.09, 0.16)
        for thing in bpy.data.objects:
            thing.hide_render = thing not in shown

    def light(self, on):
        """Shades by direction instead of showing plain colours."""
        look = self.scene.display.shading
        look.light = "STUDIO" if on else "FLAT"
        if on:
            look.studio_light = "outdoor.sl"

    def close_on(self, bone, metres):
        """[metres] of the world fit into the height, around the middle of a bone."""
        self.camera.data.ortho_scale = metres
        self.middle = (bone.head_local.z + bone.tail_local.z) / 2

    def take(self, degrees, up=0.0):
        """From a number of degrees around the figure, or one of VIEWS."""
        around, up = math.radians(VIEWS.get(degrees, degrees)), math.radians(up)
        way = Vector((math.sin(around) * math.cos(up), -math.cos(around) * math.cos(up), math.sin(up)))
        self.camera.location = Vector((0, 0, self.middle)) + way * FAR
        self.camera.rotation_euler = way.to_track_quat("Z", "Y").to_euler()
        bpy.ops.render.render()
        return self._pixels()

    def _pixels(self):
        # Blender cannot read a result directly, so it goes through a file.
        path = f"{bpy.app.tempdir}preview.png"
        bpy.data.images["Render Result"].save_render(path)
        image = bpy.data.images.load(path, check_existing=False)
        width, height = image.size
        rows = np.empty(width * height * 4, np.float32)
        image.pixels.foreach_get(rows)
        bpy.data.images.remove(image)
        return np.round(rows.reshape(height, width, 4)[::-1] * 255).astype(np.uint8)

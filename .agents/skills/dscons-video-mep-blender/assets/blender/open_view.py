"""Open a scene from build_scene.py in Blender's window, looking through the film camera with materials shown:

    blender renders/blender/l5-revit.blend -P open_view.py
Space plays the film, the timeline runs frames 1-1800 (30 per second).
"""
import bpy


def look_through_camera():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            space = area.spaces.active
            space.shading.type = 'MATERIAL'
            space.region_3d.view_perspective = 'CAMERA'
            space.overlay.show_overlays = False
    bpy.context.scene.frame_set(121)
    return None   # run once


bpy.app.timers.register(look_through_camera, first_interval=1.5)

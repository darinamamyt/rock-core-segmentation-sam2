import bpy
from addon_utils import enable
import math
import random
import time
import os

import bmesh
from mathutils import Vector


# import edit_material
edit_material = bpy.data.texts['edit_material.py'].as_module()


def compute_volume(obj):
    # Ensure we're working with evaluated data (applied modifiers)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    volume = 0.0
    origin = Vector((0.0, 0.0, 0.0))

    for face in bm.faces:
        verts = face.verts
        if len(verts) == 3:
            v1, v2, v3 = verts
            volume += (v1.co - origin).cross(v2.co - origin).dot(v3.co - origin) / 6.0

    bm.free()
    eval_obj.to_mesh_clear()
    return abs(volume)

def select_object(obj, activate: bool = False, deselect_all: bool = True):
    
    if deselect_all:
        bpy.ops.object.select_all(action='DESELECT')
    
    obj.select_set(True)
    
    if activate:
        bpy.context.view_layer.objects.active = obj
    
    return obj

def duplicate_object(obj, offset=(0.0, 0.0, -3.0), deep_copy=False):
    original = obj
    duplicate = original.copy()

    if deep_copy and original.data:
        duplicate.data = original.data.copy()

    duplicate.name = original.name + "_copy"
    duplicate.location = original.location + Vector(offset)
    
    bpy.context.collection.objects.link(duplicate)

    return duplicate

def generate_shards(cylinder, location, cylinder_length, cylinder_diameter):
    duplicate = duplicate_object(cylinder)
    duplicate.location = location
    
    
    duplicate.scale.z = cylinder_length
    duplicate.scale.x = duplicate.scale.y = cylinder_diameter
    
    edit_material.set_cylinder_obj_properties(duplicate)
    
    select_object(duplicate)
    
    
    # cell fracture
    #bpy.ops.object.add_fracture_cell_objects(recursion=0, source_noise=1)
    bpy.ops.object.add_fracture_cell_objects(recursion=1, source_noise=1, material_index=1, recursion_chance_select='RANDOM',use_debug_redraw=False)

    shards = bpy.context.selected_objects
    
    # sometimes some shards are missing
    toremove = [shard for shard in shards if random.random() < 0.04]
    shards = [shard for shard in shards if shard not in toremove]
    for shard in toremove:
         bpy.data.objects.remove(shard)
    
    for shard in shards:
        for prop_key, prop_val in duplicate.items():
            if prop_key.startswith('mat_'):
                shard[prop_key] = prop_val
                edit_material.set_shard_interior_properties(shard)

    bpy.data.objects.remove(duplicate)


    # shrink the shards a bit, so that the physics engine doesn't think they are colliding
    for shard in shards:
        shard.scale *= 0.95
        select_object(shard, True, True)
        #bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        
        #bpy.context.view_layer.objects.active = shard
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bpy.ops.object.origin_set(type='ORIGIN_CENTER_OF_VOLUME', center='MEDIAN')



    # set up physics
    density = 0.025

    for shard in shards:
        bpy.context.view_layer.objects.active = shard
        shard.select_set(True)

        # Add rigid body physics
        bpy.ops.rigidbody.object_add(type = 'ACTIVE')

        #print(shard.name, compute_volume(shard))
        shard.rigid_body.mass = density * compute_volume(shard)

        shard.rigid_body.friction = 0.9
        shard.rigid_body.restitution = 0.0
        
        shard.rigid_body.collision_shape = 'CONVEX_HULL'
        
        shard.rigid_body.use_margin = True
        shard.rigid_body.collision_margin = 0.04
        #shard.show_wire = True
        #shard.display_type = 'WIRE'
    
    return shards

def delete_all_shards():
    toremove = []
    for obj in bpy.data.objects:
        if 'Cylinder_copy' in obj.name or 'Cylinder2_copy' in obj.name:
            toremove.append(obj)
    
    for obj in toremove:
        bpy.data.objects.remove(obj)


def generate_plank(location, scale, rotation):
    # get cylinder
    plank = bpy.data.objects['Plank']
    
    
    duplicate = duplicate_object(plank)
    duplicate.location = location
    duplicate.rotation_euler[0] = rotation[0]
    duplicate.rotation_euler[1] = rotation[1]
    duplicate.rotation_euler[2] = rotation[2]
    
    duplicate.scale = scale
    duplicate.hide_render = False
    
    edit_material.set_plank_obj_properties(duplicate)
    
    # set up physics
    select_object(duplicate, True, True)
    
    #bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    #bpy.ops.object.origin_set(type='ORIGIN_CENTER_OF_VOLUME', center='MEDIAN')


    # Add rigid body physics
    bpy.ops.rigidbody.object_add(type = 'PASSIVE')

    duplicate.rigid_body.friction = 0.5
    duplicate.rigid_body.restitution = 0.0
    
    duplicate.rigid_body.collision_shape = 'CONVEX_HULL'
    
    duplicate.rigid_body.use_margin = True
    duplicate.rigid_body.collision_margin = 0.04

def delete_all_planks():
    toremove = []
    for obj in bpy.data.objects:
        if 'Plank_copy' in obj.name:
            toremove.append(obj)
    
    for obj in toremove:
        bpy.data.objects.remove(obj)
    


def generate_image(id, image_slot, segmentation_slot):
    bpy.context.scene.frame_set(0)
    
    # make sure cell fracture is enabled
    enable("object_fracture_cell")

    camera = bpy.data.objects['Camera']
    camera.rotation_euler = (random.uniform(-0.03,0.03),random.uniform(-0.03,0.03),random.uniform(-0.03,0.03))

    '''
    sun = bpy.data.objects['Sun']
    sun.rotation_euler = (random.uniform(-math.pi/5, math.pi/5),0,random.uniform(0, 2*math.pi))
    sun.data.color = (random.uniform(0.75, 1),random.uniform(0.75, 1),random.uniform(0.75, 1))
    sun.data.energy = random.uniform(3,10)
    '''
    
    light = bpy.data.objects['Light']
    light.location = (random.uniform(-100,100),random.uniform(-100,100),random.uniform(40,200))
    light.data.color = (random.uniform(0.6, 1),random.uniform(0.6, 1),random.uniform(0.6, 1))
    light.data.energy = random.uniform(4,12) * 1e6
    
    
    # randomize the materials
    rock_material = bpy.data.materials['rock_material']
    edit_material.swap_material_images(rock_material, 'E:\\linregproj\\blender\\textures\\rocks')
    
    rock_interior_material = bpy.data.materials['rock_interior_material']
    edit_material.copy_material_images(rock_material, rock_interior_material)
    
    
    rock_material2 = bpy.data.materials['rock_material2']
    edit_material.swap_material_images(rock_material2, 'E:\\linregproj\\blender\\textures\\rocks')
    
    rock_interior_material2 = bpy.data.materials['rock_interior_material2']
    edit_material.copy_material_images(rock_material2, rock_interior_material2)
    

    plank_material = bpy.data.materials['plank_material']
    edit_material.swap_material_images(plank_material, 'E:\\linregproj\\blender\\textures\\wood')
    
    
    ground_material = bpy.data.materials['ground_material']
    edit_material.swap_material_images(ground_material, 'E:\\linregproj\\blender\\textures\\dirt')
    
    
    ground = bpy.data.objects['Ground']
    edit_material.set_ground_obj_properties(ground)
    
    
    delete_all_shards()
    delete_all_planks()


    num_rows = random.randrange(3,6)
    cylinder_length = random.uniform(80,120)
    cylinder_diameter = random.uniform(7,10)
    plank_thickness = random.uniform(1.5,2.5)
    padding = (random.uniform(0.5,1.5),random.uniform(0.5,1.5),random.uniform(0.5,1.5))
    box_width = cylinder_length + (plank_thickness + padding[0]) * 2
    box_height = num_rows * (cylinder_diameter + 2 * padding[1]) + (num_rows + 1) * plank_thickness
    plank_depth = cylinder_diameter * 1.1

    cylinder = bpy.data.objects['Cylinder']

    generate_plank(( (cylinder_length/2 + padding[0] + plank_thickness/2),box_height/2,plank_depth/2), (box_height, plank_thickness, plank_depth), (0,0,math.pi/2))
    generate_plank((-(cylinder_length/2 + padding[0] + plank_thickness/2),box_height/2,plank_depth/2), (box_height, plank_thickness, plank_depth), (0,0,math.pi/2))
    generate_plank((0,box_height/2,-plank_thickness/2), (box_width, box_height, plank_thickness), (0,0,0))

    for i in range(0, num_rows+1):
        generate_plank(( 0,i*(plank_thickness + 2*padding[1] + cylinder_diameter) + plank_thickness/2,plank_depth/2), (box_width - 2*plank_thickness, plank_thickness, plank_depth), (0,0,0))
    

    shard_pass_index = 100

    print('generating shards')
    for i in range(1, num_rows+1):
        # switch to a cylinder with a different material
        if random.random() < 0.3:
            cylinder = bpy.data.objects['Cylinder2']
            
        shards = generate_shards(cylinder, (0,i*(plank_thickness + 2*padding[1] + cylinder_diameter) - (cylinder_diameter)/2 - padding[1],cylinder_diameter/2 + padding[2]), cylinder_length, cylinder_diameter)
    
    
        # set pass indices for segmentation masks
        for shard in shards:
            shard.pass_index = shard_pass_index
            shard_pass_index += 100
    
    
    # run physics simulation
    print('simulating physics')
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 50

    scene.rigidbody_world.substeps_per_frame = 50
    scene.rigidbody_world.solver_iterations = 10

    # Set to first frame
    scene.frame_set(scene.frame_start)

    # Set up cache range
    scene.rigidbody_world.point_cache.frame_start = scene.frame_start
    scene.rigidbody_world.point_cache.frame_end = scene.frame_end



    # Bake simulation
    bpy.ops.ptcache.free_bake_all()
    bpy.ops.ptcache.bake_all(bake=True)
    
    # Jump to end frame
    scene.frame_set(scene.frame_end)
    
    
     
    #time.sleep(5)
    

    # render
    print('rendering')
    scene = bpy.context.scene
    image_slot.path = f'Image_{id}_'
    segmentation_slot.path = f'segmentation_{id}_'

    bpy.ops.render.render(write_still=True)
    
    
    image_slot.path = 'Image'
    segmentation_slot.path = 'segmentation'



file_node = bpy.context.scene.node_tree.nodes['File Output']
image_slot = file_node.file_slots['Image']
segmentation_slot = file_node.file_slots['segmentation']

id_offset = len(os.listdir('E:\\linregproj\\blender\\render_output'))

for i in range(20000):
    generate_image(i + id_offset, image_slot, segmentation_slot)


import bpy
import os
import random
import math

def swap_material_images(material: bpy.types.Material, texture_root: str):
    """
    Replaces images in labeled Image Texture nodes of a material using textures
    from a randomly chosen subfolder in the given root directory.

    Labels must be one of:
        "Base Color", "Normal", "Roughness", "Metallic", "Displacement"

    Args:
        material: The material to update.
        texture_root: Root folder containing subfolders with texture sets.
    """
    if not material.use_nodes:
        raise ValueError(f"Material '{material.name}' does not use nodes.")

    # Define mapping from labels to keywords to search for in filenames
    label_to_keywords = {
        "Base Color": ["basecolor", "base_color", "albedo", "diffuse", "color", 'diff'],
        "Normal": ["normal", "nrm", "norm", 'nor_gl'],
        "Roughness": ["roughness", "rough"],
        "Metallic": ["metallic", "metal", "mtl"],
        "Displacement": ["displacement", "height", "disp", "bump"],
    }

    # List subfolders and pick one at random
    subfolders = [f.path for f in os.scandir(texture_root) if f.is_dir()]
    if not subfolders:
        raise ValueError("No subfolders found in given texture root.")

    selected_dir = random.choice(subfolders)
    print(f"Selected texture set: {selected_dir}")

    # Gather all image files in selected folder
    image_files = [f for f in os.listdir(selected_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.tga', '.tif'))]

    nodes = material.node_tree.nodes
    for node in nodes:
        if node.type == 'TEX_IMAGE' and node.label:
            label = node.label.strip()
            keywords = label_to_keywords.get(label)

            if not keywords:
                print(f"Label '{label}' not mapped. Skipping node '{node.name}'")
                continue

            # Try to find matching file
            matched_file = next((f for f in image_files if any(k in f.lower() for k in keywords)), None)

            if matched_file:
                image_path = os.path.join(selected_dir, matched_file)
                image = bpy.data.images.load(image_path, check_existing=True)
                node.image = image
                print(f"Assigned '{matched_file}' to node labeled '{label}'")
            else:
                print(f"No image found for label '{label}' in '{selected_dir}'")

def copy_material_images(source_mat: bpy.types.Material, target_mat: bpy.types.Material):
    """
    Copy image assignments from source material to target material.
    Matches image texture nodes by their label (or name if label is missing).
    """
    if not (source_mat.use_nodes and target_mat.use_nodes):
        raise ValueError("Both materials must use nodes.")

    src_nodes = { (n.label or n.name): n for n in source_mat.node_tree.nodes if n.type == 'TEX_IMAGE' }
    tgt_nodes = { (n.label or n.name): n for n in target_mat.node_tree.nodes if n.type == 'TEX_IMAGE' }

    matched = 0
    for key, src_node in src_nodes.items():
        tgt_node = tgt_nodes.get(key)
        if tgt_node:
            tgt_node.image = src_node.image
            matched += 1

    print(f"Copied {matched} image assignments from '{source_mat.name}' to '{target_mat.name}'")

def set_cylinder_obj_properties(obj):
    obj['mat_uv_location'] = (random.random(), random.random(), random.random())
    obj['mat_uv_rotation'] = (random.random(), 0.0, random.random())
    obj['mat_length'] = obj.scale.z
    obj['mat_diameter'] = obj.scale.x

def set_shard_interior_properties(obj):
    obj['mat_interior_color_multiplier'] = random.uniform(0.15,1.0)
    obj['mat_interior_roughness_offset'] = random.uniform(0.0,0.3)

def set_plank_obj_properties(obj):
    obj['mat_uv_location'] = (random.random(), random.random(), random.random())
    obj['mat_scale'] = obj.scale

def set_ground_obj_properties(obj):
    obj['mat_uv_location'] = (random.random(), random.random(), random.random())
    obj['mat_uv_rotation'] = random.uniform(0, 2 * math.pi)
    obj['mat_uv_scale'] = random.uniform(0.7, 2.5)

material = bpy.data.materials['rock_material']

#swap_material_images(material, 'E:\\linregproj\\blender\\textures\\rocks')
# NOTE: paths were sanitized for public GitHub release. Configure local paths before running.
from slimgui import imgui
from OpenGL.GL import *
from PIL import Image
import numpy as np
import sys
import imgui_window
import pdb
import os
import random
from scipy import ndimage
import time

#import my_sam2
import mask_loader as ml


# def load_texture(path):
#     image = Image.open(path).convert("RGB")
#     image = image.resize((1024,int(1024 * image.height/image.width)), Image.BILINEAR)
#     image_data = np.array(image)

#     texture_id = glGenTextures(1)
#     glBindTexture(GL_TEXTURE_2D, texture_id)

#     glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
#     glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

#     glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, image.width, image.height,
#                  0, GL_RGB, GL_UNSIGNED_BYTE, image_data)

#     glBindTexture(GL_TEXTURE_2D, 0)
#     return texture_id, image_data

def allocate_image_texture(w, h):
    texture_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, w, h, 0, GL_RGB, GL_UNSIGNED_BYTE, None)
    glBindTexture(GL_TEXTURE_2D, 0)
    return texture_id

def allocate_mask_texture(w, h):
    texture_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    glBindTexture(GL_TEXTURE_2D, 0)
    return texture_id

def update_image_texture(texture_id, image_array):
    h, w, _ = image_array.shape

    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, w, h, GL_RGB, GL_UNSIGNED_BYTE, image_array)
    glBindTexture(GL_TEXTURE_2D, 0)

def clear_image_texture(texture_id, w, h):
    image_array = np.zeros((h,w,3))

    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, w, h, GL_RGB, GL_UNSIGNED_BYTE, image_array)
    glBindTexture(GL_TEXTURE_2D, 0)

def update_mask_texture(texture_id, mask_array):
    h, w = mask_array.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[mask_array] = [255, 0, 0, 128]  # Red overlay, semi-transparent

    glBindTexture(GL_TEXTURE_2D, texture_id)
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE, rgba)
    glBindTexture(GL_TEXTURE_2D, 0)



def unload_texture(texture_id):
    glDeleteTextures([texture_id])



class MaskTexture:
    def __init__(self, w, h):
        self.texture_ids = [allocate_mask_texture(w, h) for _ in range(300)]
        self.masks = []
        self.rgbas = [np.zeros((h, w, 4), dtype=np.uint8) for _ in range(300)]
        self.highlighted_mask = None
        self.size = (w,h)

    def unload(self):
        for texture_id in self.texture_ids:
            unload_texture(texture_id)

    def set_masks(self, masks):
        self.highlighted_mask = None
        masks = masks[:min(len(self.texture_ids), len(masks))]

        self.masks = []

        for i in range(len(masks)):
            left, top, w, h = 0, 0, self.size[0], self.size[1]

            if 'crop_box' in masks[i]:
                left, top, w, h = np.array(masks[i]['crop_box']).astype(int)
            mask_copy = masks[i].copy()
            mask_copy['segmentation'] = np.zeros((self.size[1],self.size[0])).astype(bool)
            mask_copy['segmentation'][top:top+h, left:left+w] = masks[i]['segmentation']
            mask_copy['crop_box'] = (0,0,self.size[0],self.size[1])
            self.masks.append(mask_copy)


        t1 = time.time()

        for i in range(len(self.masks)):
            if 'enabled' not in self.masks[i]:
                self.masks[i]['enabled'] = True
            if 'edit_time' not in self.masks[i]:
                self.masks[i]['edit_time'] = 0
            self.blit_mask(i)

        for i in range(len(self.masks), len(self.texture_ids)):
            self.clear_texture(i)

        print(time.time() - t1)

    def blit_mask(self, mask_i):
        if mask_i < 0 or mask_i >= len(self.texture_ids):
            print('Warning: mask_i out range:', mask_i)
            return

        mask = self.masks[mask_i]


        texture_id = self.texture_ids[mask_i]
        rgba = self.rgbas[mask_i]
        rgba *= 0

        if mask['enabled']:
            bool_mask = mask['segmentation']
            rgba[bool_mask] = MaskTexture.get_mask_color(mask_i)
            if mask_i  == self.highlighted_mask:
                outline = MaskTexture.outline_from_mask(bool_mask)
                rgba[outline] = [250,250,250,250]


        glBindTexture(GL_TEXTURE_2D, texture_id)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, rgba.shape[1], rgba.shape[0], GL_RGBA, GL_UNSIGNED_BYTE, rgba)
        glBindTexture(GL_TEXTURE_2D, 0)

    def clear_texture(self, texture_i):
        texture_id = self.texture_ids[texture_i]
        rgba = self.rgbas[texture_i]
        rgba *= 0

        glBindTexture(GL_TEXTURE_2D, texture_id)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, rgba.shape[1], rgba.shape[0], GL_RGBA, GL_UNSIGNED_BYTE, rgba)
        glBindTexture(GL_TEXTURE_2D, 0)


    def highlight_mask(self, mask_i):
        if self.highlighted_mask != mask_i:
            prev_highlighted = self.highlighted_mask
            self.highlighted_mask = mask_i

            if prev_highlighted is not None:
                self.blit_mask(prev_highlighted)
            if mask_i is not None:
                self.blit_mask(mask_i)

    def outline_from_mask(mask: np.ndarray) -> np.ndarray:
        eroded = ndimage.binary_erosion(mask)
        outline = mask & ~eroded
        return outline

    def get_mask_color(mask_i):
        random.seed(mask_i)
        return [random.randint(0,220), random.randint(0,220), random.randint(0,220), 128]

    def find_mask_at_pos(self, pos, search_disabled=False):
        pos = pos.astype(int)
        if 0 <= pos[0] < self.size[0] and 0 <= pos[1] < self.size[1]:
            latest_mask_i = None
            for mask_i, mask in enumerate(self.masks):
                if mask['enabled'] != search_disabled and mask['segmentation'][pos[1], pos[0]]:
                    if latest_mask_i == None or self.masks[latest_mask_i]['edit_time'] < mask['edit_time']:
                        latest_mask_i = mask_i
            return latest_mask_i

    def find_mask_in_circle(self, pos, radius=10, search_disabled=False):
        """
        Find the first mask that intersects a circle around pos.

        Args:
            pos: (x, y) coordinate in image space
            radius: search radius in pixels
            search_disabled: whether to match disabled masks instead of enabled ones

        Returns:
            mask index or None
        """
        x0, y0 = int(pos[0]), int(pos[1])
        w, h = self.size

        # Bounding box of the circle
        xmin = max(x0 - radius, 0)
        xmax = min(x0 + radius + 1, w)
        ymin = max(y0 - radius, 0)
        ymax = min(y0 + radius + 1, h)

        if xmax <= xmin or ymax <= ymin:
            return None

        yy, xx = np.ogrid[ymin:ymax, xmin:xmax]
        dist2 = (xx - x0) ** 2 + (yy - y0) ** 2
        circle_mask = dist2 <= radius ** 2

        for mask_i, mask in enumerate(self.masks):
            if mask['enabled'] != search_disabled:
                seg_patch = mask['segmentation'][ymin:ymax, xmin:xmax]
                if np.any(seg_patch & circle_mask):
                    return mask_i

        return None


    def draw(self, pos):
        imgui.set_cursor_pos(pos)
        for mask_i in range(len(self.texture_ids)):
            if mask_i != self.highlighted_mask:
                imgui.set_cursor_pos(pos)
                imgui.image(self.texture_ids[mask_i], self.size)

        if self.highlighted_mask is not None:
            imgui.set_cursor_pos(pos)
            imgui.image(self.texture_ids[self.highlighted_mask], self.size)

    def set_mask_enabled(self, mask_i, enabled):
        self.masks[mask_i]['enabled'] = enabled
        self.masks[mask_i]['edit_time'] = time.time()
        self.blit_mask(mask_i)

    def add_mask(self):
        mask = {}
        mask['segmentation'] = np.zeros((self.size[1],self.size[0])).astype(bool)
        mask['enabled'] = True
        mask['edit_time'] = time.time()
        self.masks.append(mask)

        return len(self.masks) - 1

    def mask_set_box(self, mask_i, box):
        xmin,ymin,xmax,ymax = box
        mask = self.masks[mask_i]['segmentation']

        h, w = mask.shape
        # Bounding box for the brush
        xmin = max(0, xmin)
        ymin = max(0, ymin)
        xmax = min(w-1, xmax)
        ymax = min(h-1, ymax)

        if xmax <= xmin or ymax <= ymin:
            return

        mask[:] = False
        mask[ymin:ymax, xmin:xmax] = True

        self.blit_mask(mask_i)


    def brush_mask(self, mask_i, pos, val: bool, radius: int = 10):
        mask = self.masks[mask_i]['segmentation']
        h, w = mask.shape

        x0, y0 = pos = int(pos[0]), int(pos[1])

        # Bounding box for the brush
        xmin = max(x0 - radius, 0)
        xmax = min(x0 + radius + 1, w)
        ymin = max(y0 - radius, 0)
        ymax = min(y0 + radius + 1, h)

        if xmax <= xmin or ymax <= ymin:
            return

        # Create a grid of coordinates in the local patch
        yy, xx = np.ogrid[ymin:ymax, xmin:xmax]

        # Compute distance squared from center
        dist2 = (xx - x0)**2 + (yy - y0)**2
        mask_area = dist2 <= radius**2

        # Apply the brush
        mask[ymin:ymax, xmin:xmax][mask_area] = val

        self.blit_mask(mask_i)

    def get_enabled_masks(self):
        return [mask for mask in self.masks if mask['enabled']]

def main():

    window = imgui_window.ImguiWindow(
        title="Label tool",
        font_sizes=range(24, 32),
        close_on_esc=False,
        request_opengl_core_profile=True,
    )

    io = imgui.get_io()
    io.config_flags &= ~imgui.ConfigFlags.NAV_ENABLE_KEYBOARD


    MODE_SELECT = 'select'
    MODE_EDIT = 'edit'
    mode = MODE_SELECT



    #mask_loader = ml.MaskLoader('C:\\Users\\germa\\Downloads\\GTT-9_D')
    #mask_loader = ml.MaskLoader('data/private/example_real_dataset')
    mask_loader = ml.MaskLoader('data/private/drillcore')
    image_loaded = False
    masks_loaded = False

    image_pos = np.array((100,100))
    image_size = np.array((1024, 694))
    image_texture_id = allocate_image_texture(image_size[0], image_size[1])
    mask_texture = MaskTexture(image_size[0], image_size[1])


    #TOOL_SELECT = 'select'
    TOOL_DELETE = 'delete'
    TOOL_ERASE = 'erase'
    TOOL_BRUSH = 'brush'
    TOOL_RESTORE = 'restore'
    TOOL_BOX = 'box'


    def tool_delete_callback(mouse_pos):
        nonlocal mode
        mode = MODE_SELECT


        if imgui.is_mouse_down(imgui.MouseButton.LEFT):
            mask_i = mask_texture.find_mask_in_circle(mouse_pos, radius=tool_radii[tool_radius_i], search_disabled=False)
            if mask_i != None:
                mask_texture.set_mask_enabled(mask_i, False)

    def tool_restore_callback(mouse_pos):
        nonlocal mode
        mode = MODE_SELECT


        if imgui.is_mouse_clicked(imgui.MouseButton.LEFT):
            mask_i = mask_texture.find_mask_at_pos(mouse_pos, search_disabled=True)
            if mask_i != None:
                mask_texture.set_mask_enabled(mask_i, True)

    def tool_brush_callback(mouse_pos):
        nonlocal mode

        if mode == MODE_SELECT:
            if imgui.is_mouse_clicked(imgui.MouseButton.LEFT):
                if highlighted_mask_i == None:
                    mask_i = mask_texture.add_mask()
                    mask_texture.highlight_mask(mask_i)

                #if highlighted_mask_i != None:
                mode = MODE_EDIT

        if mode == MODE_EDIT and imgui.is_mouse_down(imgui.MouseButton.LEFT):
            mask_texture.brush_mask(mask_texture.highlighted_mask, mouse_pos, val=True, radius=tool_radii[tool_radius_i])

    def tool_erase_callback(mouse_pos):
        nonlocal mode

        if mode == MODE_SELECT:
            if imgui.is_mouse_clicked(imgui.MouseButton.LEFT) and highlighted_mask_i != None:
                mode = MODE_EDIT

        if mode == MODE_EDIT and imgui.is_mouse_down(imgui.MouseButton.LEFT):
            mask_texture.brush_mask(mask_texture.highlighted_mask, mouse_pos, val=False, radius=tool_radii[tool_radius_i])

    box = None
    box_mask_i = None
    def tool_box_callback(mouse_pos):
        nonlocal mode, box, box_mask_i
        mode = MODE_SELECT

        mouse_pos = mouse_pos.astype(int)

        if imgui.is_mouse_released(imgui.MouseButton.LEFT):
            box = None
            box_mask_i = None

        if box is None and imgui.is_mouse_clicked(imgui.MouseButton.LEFT):
            box = [mouse_pos[0], mouse_pos[1], mouse_pos[0], mouse_pos[1]]
            box_mask_i = mask_texture.add_mask()
            mask_texture.highlight_mask(box_mask_i)
            print('click')


        if box is not None and imgui.is_mouse_down(imgui.MouseButton.LEFT):
            box[2:4] = mouse_pos
            mask_texture.mask_set_box(box_mask_i, box)
            mask_texture.highlight_mask(box_mask_i)
            print('drag')


    tools = [TOOL_DELETE, TOOL_BRUSH, TOOL_ERASE, TOOL_RESTORE, TOOL_BOX]
    tool = TOOL_DELETE

    tool_radii = [1,10,30,90]
    tool_radius_i = 0

    change_index = 0

    while not window.should_close():
        window.begin_frame()
        imgui.set_next_window_pos((0, 0))
        imgui.set_next_window_size(window.get_size())
        imgui.push_style_var(imgui.StyleVar.WINDOW_PADDING, (0, 0))

        imgui.begin(
            "Main",
            flags=imgui.WindowFlags.NO_TITLE_BAR |
                imgui.WindowFlags.NO_RESIZE |
                imgui.WindowFlags.NO_MOVE |
                imgui.WindowFlags.NO_SCROLLBAR |
                imgui.WindowFlags.NO_COLLAPSE
        )

        imgui.text(str(mask_loader.images_dir[mask_loader.current_index]))

        index_changed, change_index = imgui.slider_int(
            'image_i',
            change_index,
            0, len(mask_loader.images_dir)-1)

        image = mask_loader.get_image()
        if not image_loaded and image is not None:
            update_image_texture(image_texture_id, image)
            image_loaded = True

        masks = mask_loader.get_masks()
        if not masks_loaded and masks is not None:
            mask_texture.set_masks(masks)
            masks_loaded = True

        if image_loaded:
            imgui.set_cursor_pos(image_pos)
            imgui.image(image_texture_id, image_size)

            if masks_loaded:
                mask_texture.draw(image_pos)



        if imgui.is_key_pressed(imgui.Key.KEY_TAB):
            if mode == MODE_SELECT:
                mode = MODE_EDIT
                mask_texture.highlight_mask(None)
            else:
                mode = MODE_SELECT

        for i, name in enumerate(tools):
            if imgui.radio_button(name, tool == name) or imgui.is_key_pressed(int(imgui.Key.KEY_1) + i):
                tool = name
            if i < len(tools) - 1:
                imgui.same_line()

        if imgui.is_mouse_clicked(imgui.MouseButton.RIGHT):
            tool_radius_i = (tool_radius_i + 1) % len(tool_radii)


        mouse_pos = np.array(imgui.get_mouse_pos())
        mouse_pos -= image_pos

        if mode == MODE_SELECT:
            highlighted_mask_i = mask_texture.find_mask_at_pos(mouse_pos)
            mask_texture.highlight_mask(highlighted_mask_i)

                #if imgui.is_mouse_clicked(imgui.MouseButton.LEFT):
                #    mask_texture.select_mask(mask_i)

        draw_list = imgui.get_window_draw_list()

        if tool in [TOOL_DELETE, TOOL_BRUSH, TOOL_ERASE]:
            draw_list.add_circle(imgui.get_mouse_pos(), tool_radii[tool_radius_i], imgui.color_convert_float4_to_u32((1, 1, 0.7, 1)))
        if mode == MODE_EDIT:
            draw_list.add_rect(image_pos, image_pos+image_size, imgui.color_convert_float4_to_u32((1, 1, 0.7, 1)), thickness=10)

        if tool == TOOL_DELETE:
            tool_delete_callback(mouse_pos)
        if tool == TOOL_RESTORE:
            tool_restore_callback(mouse_pos)


        if tool == TOOL_BRUSH:
            tool_brush_callback(mouse_pos)
        if tool == TOOL_ERASE:
            tool_erase_callback(mouse_pos)


        if tool == TOOL_BOX:
            tool_box_callback(mouse_pos)


        go_next = imgui.button('Next') or imgui.is_key_pressed(imgui.Key.KEY_RIGHT_ARROW) or imgui.is_key_pressed(imgui.Key.KEY_SPACE)
        imgui.same_line()
        go_prev = imgui.button('Prev') or imgui.is_key_pressed(imgui.Key.KEY_LEFT_ARROW)

        if go_prev or go_next or change_index != mask_loader.current_index:
            if masks_loaded:
                imgui.text(mask_loader.save(mask_loader.current_index, mask_texture.get_enabled_masks(), True))
            mask_texture.set_masks([])
            clear_image_texture(image_texture_id, image_size[0], image_size[1])

            mode = MODE_SELECT

            if go_next:
                mask_loader.next()
                change_index = mask_loader.current_index
            elif go_prev:
                mask_loader.prev()
                change_index = mask_loader.current_index
            elif change_index != mask_loader.current_index:
                mask_loader.current_index = change_index
            image_loaded = False
            masks_loaded = False
            masks_loaded = False


        imgui.end()


        imgui.pop_style_var()
        window.end_frame()

    mask_loader.stop()

    mask_texture.unload()
    unload_texture(image_texture_id)
    window.close()


if __name__ == "__main__":
    main()

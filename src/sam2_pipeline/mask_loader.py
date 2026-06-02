import os
import threading
import time
import numpy as np
from PIL import Image
import pickle
from pathlib import Path

from pycocotools import mask as mask_utils

def encode_mask_rle(mask: np.ndarray) -> dict:
    return mask_utils.encode(np.asfortranarray(mask.astype(np.uint8)))

def decode_mask_rle(rle: dict) -> np.ndarray:
    return mask_utils.decode(rle).astype(bool)


my_sam2 = None
# Dummy stub to simulate your mask generator
def generate_masks(image: np.ndarray):
    global my_sam2
    if my_sam2 == None:
        import my_sam2
    #time.sleep(0.2)  # Simulate some work
    #return [{"segmentation": np.zeros(image.shape[:2], dtype=bool)}]
    return my_sam2.generate_masks(image)


def generate_masks_cached(image: np.ndarray, image_path: str, filter_edited=True, overwrite_cache=False):
    print('loading', image_path)
    masks_cache_path = os.path.splitext(image_path)[0] + '.pkl'

    if os.path.exists(masks_cache_path) and not overwrite_cache:
        with open(masks_cache_path, 'rb') as f:
            masks_cache = pickle.load(f)

        if masks_cache.get('edited') and filter_edited:
            return None

        for mask in masks_cache['masks']:
            mask['segmentation'] = decode_mask_rle(mask['segmentation'])

        return masks_cache['masks']

    return
    # Cache doesn't exist — generate masks and store
    masks_cache = {
        'edited': False,
        'masks': generate_masks(image)
    }


    for mask in masks_cache['masks']:
        mask['segmentation'] = encode_mask_rle(mask['segmentation'])

    with open(masks_cache_path, 'wb') as f:
        pickle.dump(masks_cache, f)

    for mask in masks_cache['masks']:
        mask['segmentation'] = decode_mask_rle(mask['segmentation'])

    return masks_cache['masks']


class MaskLoader:
    def __init__(self, images_dir, preload_radius=5):
        #self.images_dir = [file.path for file in os.scandir(images_dir) if file.name.endswith('.jpg')]
        root = Path(images_dir)
        extensions={'.jpg','.jpeg'}
        self.images_dir = sorted([p for p in root.rglob('*') if p.suffix.lower() in extensions])

        self.images = {}      # index -> np.ndarray
        self.masks = {}       # index -> list of objects
        self.lock = threading.Lock()
        self.current_index = 0
        self.preload_radius = preload_radius
        self.stop_event = threading.Event()

        self._thread = threading.Thread(target=self._background_loader, daemon=True)
        self._thread.start()

    def next(self):
        with self.lock:
            if self.current_index + 1 < len(self.images_dir):
                self.current_index = self.current_index + 1
                self._evict_outside_window(self.current_index)
                return True
            return False

    def prev(self):
        with self.lock:
            if self.current_index - 1 >= 0:
                self.current_index = self.current_index - 1
                self._evict_outside_window(self.current_index)
                return True
            return False

    def save(self, i, masks, edited=True):


        with self.lock:
            self.masks[i] = masks

        image_path = self.images_dir[i]
        masks_cache_path = os.path.splitext(image_path)[0] + '.pkl'

        masks_cache = {
            'edited': edited,
            'masks': masks
        }


        for mask in masks_cache['masks']:
            mask['segmentation'] = encode_mask_rle(mask['segmentation'])


        with open(masks_cache_path, 'wb') as f:
            pickle.dump(masks_cache, f)


            for mask in masks_cache['masks']:
                mask['segmentation'] = decode_mask_rle(mask['segmentation'])

            return masks_cache_path + ' saved'


        return 'Error: something went wrong ' + masks_cache_path


    def get_image(self):
        with self.lock:
            return self.images.get(self.current_index)

    def get_masks(self):
        with self.lock:
            return self.masks.get(self.current_index)

    def _evict_outside_window(self, center_index):
        keys_to_delete = [
            i for i in self.images
            if abs(i - center_index) > self.preload_radius
        ]
        for i in keys_to_delete:
            print(self.images_dir[i],'evicted')
            del self.images[i]
            self.masks.pop(i, None)

    def _load_image(self, index):
        if 0 <= index < len(self.images_dir):
            path = self.images_dir[index]
            image = Image.open(path).convert("RGB")
            image = image.resize((1024,int(1024 * image.height/image.width)), Image.BILINEAR)
            return np.array(image)
        return None

    def _background_loader(self):
        while not self.stop_event.is_set() and self.preload_radius >= 0:
            with self.lock:
                target_indices = [
                    i for i in range(
                        max(0, self.current_index - self.preload_radius),
                        min(len(self.images_dir), self.current_index + self.preload_radius + 1)
                    )
                    if i not in self.images
                ]

            for i in target_indices:
                img = self._load_image(i)
                if img is not None:
                    with self.lock:
                        self.images[i] = img
                # mask generation (outside lock)
                masks = generate_masks_cached(img, self.images_dir[i], filter_edited=False)
                with self.lock:
                    self.masks[i] = masks

            time.sleep(0.01)  # Avoid spinning too tightly

    def stop(self):
        self.stop_event.set()
        self._thread.join()

    def generate_and_cache_all_masks(self):
        for i, image_path in enumerate(self.images_dir):
            img = self._load_image(i)
            masks = generate_masks_cached(img, image_path, overwrite_cache=True)
            del masks
            print(f'{i}/{len(self.images_dir)}: {image_path}')



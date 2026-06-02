# Rock Core Image Segmentation with SAM2 and Synthetic Data

This repository contains a computer vision pipeline for segmenting drill-core / rock-core images using **SAM2**, synthetic data generated in **Blender**, and an interactive mask-editing tool.

> **Privacy note:** The original real drill-core images are private and are **not included** in this repository. The repo contains code, notebooks with outputs stripped, environment files, and synthetic-data generation tools only.

## Project overview

The project explored a synthetic-to-real workflow for geological image segmentation:

1. Generate synthetic rock-core box scenes in Blender.
2. Render RGB images and segmentation masks.
3. Convert masks into annotation formats suitable for model training/evaluation.
4. Use SAM2 automatic mask generation and interactive prompt-based prediction.
5. Cache, inspect, and manually edit predicted masks with a lightweight OpenGL/ImGui labeling tool.

## Repository structure

```text
rock-core-segmentation-sam2/
├── README.md
├── requirements.txt
├── environment/
│   └── sam2_label_env.yml
├── blender/
│   └── synthetic_dataset_generator.blend
│   └── synthetic_dataset_generation.svg
│   └── synthetic_dataset.svg
│   └── synthetic_dataset_segmented.svg
├── notebooks/
│   ├── 01_sam2_finetuning_experiments.ipynb
│   └── 02_load_synthetic_dataset.ipynb
├── src/
│   ├── sam2_pipeline/
│   │   ├── sam2_inference.py
│   │   ├── mask_loader.py
│   │   ├── mask_to_polygons.py
│   │   ├── label_tool.py
│   │   ├── imgui_window.py
│   │   └── generate_and_cache_all_masks.py
│   └── synthetic_generation/
│       ├── generate_synthetic_dataset.py
│       ├── generate_single_rock_step_by_step.py
│       └── edit_material.py
├── data/
│   └── sample/
├── figures/
│   ├── sample_predictions/
│   └── failure_cases/
├── results/
│   └── metrics_template.csv
│   └──drillcore_segmentation_intermediate_slides.pdf
└── docs/
    ├── project_notes.md
    └── privacy_and_data.md
```

## Main components

### Synthetic data generation

The Blender pipeline creates randomized rock-core box scenes using fractured cylindrical cores, randomized materials, lighting, camera perturbations, and rigid-body simulation. It renders paired RGB images and segmentation masks.

### SAM2 segmentation

The SAM2 wrapper supports:

- automatic mask generation,
- prompt-based mask prediction,
- mask visualization,
- contour overlays,
- cached mask loading for faster review.

### Interactive mask editor

The labeling tool uses OpenGL + ImGui to inspect, enable/disable, brush, erase, restore, and box-edit masks. It was used to clean automatic SAM2 masks for real drill-core images.

## Data policy

Real drill-core images and annotations are not included because they are private. To run the project, place your own data under:

```text
data/private/drillcore/
```

For a public demo, add a few non-sensitive synthetic examples under:

```text
data/sample/
```

## Setup

Create an environment using either:

```bash
pip install -r requirements.txt
```

or:

```bash
conda env create -f environment/sam2_label_env.yml
```

You also need a local SAM2 checkout and checkpoint files. Update the paths in `src/sam2_pipeline/sam2_inference.py` before running.

## Example workflow

```bash
# 1. Generate synthetic data in Blender using the scripts in src/synthetic_generation/

# 2. Generate and cache SAM2 masks
python src/sam2_pipeline/generate_and_cache_all_masks.py

# 3. Open the manual label editor
python src/sam2_pipeline/label_tool.py
```

## Technologies

Python, PyTorch, SAM2, OpenCV, NumPy, Pillow, pycocotools, Blender, OpenGL, GLFW, ImGui, synthetic data generation.

## Status

This was a time-limited research/class project. The code is useful as a proof-of-concept and portfolio artifact, but it still needs cleanup before production use: configurable paths, command-line arguments, unit tests, a small public demo dataset, and reproducible training/evaluation scripts.

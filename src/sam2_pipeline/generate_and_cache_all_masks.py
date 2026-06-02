# NOTE: paths were sanitized for public GitHub release. Configure local paths before running.
import mask_loader as ml

mask_loader = ml.MaskLoader('data/private/drillcore', preload_radius=-1)
mask_loader.generate_and_cache_all_masks()
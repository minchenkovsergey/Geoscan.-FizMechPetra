import os
import rasterio
import numpy as np
from rasterio.windows import Window

SRC = r"C:\simulator\tiff-camera-simulator\google_fm_center_10km_0.29_aligned.tif"
DST = r"C:\sim_data\google_fm_center_10km_0.29_aligned_repaired.tif"

os.makedirs(os.path.dirname(DST), exist_ok=True)

BAD_TILES = {
    (64, 41),
    (65, 41),
    (64, 42),
}

with rasterio.open(SRC) as src:
    profile = src.profile.copy()
    profile.update(
        tiled=True,
        blockxsize=512,
        blockysize=512,
        compress="deflate",
        predictor=2,
    )

    width = src.width
    height = src.height
    count = src.count
    tile_w = src.block_shapes[0][1]
    tile_h = src.block_shapes[0][0]

    nx = (width + tile_w - 1) // tile_w
    ny = (height + tile_h - 1) // tile_h

    print(f"Source: {SRC}")
    print(f"Output: {DST}")
    print(f"Image: {width} x {height}, bands: {count}")
    print(f"Tiles: {nx} x {ny}, tile size: {tile_w} x {tile_h}")

    with rasterio.open(DST, "w", **profile) as dst:
        for ty in range(ny):
            y0 = ty * tile_h
            y1 = min(y0 + tile_h, height)
            h = y1 - y0

            for tx in range(nx):
                x0 = tx * tile_w
                x1 = min(x0 + tile_w, width)
                w = x1 - x0

                window = Window(x0, y0, w, h)

                try:
                    data = src.read(window=window)
                    ok = True
                except Exception as exc:
                    ok = False
                    data = None
                    print(
                        f"Bad tile ({tx}, {ty}): "
                        f"{type(exc).__name__}"
                    )

                if not ok:
                    data = np.full(
                        (count, h, w),
                        128,
                        dtype=np.uint8,
                    )

                dst.write(data, window=window)

            if (ty + 1) % 10 == 0 or ty == ny - 1:
                print(f"Processed rows: {ty + 1}/{ny}")

print("Done.")
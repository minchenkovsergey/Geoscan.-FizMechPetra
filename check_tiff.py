import rasterio

PATH = r"C:\simulator\tiff-camera-simulator\google_fm_center_10km_0.29_aligned.tif"

with rasterio.open(PATH) as ds:
    print("size:", ds.width, ds.height)
    print("count:", ds.count)
    print("dtype:", ds.dtypes)
    print("block_shapes:", ds.block_shapes)

    block_h, block_w = ds.block_shapes[0]
    print("tile size:", block_w, "x", block_h)

    positions = [
        (64, 41),
        (63, 41),
        (65, 41),
        (64, 40),
        (64, 42),
        (0, 0),
        (10, 10),
        (100, 100),
    ]

    for tx, ty in positions:
        x0 = tx * block_w
        y0 = ty * block_h

        if x0 >= ds.width or y0 >= ds.height:
            print(f"tile ({tx}, {ty}): outside image")
            continue

        x1 = min(x0 + block_w, ds.width)
        y1 = min(y0 + block_h, ds.height)

        try:
            window = rasterio.windows.Window(x0, y0, x1 - x0, y1 - y0)
            arr = ds.read(1, window=window)
            print(
                f"tile ({tx}, {ty}): OK, "
                f"shape={arr.shape}, "
                f"min={arr.min()}, max={arr.max()}"
            )
        except Exception as exc:
            print(
                f"tile ({tx}, {ty}): FAILED -> "
                f"{type(exc).__name__}: {exc}"
            )
"""Render browser previews from the verified Notebook 07 continuous rasters."""

from hashlib import file_digest, sha256
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory
import json


ROOT = Path(__file__).resolve().parents[2]
BUNDLE = ROOT / "outputs/original_research/susceptibility/step_15_final_seed42"
PREVIEWS = ROOT / "frontend/public/maps"
MAPS = (
    ("flood_continuous.tif", "flood_susceptibility.png", "Flood susceptibility"),
    ("landslide_continuous.tif", "landslide_susceptibility.png", "Landslide susceptibility"),
    ("multi_hazard_continuous.tif", "multi_hazard_max.png",
     "Multi-hazard susceptibility\nMaximum-score fusion"),
)
NODATA_COLOUR = "#d5d5d5"
DPI = 160


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify_sources(manifest, manifest_digest):
    # Recheck the manifest and every source so a changing bundle cannot be published.
    require(checksum(BUNDLE / "reproducibility.json") == manifest_digest, "Mapping manifest changed.")
    entries = {item["filename"]: item for item in manifest["outputs"]}
    require(len(entries) == len(manifest["outputs"]), "Duplicate mapping manifest entries.")
    digests = {}
    for filename, _, _ in MAPS:
        path = BUNDLE / filename
        entry = entries[filename]
        digest = checksum(path)
        require(path.stat().st_size == entry["size_bytes"] and digest == entry["sha256"],
                f"Size or SHA-256 differs from the manifest: {filename}.")
        digests[filename] = digest
    return digests


def read_scores(filename, manifest):
    import numpy as np
    import rasterio

    # Keep the native cell grid and use the published source mask.
    grid, validity = manifest["grid"], manifest["validity"]
    with rasterio.Env(GDAL_PAM_ENABLED="NO"), rasterio.open(BUNDLE / filename) as source:
        require(source.crs.to_string() == grid["crs"] == "EPSG:32644"
                and source.shape == (grid["height"], grid["width"])
                and list(source.transform)[:6] == grid["affine"]
                and source.res == tuple(grid["resolution_m"]) == (30, 30)
                and list(source.bounds) == grid["bounds_west_south_east_north"]
                and source.count == 1 and source.dtypes == ("float32",)
                and source.nodata == validity["continuous_nodata"], f"Raster grid differs: {filename}.")
        data = source.read(1)
        valid = source.read_masks(1) > 0
        bounds = source.bounds
        transform = source.transform
    values = data[valid]
    fingerprint = sha256(np.packbits(valid.ravel(), bitorder="big").tobytes()).hexdigest()
    require(values.size == validity["valid_cells"] and fingerprint == validity["common_mask_sha256"]
            and np.array_equal(valid, data != validity["continuous_nodata"])
            and np.isfinite(values).all() and ((values >= 0) & (values <= 1)).all(),
            f"Unexpected mask or score range: {filename}.")
    return data, valid, bounds, transform


def validate_png(path, canvas, ax, data, valid, transform, cmap, provenance):
    import numpy as np
    from PIL import Image

    # Decode the actual PNG and compare interior map pixels with their source-cell colours.
    with Image.open(path) as image:
        require(image.format == "PNG" and image.size == canvas.get_width_height()
                and all(image.info.get(key) == value for key, value in provenance.items()),
                "Staged PNG dimensions, format or provenance differ.")
        pixels = np.asarray(image.convert("RGB"))
    box = ax.get_window_extent()
    require(np.isclose(box.width / box.height, data.shape[1] / data.shape[0], rtol=1e-9),
            "Map panel stretched the geographic grid.")
    x = np.arange(int(box.x0) + 3, int(box.x1) - 2, 5)
    y = np.arange(int(box.y0) + 3, int(box.y1) - 2, 5)
    xx, yy = np.meshgrid(x, y)
    east, north = ax.transData.inverted().transform(
        np.column_stack((xx.ravel() + .5, yy.ravel() + .5))).T
    col = np.floor((east - transform.c) / transform.a).astype(int)
    row = np.floor((north - transform.f) / transform.e).astype(int)
    expected = cmap(np.ma.array(data[row, col], mask=~valid[row, col]), bytes=True)[:, :3]
    actual = pixels[pixels.shape[0] - 1 - yy.ravel(), xx.ravel()]
    close = (np.abs(actual.astype(int) - expected.astype(int)) <= 1).all(axis=1)
    for group in (valid[row, col], ~valid[row, col]):
        require(group.any() and close[group].mean() >= .98,
                "Rendered valid scores or NoData do not match the raster colours.")
    return pixels.shape[1], pixels.shape[0], float(close.mean())


def render_preview(staged, filename, title, digest, manifest):
    import matplotlib as mpl
    import numpy as np
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    from matplotlib.patches import Patch
    from matplotlib.ticker import MaxNLocator, StrMethodFormatter

    data, valid, bounds, transform = read_scores(filename, manifest)
    cmap = mpl.colormaps["viridis"].with_extremes(bad=NODATA_COLOUR)
    fig = Figure(figsize=(8, 9), dpi=DPI, layout="constrained", facecolor="white")
    canvas = FigureCanvasAgg(fig)
    ax = fig.subplots()
    layer = ax.imshow(np.ma.array(data, mask=~valid, copy=False),
                      extent=(bounds.left, bounds.right, bounds.bottom, bounds.top),
                      origin="upper", interpolation="nearest", aspect="equal",
                      cmap=cmap, vmin=0, vmax=1)
    ax.set(title=title, xlabel="Easting (m, EPSG:32644)", ylabel="Northing (m, EPSG:32644)")
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(MaxNLocator(nbins=4))
        axis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    fig.suptitle("Ratnapura and Kegalle", fontsize=12)
    key = Patch(facecolor=NODATA_COLOUR, edgecolor="#777777", label="NoData / unknown")
    fig.legend(handles=[key], loc="outside lower center", frameon=False)
    fig.colorbar(layer, ax=ax, shrink=.77, ticks=np.linspace(0, 1, 6),
                 label="Relative susceptibility score")
    provenance = {"Source raster": filename, "Source SHA-256": digest,
                  "Score scale": "0 to 1, relative susceptibility", "Palette": "viridis"}
    canvas.print_png(staged, metadata=provenance)
    return validate_png(staged, canvas, ax, data, valid, transform, cmap, provenance)


def main():
    manifest_file = BUNDLE / "reproducibility.json"
    manifest_digest = checksum(manifest_file)
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    require(manifest["fusion"] == "Cell-wise maximum of continuous flood and landslide scores on the common mask.",
            "The published bundle does not record maximum-score fusion.")
    digests = verify_sources(manifest, manifest_digest)

    # Stage and verify all previews before replacing any current image.
    with TemporaryDirectory(prefix=".map-preview-", dir=PREVIEWS) as temp:
        stage = Path(temp)
        results = {}
        for source, name, title in MAPS:
            results[name] = render_preview(stage / name, source, title, digests[source], manifest)
        verify_sources(manifest, manifest_digest)

        # Keep same-volume rollback copies until replacements and final checks pass.
        prior = {name: checksum(PREVIEWS / name) for _, name, _ in MAPS}
        expected = {name: checksum(stage / name) for _, name, _ in MAPS}
        replaced = []
        for name, digest in prior.items():
            saved = stage / f"previous_{name}"
            copy2(PREVIEWS / name, saved)
            require(checksum(saved) == digest, f"Rollback copy differs: {name}.")
        try:
            for _, name, _ in MAPS:
                require(checksum(PREVIEWS / name) == prior[name], f"Preview changed during staging: {name}.")
                (stage / name).replace(PREVIEWS / name)
                replaced.append(name)
            verify_sources(manifest, manifest_digest)
            require(all(checksum(PREVIEWS / name) == value for name, value in expected.items()),
                    "Published PNG differs from staging.")
        except Exception:
            for name in reversed(replaced):
                (stage / f"previous_{name}").replace(PREVIEWS / name)
            raise

    for source, name, _ in MAPS:
        width, height, agreement = results[name]
        print(f"PASS | {name} | {width} x {height} | {(PREVIEWS / name).stat().st_size} bytes"
              f" | sample colour agreement {agreement:.2%} | source SHA-256 {digests[source]}")


if __name__ == "__main__":
    main()

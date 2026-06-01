"""Quick-look PNG rendering for a built polygon."""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")  # operational tweak: headless plotting on servers/Windows
import matplotlib.pyplot as plt  # noqa: E402


def render_quicklook(
    gdf: gpd.GeoDataFrame,
    output_path: Path,
    *,
    title: str | None = None,
    country_geom=None,
) -> Path:
    """Save a PNG of the polygon, optionally with a country boundary underlay."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 8))
    if country_geom is not None:
        gpd.GeoSeries([country_geom], crs="EPSG:4326").plot(
            ax=ax, color="lightgrey", edgecolor="black", linewidth=0.4
        )
    gdf.plot(ax=ax, color="#2a9d8f", edgecolor="black", linewidth=0.6, alpha=0.8)
    ax.set_aspect("equal")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    if title:
        ax.set_title(title)
    fig.tight_layout()
    fig.savefig(output_path, dpi=120)
    plt.close(fig)
    return output_path

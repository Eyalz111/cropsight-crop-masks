"""Unit tests for the EUCROPMAP source — the parts that don't need a live COG
stream (class mapping + API wiring). The streaming/build path is covered by the
Italy arable validation campaign (2026-06), not in CI."""
import pytest

from cropsight_masks import api
from cropsight_masks.sources import eucropmap


def test_resolve_class_known_crops():
    assert eucropmap.resolve_class("soy") == 233
    assert eucropmap.resolve_class("soya beans") == 233
    assert eucropmap.resolve_class("grain maize") == 216
    assert eucropmap.resolve_class("durum wheat") == 212
    assert eucropmap.resolve_class("common_wheat") == 211


def test_resolve_class_unknown_raises():
    with pytest.raises(ValueError):
        eucropmap.resolve_class("rice")


def test_source_registered_in_api():
    assert "eucropmap" in api.SourceName.__args__
    assert hasattr(eucropmap, "build_eucropmap_polygon")
    assert hasattr(eucropmap, "stream_density_grid")


@pytest.mark.parametrize(
    "crop,expect_thr,expect_buf",
    [("soy", 0.05, 1.0), ("maize", 0.30, 0.5), ("durum", 0.20, 0.5)],
)
def test_italy_defaults_encode_dense_vs_sparse(crop, expect_thr, expect_buf):
    d = api.DEFAULTS[("italy", crop)]
    assert d["source"] == "eucropmap"
    assert d["density_threshold"] == expect_thr   # sparse soy loose, dense maize/durum tight
    assert d["buffer_km"] == expect_buf


def test_eucropmap_build_requires_a_region():
    # no region_geom and no nuts_id -> clear error (does not attempt a stream)
    with pytest.raises(ValueError, match="region"):
        api.build_polygon("Italy", "soy", source="eucropmap")

"""Tests for the top-level build_polygon orchestrator's auto-routing."""
from __future__ import annotations

from cropsight_masks.api import DEFAULTS, _auto_route, _normalize_country


def test_auto_route_us_picks_cdl():
    assert _auto_route("united states", "wheat") == "cdl"
    assert _auto_route("usa", "corn") == "cdl"
    assert _auto_route("us", "corn") == "cdl"


def test_auto_route_eu_wine_picks_corine():
    assert _auto_route("italy", "wine") == "corine"
    assert _auto_route("italy", "olives") == "corine"
    assert _auto_route("italy", "rice") == "corine"


def test_auto_route_eu_maize_picks_worldcereal():
    assert _auto_route("bulgaria", "maize") == "worldcereal"


def test_auto_route_row_picks_worldcereal():
    assert _auto_route("kenya", "maize") == "worldcereal"
    assert _auto_route("tanzania", "maize") == "worldcereal"
    assert _auto_route("south africa", "maize") == "worldcereal"


def test_defaults_table_covers_validated_pairs():
    assert ("kenya", "maize") in DEFAULTS
    assert ("tanzania", "maize") in DEFAULTS
    assert ("south africa", "maize") in DEFAULTS
    assert ("united states", "wheat") in DEFAULTS
    assert ("italy", "wine") in DEFAULTS
    assert ("bulgaria", "wheat") in DEFAULTS
    assert ("romania", "wheat") in DEFAULTS


def test_defaults_kenya_matches_locked_recipe():
    kenya = DEFAULTS[("kenya", "maize")]
    assert kenya["density_threshold"] == 0.10
    assert kenya["buffer_km"] == 5.0


def test_defaults_tanzania_uses_tight_recipe():
    tz = DEFAULTS[("tanzania", "maize")]
    assert tz["density_threshold"] == 0.20
    assert tz["buffer_km"] == 2.0


def test_normalize_country_handles_separators():
    assert _normalize_country("South Africa") == "south africa"
    assert _normalize_country("south_africa") == "south africa"
    assert _normalize_country("South-Africa") == "south africa"
    assert _normalize_country("UNITED STATES") == "united states"

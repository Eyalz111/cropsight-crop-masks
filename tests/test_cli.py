"""Tests for the `cropmask` CLI argument parsing."""
from __future__ import annotations

from cropsight_masks.cli import build_parser, main


def test_parser_build_subcommand_parses_basics():
    parser = build_parser()
    args = parser.parse_args(["build", "kenya", "maize", "--output", "out.geojson"])
    assert args.cmd == "build"
    assert args.country == "kenya"
    assert args.crop == "maize"
    assert args.output == "out.geojson"
    assert args.source == "auto"


def test_parser_describe_recipe():
    parser = build_parser()
    args = parser.parse_args(["describe-recipe", "--country", "kenya", "--crop", "maize"])
    assert args.cmd == "describe-recipe"
    assert args.country == "kenya"


def test_list_sources_runs(capsys):
    rc = main(["list-sources"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "worldcereal" in captured.out
    assert "cdl" in captured.out
    assert "corine" in captured.out
    assert "gaul" in captured.out


def test_describe_known_recipe_prints_defaults(capsys):
    rc = main(["describe-recipe", "--country", "kenya", "--crop", "maize"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "density_threshold" in captured.out
    assert "0.1" in captured.out


def test_describe_unknown_pair_prints_autoroute(capsys):
    rc = main(["describe-recipe", "--country", "narnia", "--crop", "maize"])
    captured = capsys.readouterr()
    assert rc == 0
    assert "worldcereal" in captured.out  # auto-routed

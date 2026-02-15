#!/usr/bin/env python3
"""Render IOS-XR BGP ORR configuration from YAML data and a Jinja template."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined


def load_yaml(path: Path) -> dict[str, Any]:
    """Load YAML file into a dictionary."""
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Expected a mapping at top-level in {path}")
    return data


def render_config(template_path: Path, data: dict[str, Any]) -> str:
    """Render configuration from Jinja template and data map."""
    env = Environment(
        loader=FileSystemLoader(str(template_path.parent)),
        trim_blocks=True,
        lstrip_blocks=True,
        undefined=StrictUndefined,
    )
    template = env.get_template(template_path.name)
    rendered = template.render(**data).rstrip() + "\n"
    return rendered


def write_output(path: Path, content: str) -> None:
    """Write rendered text to destination file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Render IOS-XR BGP ORR configuration from Jinja template.",
    )
    parser.add_argument(
        "--vars",
        required=True,
        type=Path,
        help="Path to YAML variables file.",
    )
    parser.add_argument(
        "--template",
        required=True,
        type=Path,
        help="Path to Jinja2 template file.",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Destination for rendered IOS-XR configuration.",
    )
    parser.add_argument(
        "--print-config",
        action="store_true",
        help="Print rendered config to stdout.",
    )
    return parser.parse_args()


def main() -> int:
    """CLI entrypoint."""
    args = parse_args()
    data = load_yaml(args.vars)
    rendered = render_config(args.template, data)
    write_output(args.output, rendered)

    if args.print_config:
        print(rendered, end="")

    print(f"Rendered config saved to: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

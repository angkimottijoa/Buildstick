from __future__ import annotations

import argparse
import sys

from .converter import convert


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="buildstick",
        description="Convert a Java Edition schematic (.schem / .schematic) into a Bedrock Edition .mcstructure file.",
    )
    parser.add_argument("input", help="Path to the input .schem or .schematic file")
    parser.add_argument("output", help="Path to write the output .mcstructure file")
    parser.add_argument(
        "--overrides",
        metavar="PATH",
        help="Optional JSON file with manual block-name/state overrides (see README)",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress the mapping summary")
    args = parser.parse_args(argv)

    try:
        grid, mapper = convert(args.input, args.output, overrides_path=args.overrides)
    except Exception as exc:  # noqa: BLE001 - CLI top-level error boundary
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Converted {args.input} ({grid.width}x{grid.height}x{grid.length}, "
        f"{grid.volume()} blocks, format={grid.source_format}) -> {args.output}"
    )
    if not args.quiet:
        print("Block mapping summary:")
        print(mapper.summary())
    return 0


if __name__ == "__main__":
    sys.exit(main())

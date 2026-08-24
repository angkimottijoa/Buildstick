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
    parser.add_argument(
        "output",
        help="Output .mcstructure path, or (with --split) the behavior-pack directory to write",
    )
    parser.add_argument(
        "--overrides",
        metavar="PATH",
        help="Optional JSON file with manual block-name/state overrides (see README)",
    )
    parser.add_argument(
        "--split",
        type=int,
        metavar="SIZE",
        help=(
            "Split the build into SIZE x SIZE x SIZE (or smaller) pieces instead of one file. "
            "'output' becomes a behavior-pack directory containing the piece structures, a "
            "build.mcfunction that loads them all back into place, and a best-effort "
            "Structure-Block installer. Use SIZE<=64 if you plan to place physical Structure "
            "Blocks (Bedrock's Structure Block UI cannot save pieces bigger than 64x255x64)."
        ),
    )
    parser.add_argument(
        "--hollow",
        action="store_true",
        help=(
            "Carve out the solid interior before converting, leaving an unbroken shell "
            "(see --wall-thickness). The visible surface is left exactly as-is; only "
            "fully-enclosed interior blocks become air."
        ),
    )
    parser.add_argument(
        "--wall-thickness",
        type=int,
        default=1,
        metavar="N",
        help="Shell thickness in blocks when --hollow is used (default: 1)",
    )
    parser.add_argument("-q", "--quiet", action="store_true", help="Suppress the mapping summary")
    args = parser.parse_args(argv)

    try:
        result = convert(
            args.input,
            args.output,
            overrides_path=args.overrides,
            split_tile_size=args.split,
            hollow_walls=args.hollow,
            wall_thickness=args.wall_thickness,
        )
    except Exception as exc:  # noqa: BLE001 - CLI top-level error boundary
        print(f"error: {exc}", file=sys.stderr)
        return 1

    grid = result.grid
    print(
        f"Loaded {args.input} ({grid.width}x{grid.height}x{grid.length}, "
        f"{grid.volume()} blocks, format={grid.source_format})"
    )
    if args.hollow:
        print(f"Hollowed out {result.hollowed_count} interior block(s) (wall thickness {args.wall_thickness})")

    if result.split is None:
        print(f"-> wrote {args.output}")
    else:
        split_result = result.split
        print(f"-> wrote behavior pack '{split_result.base_name}' to {split_result.pack_dir}")
        print(f"   {len(split_result.tiles)} non-empty piece(s) under structures/{split_result.base_name}/")
        print(f"   function installer : {split_result.function_path}")
        print(f"     run in-game with: /function {split_result.base_name}/build")
        print(f"   structure-block installer (best-effort): {split_result.structure_block_installer_path}")
        print(f"   setup notes                            : {split_result.setup_notes_path}")

    if not args.quiet:
        print("Block mapping summary:")
        print(result.mapper.summary())
    return 0


if __name__ == "__main__":
    sys.exit(main())

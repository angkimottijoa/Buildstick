"""``buildstick-model``: convert a 3D mesh (.obj) into a Bedrock structure
by voxelizing it, instead of reading an existing block-based schematic."""
from __future__ import annotations

import argparse
import os
import sys
import time

from . import bedrock_structure, hollow, objmesh, voxelize
from .block_mapping import BlockMapper
from .converter import sanitize_identifier, write_split_pack


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="buildstick-model",
        description="Voxelize a 3D model (.obj) into a Bedrock Edition .mcstructure file.",
    )
    parser.add_argument("input", help="Path to the input .obj file")
    parser.add_argument(
        "output",
        help="Output .mcstructure path, or (with --split) the behavior-pack directory to write",
    )
    parser.add_argument(
        "--resolution",
        type=int,
        default=128,
        metavar="N",
        help="Voxel count along the model's largest dimension (default: 128)",
    )
    parser.add_argument(
        "--up-axis",
        choices=["y", "z", "-y", "-z"],
        default="z",
        help="Which axis of the source mesh points up (default: z, common for CAD/architectural exports)",
    )
    parser.add_argument(
        "--block",
        default="minecraft:stone",
        metavar="NAME",
        help="Bedrock block used for every filled voxel (default: minecraft:stone)",
    )
    parser.add_argument(
        "--solid",
        action="store_true",
        help="Fill the fully-enclosed interior too, instead of leaving just the surface shell",
    )
    parser.add_argument("--hollow", action="store_true", help="Hollow the result back out (see --wall-thickness)")
    parser.add_argument("--wall-thickness", type=int, default=1, metavar="N", help="Shell thickness for --hollow")
    parser.add_argument("--split", type=int, metavar="SIZE", help="Split into SIZE^3-or-smaller pieces (see buildstick --help)")
    args = parser.parse_args(argv)

    try:
        t0 = time.time()
        mesh = objmesh.load_obj(args.input, up_axis=args.up_axis)
        print(f"Parsed {len(mesh.vertices)} vertices, {len(mesh.triangles)} triangles ({time.time() - t0:.1f}s)")

        t0 = time.time()
        filled, size = voxelize.voxelize_surface(mesh, args.resolution)
        print(f"Voxelized to {size[0]}x{size[1]}x{size[2]} ({time.time() - t0:.1f}s)")

        if args.solid:
            t0 = time.time()
            filled_count = voxelize.fill_interior(filled, size)
            print(f"Filled {filled_count} enclosed interior voxel(s) ({time.time() - t0:.1f}s)")

        grid = voxelize.voxels_to_block_grid(filled, size, args.block)

        hollowed_count = 0
        if args.hollow:
            hollow_result = hollow.hollow_grid(grid, wall_thickness=args.wall_thickness)
            grid = hollow_result.grid
            hollowed_count = hollow_result.hollowed_count
            print(f"Hollowed out {hollowed_count} interior block(s) (wall thickness {args.wall_thickness})")

        mapper = BlockMapper()
        if args.split is None:
            bedrock_structure.write_file(args.output, grid, mapper)
            print(f"-> wrote {args.output}")
        else:
            base_name = sanitize_identifier(os.path.splitext(os.path.basename(args.input))[0])
            split_result = write_split_pack(
                grid, mapper, args.output, base_name, args.split,
                description=f"Buildstick voxelization of {os.path.basename(args.input)}",
            )
            print(f"-> wrote behavior pack '{split_result.base_name}' to {split_result.pack_dir}")
            print(f"   {len(split_result.tiles)} non-empty piece(s) under structures/{split_result.base_name}/")
            print(f"   function installer : {split_result.function_path}")
            print(f"     run in-game with: /function {split_result.base_name}/build")
            print(f"   structure-block installer (best-effort): {split_result.structure_block_installer_path}")
            print(f"   setup notes                            : {split_result.setup_notes_path}")
    except Exception as exc:  # noqa: BLE001 - CLI top-level error boundary
        print(f"error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

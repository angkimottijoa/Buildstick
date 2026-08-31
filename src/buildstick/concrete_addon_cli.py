from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from .concrete_addon import generate_addon, package_mcaddon


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="buildstick-concrete-addon",
        description=(
            "커스텀 콘크리트 색상 블록을 담은 Bedrock 애드온(비헤이비어팩+리소스팩)을 생성합니다. "
            "바닐라 콘크리트는 16색뿐이라, 원하는 개수만큼 커스텀 블록으로 만들어 줍니다."
        ),
    )
    parser.add_argument(
        "output",
        help="출력 경로: '.mcaddon'으로 끝나면 바로 임포트 가능한 파일 하나로, 아니면 폴더로 두 팩을 생성합니다",
    )
    parser.add_argument("--count", type=int, default=100, metavar="N", help="생성할 콘크리트 색상 개수 (기본 100)")
    parser.add_argument(
        "--namespace",
        default="buildstick",
        metavar="NS",
        help="블록/아이템 식별자 네임스페이스 (기본 buildstick, 예: buildstick:concrete_001)",
    )
    args = parser.parse_args(argv)

    if args.count < 1:
        print("error: --count must be >= 1", file=sys.stderr)
        return 1

    out_path = Path(args.output)

    if out_path.suffix.lower() == ".mcaddon":
        with tempfile.TemporaryDirectory() as tmp:
            result = generate_addon(tmp, count=args.count, namespace=args.namespace)
            package_mcaddon(result.bp_dir, result.rp_dir, out_path)
        print(f"-> wrote {out_path} ({args.count}개 콘크리트 색상, 더블클릭으로 바로 임포트 가능)")
    else:
        out_path.mkdir(parents=True, exist_ok=True)
        result = generate_addon(out_path, count=args.count, namespace=args.namespace)
        print(f"-> wrote behavior pack to {result.bp_dir}")
        print(f"-> wrote resource pack  to {result.rp_dir}")
        print(f"   {args.count}개 콘크리트 색상 생성 완료 (네임스페이스: {args.namespace})")

    return 0


if __name__ == "__main__":
    sys.exit(main())

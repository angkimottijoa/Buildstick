# Buildstick

Java Edition 스키매틱(`.schem`, `.schematic`)을 Bedrock Edition 구조물 파일
(`.mcstructure`)로 변환하는 순수 Python 도구입니다. 외부 의존성 없이
동작하며(NBT 파서/라이터를 자체 구현), `pip`만으로 설치해 바로 CLI로
사용할 수 있습니다.

## 설치

```bash
pip install -e .
```

Python 3.8 이상이면 됩니다. 별도 의존성은 없습니다.

## 데스크톱 앱 (GUI)

명령줄이 익숙하지 않다면 Tkinter 기반 데스크톱 앱을 쓸 수 있습니다. (Python
표준 배포판에는 보통 Tkinter가 포함되어 있습니다. 일부 최소 설치형 Linux
배포판에서는 `python3-tk` 계열 패키지를 따로 설치해야 할 수 있습니다.)

```bash
buildstick-gui
# 또는
python3 -m buildstick.gui
```

파일 선택 → (선택) 조각내기 체크 → 출력 위치 선택 → "변환하기"만 누르면
됩니다. 진행 상황과 블록 매핑 요약이 로그 창에 그대로 표시됩니다.

## 사용법 (CLI)

```bash
buildstick <입력.schem 또는 .schematic> <출력.mcstructure>
```

예시:

```bash
python3 examples/make_demo_schem.py        # 샘플 .schem 생성
buildstick examples/demo.schem examples/demo.mcstructure
```

변환이 끝나면 어떤 블록이 정확히 매핑되었고, 어떤 블록이 "이름만 그대로
넘긴" 상태인지 요약을 출력합니다:

```
Loaded examples/demo.schem (2x2x2, 8 blocks, format=sponge-schem-v2)
-> wrote examples/demo.mcstructure
Block mapping summary:
  exact overrides applied : 0
  known-category handled  : 5
  name pass-through       : 1 (verify orientation/appearance in-game)
  unresolved placeholders : 0 (replaced with minecraft:info_update)
```

생성된 `.mcstructure` 파일은 Bedrock의 구조물 블록(Structure Block)의
`구조물 로드(Load)` 파일 폴더(`(world)/structures/`, 또는 애드온의
`structures/` 폴더)에 넣고 이름으로 불러오면 됩니다.

### Python API로 사용하기

```python
from buildstick import convert

result = convert("input.schem", "output.mcstructure")
print(result.grid.width, result.grid.height, result.grid.length)
print(result.mapper.summary())
```

`convert()`는 `grid`(BlockGrid), `mapper`(BlockMapper),
`hollowed_count`(`hollow_walls=True`일 때 제거된 블록 수), `split`
(`split_tile_size`를 줬을 때의 `SplitResult`, 아니면 `None`) 필드를 가진
`ConversionResult`를 반환합니다.

## 속이 꽉 찬 구조물 비우기 (`--hollow`)

스키매틱 내부가 꽉 채워진 경우, 겉모습은 그대로 두고 완전히 둘러싸인
내부 블록만 공기로 바꿔서 블록 수를 줄일 수 있습니다.

```bash
buildstick house.schem house_hollow.mcstructure --hollow --wall-thickness 1
```

- `--wall-thickness N` (기본값 1): 표면에서부터 몇 블록 두께까지는
  항상 그대로 남겨둘지 지정합니다.
- **표면이 깨지지 않는다는 보장**: 원본 상태에서 공기(바깥쪽이든, 원래
  건축물 안에 이미 있던 방/구멍이든)로부터 `wall-thickness` 이내
  거리에 있는 블록은 절대 건드리지 않습니다. 이 판정은 블록을 지우기
  *전*의 원래 배치를 기준으로 한 번에 계산하기 때문에, 어떤 두 조각이
  같이 비워지든 이미 "표면"으로 분류된 블록은 항상 그대로 남습니다.
  즉 겉면은 원본과 완전히 동일하게 이어지고, 오직 완전히 막혀 있던
  내부 공간만 비워집니다. (WorldEdit의 `//hollow`와 같은 방식입니다.)
- 이미 건축물 안에 방이나 빈 공간이 있다면, 그 벽도 마찬가지로
  `wall-thickness`만큼 보호되어 뚫리지 않습니다.
- `--split`과 함께 써도 됩니다 (내부 비우기 → 조각내기 순서로 처리됩니다).
- GUI에서는 "내부를 비우고 겉껍데기만 남기기" 체크박스로 사용합니다.

## 지원 입력 포맷

| 포맷 | 확장자 | 상태 |
|---|---|---|
| Sponge Schematic v1/v2/v3 (WorldEdit, FAWE 등 최신 도구) | `.schem` | 기본 지원 대상. 블록 상태 문자열을 그대로 파싱합니다. |
| 레거시 MCEdit `.schematic` (1.12 이전, 숫자 블록 ID) | `.schematic` | 자주 쓰이는 바닐라 블록 위주로 지원 (`src/buildstick/legacy_ids.py`). 완전한 pre-flattening 테이블은 아닙니다. |

확장자가 없거나 알 수 없는 경우 파일 내용을 보고 자동으로 포맷을
판별합니다.

## 3D 모델(.obj) 복셀화하기: `buildstick-model`

스키매틱이 아니라 `.obj` 3D 모델(예: 건물/조형물 메쉬)을 통째로
Bedrock 구조물로 만들고 싶다면 `buildstick-model`을 씁니다. 블록
스키매틱을 읽는 `buildstick`과 달리, 메쉬의 표면을 복셀(블록)로
직접 래스터화합니다.

```bash
buildstick-model model.obj model.mcstructure --resolution 128 --up-axis z --block minecraft:smooth_quartz
```

- `--resolution N` (기본 128): 모델의 가장 긴 변을 몇 블록으로 나타낼지.
  나머지 두 축은 원본 비율에 맞춰 자동으로 정해집니다.
- `--up-axis {y,z,-y,-z}` (기본 z): 원본 메쉬에서 "위쪽"이 어느 축인지.
  건축/CAD 계열 내보내기는 보통 Z가 위쪽이고, 일반적인 OBJ 관례는 Y가
  위쪽입니다. 결과가 옆으로 누워 나오면 이 값을 바꿔보세요.
- `--block NAME` (기본 `minecraft:stone`): 채워진 복셀에 쓸 블록.
- `--solid`: 표면(껍데기)만 만들지 않고, 완전히 둘러싸인 내부까지
  채워서 꽉 찬 모델로 만듭니다. (메쉬가 실제로 속이 빈 얇은 리본/뼈대
  형태라면 채울 "내부"가 거의 없어 큰 차이가 없을 수 있습니다 — 실제로
  변환해보고 판단하는 게 가장 정확합니다.)
- `--hollow` / `--wall-thickness N`: 만든 결과를 다시 속만 비워서
  가볍게 만들고 싶을 때 (위 "속이 꽉 찬 구조물 비우기" 섹션과 동일).
- `--split SIZE`: 결과가 너무 크면 조각내서 설치용 팩으로 (위 "큰
  구조물 쪼개서 설치하기" 섹션과 동일).

### 복셀화 방식과 한계

삼각형 표면을 무게중심좌표로 촘촘히 샘플링해서(간격이 항상 1블록보다
작도록 삼각형 크기에 맞춰 자동으로 촘촘함을 조절) 지나가는 모든
복셀을 채우는 방식입니다. 대부분의 메쉬에서 구멍 없이 잘 동작하지만,
정확한 삼각형-박스 교차 판정을 하는 정식 래스터라이저는 아니라서
극단적으로 얇거나 기이한 삼각형에서는 이론상 놓칠 수 있습니다.
`--solid`로 내부를 채우는 것은 바깥에서 도달할 수 없는 완전히 막힌
공간만 채우는 방식(`hollow`와 반대 방향의 같은 알고리즘)이라, 메쉬
자체가 방처럼 닫혀 있지 않으면(예: 얇은 리본/뼈대 구조) 채워질
내부가 거의 없을 수 있습니다.

색상/재질(.mtl, 텍스처)은 반영하지 않습니다 — Minecraft 블록으로
직접 대응시킬 정보가 아니라서, 모든 복셀에 `--block`으로 지정한
블록 하나만 사용합니다.

## 블록 매핑 전략과 한계 (중요)

Java와 Bedrock 사이에는 Mojang이 공식적으로 공개하는 1:1 변환표가
없고, 두 에디션의 블록 상태(blockstate)는 버전마다 계속 바뀌어 왔습니다.
완벽한 매핑은 Amulet 같은 대형 프로젝트가 방대한 데이터 테이블로 계속
유지보수해야 하는 수준의 작업이라, 이 도구는 다음과 같이 **정직하게
단계적인** 전략을 취합니다.

1. **이름 변환**: 대부분의 블록은 Bedrock의 "블록 상태 개편" 이후 Java와
   동일한 식별자를 쓰므로, 기본적으로 Java 블록 이름을 그대로 사용합니다.
   `minecraft:grass_block` → `minecraft:grass`처럼 실제로 이름이 다른
   것으로 확인된 블록은 예외 테이블(`NAME_EXCEPTIONS`)로 처리합니다.
2. **알려진 블록군 상태 변환**: 계단(`_stairs`), 원목/줄기 축
   (`_log`/`_wood`/`_stem`), 나뭇잎, 문, 트랩도어, 울타리문, 슬래브는
   방향/개폐/half 등 핵심 상태를 Bedrock 방식으로 변환합니다.
3. **나머지는 빈 상태로 이름만 패스스루**: 위에 해당하지 않는 블록은
   이름만 넘기고 상태(state)는 비워둡니다. 게임이 기본 상태를 적용하므로
   블록 자체는 맞지만 방향 등은 기본값일 수 있습니다.
4. **레거시 숫자 ID 중 매핑표에 없는 블록**은 `minecraft:info_update`
   플레이스홀더로 대체되고, 요약에 몇 번 등장했는지 표시됩니다.

각 변환 결과는 신뢰도 등급(override / handled / passthrough /
placeholder)으로 집계되어 CLI 요약에 출력되므로, 변환 후 어떤 블록을
직접 확인해야 하는지 바로 알 수 있습니다.

블록 팔레트 항목에는 `version` 필드(현재 `17879555`)를 기록하는데, 이는
Bedrock이 구조물을 불러올 때 내부적으로 블록 상태를 최신 버전으로
자동 업그레이드하는 데 쓰는 값입니다. 오래되었지만 안정적으로 문서화된
값을 사용해 이 업그레이드 경로에 의존하는 방식입니다.

### 직접 매핑 보정하기 (overrides)

특정 블록(모드 블록, 매핑이 틀린 블록 등)을 직접 지정하고 싶다면 JSON
파일을 만들어 `--overrides`로 넘기면 됩니다.

```json
{
  "minecraft:my_mod:special_block": {
    "name": "minecraft:barrel",
    "states": { "facing_direction": 1 }
  },
  "minecraft:stone[variant=weird]": {
    "name": "minecraft:bedrock",
    "states": {}
  }
}
```

- 키가 `이름[속성=값,...]` 형태이면 해당 블록 상태와 정확히 일치할 때만
  적용됩니다.
- 키가 순수 블록 이름이면 해당 블록의 모든 변형에 적용됩니다.

```bash
buildstick input.schem output.mcstructure --overrides my_overrides.json
```

## 큰 구조물 쪼개서 설치하기 (`--split`)

Bedrock의 구조물 블록은 **한 변에 최대 64블록(높이는 최대 255블록)** 까지만
저장할 수 있습니다. 이 한계 안에서 큰 건축물을 실제로 설치하려면
여러 조각으로 나눈 뒤 다시 조립하는 절차가 필요합니다. `--split`으로
이 과정을 자동화할 수 있습니다.

```bash
buildstick my_castle.schem out_pack --split 64
```

`out_pack`은 파일이 아니라 **폴더**가 되며, 그대로 `com.mojang/development_behavior_packs/`
에 복사해서 쓸 수 있는 비헤이비어 팩 형태로 생성됩니다.

```
out_pack/
  manifest.json
  structures/my_castle/tile_0_0_0.mcstructure   # 조각들 (빈 조각은 자동 제외)
  structures/my_castle/tile_1_0_0.mcstructure
  ...
  functions/my_castle/build.mcfunction          # 자동 조립용 함수
  my_castle_structure_block_installer.mcstructure  # 구조물 블록 설치용(베스트 에포트)
  my_castle_structure_block_installer_notes.txt    # 위 설치용의 수동 설정 안내
```

두 가지 조립 방법을 모두 만들어 둡니다.

### 1) 함수 자동 조립 (권장, 안정적으로 동작)

`build.mcfunction` 안에는 조각마다 `/structure load` 명령이 한 줄씩 들어
있습니다. 팩을 월드에서 활성화한 뒤, 원하는 시작 위치(스키매틱의
(0,0,0) 코너에 해당하는 자리)에 서서 딱 한 번 실행하면 모든 조각이
순서대로 정확한 위치에 로드됩니다.

```
/function my_castle/build
```

명령 블록 하나에 이 함수를 걸어두면 버튼 한 번으로 전체가 조립됩니다.

### 2) 구조물 블록 설치용 (말씀하신 방식, 베스트 에포트)

`..._structure_block_installer.mcstructure`는 원본 건축물과 **같은
전체 크기**를 가지지만 내부는 거의 비어 있고, 각 조각이 원래 있어야 할
정확한 위치에 `Load` 모드로 미리 설정된 구조물 블록이 하나씩 박혀
있는 "유령 구조물"입니다. 이 구조물을 원하는 자리에 불러온 뒤, 각
구조물 블록을 열어 `Load` 버튼만 눌러주면 그 자리에 해당 조각이
채워집니다.

> ⚠️ **주의**: Bedrock은 구조물 블록의 NBT 형식을 공식 문서로 공개하지
> 않아서, 이름/모드 자동 채움은 여러 커뮤니티 자료를 교차 확인한
> 베스트 에포트입니다. 게임 버전에 따라 자동으로 채워지지 않을 수도
> 있습니다. 그런 경우를 대비해 `..._notes.txt`에 블록마다 채워야 할
> `Structure Name`, `Mode`, `Relative Offset`, `Size` 값을 모두 적어
> 두었으니 참고해서 수동으로 입력하면 됩니다. 또한 **구조물 블록은
> Java/Bedrock 어느 쪽이든 레드스톤으로 자동 트리거되지 않고 클릭이
> 필요**하므로, 완전 자동 조립이 필요하다면 1번(함수) 방식을 쓰세요.

### CLI/GUI 옵션

- CLI: `buildstick input.schem out_pack --split 64`
- GUI: "큰 구조물을 조각내서 설치용 팩으로 만들기" 체크 후 조각 크기 입력

## 거울 반전 / 여러 재질로 된 표면 (라이브러리 함수, CLI 미노출)

아직 CLI/GUI에 옵션으로 노출하진 않았지만, 스크립트에서 바로 쓸 수 있는
함수 두 개가 있습니다:

- `buildstick.blockgrid.mirror_grid(grid, axis="x")`: 좌우(x축) 또는
  앞뒤(z축)로 거울 반전한 새 `BlockGrid`를 반환합니다.
- `buildstick.hollow.layered_shell(grid, ["재질1", "재질2", ...])`: 표면에서부터
  N번째 층까지 서로 다른 재질을 입히고, 그보다 안쪽은 전부 비웁니다
  (`hollow_grid`와 같은 BFS 기반 거리 계산이라 표면이 깨지지 않는다는
  보장이 동일하게 적용됩니다). 예를 들어 겉면은 청록색 스테인글라스,
  그 안쪽 한 겹은 회색 판유리로 마감하려면:

  ```python
  from buildstick.blockgrid import mirror_grid
  from buildstick.hollow import layered_shell

  grid = mirror_grid(grid, axis="x")
  grid = layered_shell(grid, ["minecraft:cyan_stained_glass", "minecraft:gray_stained_glass_pane"])
  ```

  `layered_shell`은 속이 빈 얇은 표면이 아니라 **꽉 찬 입체**를 넣어야
  의미가 있습니다(레이어를 깎아낼 두께가 있어야 하므로) — `.obj` 모델은
  `voxelize.fill_interior()`로 먼저 속을 채운 뒤에 적용하세요.

## 콘크리트 색깔 애드온 만들기: `buildstick-concrete-addon`

스키매틱 변환과는 별개로, 바닐라에 없는 색상의 콘크리트 블록을 원하는
개수만큼 담은 Bedrock 애드온(비헤이비어팩+리소스팩)을 생성하는 도구입니다.
바닐라 콘크리트는 16색뿐이라, 색상마다 커스텀 블록/아이템/텍스처/전리품
테이블을 만들어서 채워 넣습니다.

```bash
buildstick-concrete-addon out/concrete_100.mcaddon --count 100
```

- 출력 경로가 `.mcaddon`으로 끝나면 더블클릭(또는 모바일 공유)만으로
  바로 임포트되는 단일 파일 하나로 묶어줍니다.
- 그 외의 경로를 주면 `<namespace>_concrete_colors_bp` /
  `..._rp` 두 폴더를 그대로 생성합니다(`com.mojang/development_*_packs/`에
  복사해서 쓰기 좋음).
- `--count N` (기본 100): 생성할 색상 개수.
- `--namespace NS` (기본 `buildstick`): 블록/아이템 식별자 네임스페이스.
  예: `buildstick:concrete_001`.

색상은 HLS 색공간에서 색상(hue)×명도(lightness) 격자를 균등하게 나눠
뽑기 때문에, 크리에이티브 인벤토리에서 같은 계열 색이 옆으로 이어져
보입니다. 각 블록은 자기 자신을 드롭하는 전리품 테이블을 갖고 있어
서바이벌에서 캐도 정상적으로 회수됩니다. PNG 텍스처와 팩 아이콘까지
외부 의존성 없이 순수 Python으로 직접 인코딩합니다
(`src/buildstick/png_writer.py`).

### Python API로 사용하기

```python
from buildstick.concrete_addon import generate_addon, package_mcaddon

result = generate_addon("out", count=100, namespace="mycolors")
package_mcaddon(result.bp_dir, result.rp_dir, "out/mycolors.mcaddon")
```

## 워터로깅

Java의 `waterlogged=true` 속성은 Bedrock 구조물 포맷의 두 번째 블록
레이어(물 레이어)에 `minecraft:water` 항목을 채워 표현합니다. 워터로깅이
아닌 위치는 두 번째 레이어를 `-1`(변경 없음)로 둡니다.

## 구조물 크기 제한

`--split` 없이 단일 파일로 변환할 때는 전체 부피(가로x세로x세로)가
5천만 블록을 넘으면 변환을 거부합니다(비정상적으로 큰 입력이 메모리를
과도하게 잡아먹는 것을 막기 위한 안전장치일 뿐, Mojang이 정한 값은
아닙니다). 구조물 블록 UI 자체의 64x255x64 저장 한계에 맞춰 조각을
내고 싶다면 `--split 64`를 사용하세요.

## 테스트

```bash
pip install pytest
pytest
```

NBT 리더/라이터의 바이트 단위 정확성, `.schem`/`.schematic` 파서, 블록
매핑 규칙, `.mcstructure` 직렬화(팔레트 중복 제거, 인덱스 공식,
워터로깅 레이어), 조각내기(tiling), 설치용 팩 생성까지 전 구간을
커버하는 테스트가 포함되어 있습니다.

## 프로젝트 구조

```
src/buildstick/
  nbt.py                # 의존성 없는 NBT 리더/라이터 (양쪽 엔디안)
  varint.py             # Sponge 포맷의 LEB128 가변길이 정수 코덱
  blockgrid.py          # 포맷 무관 중간 표현 (BlockGrid)
  schem.py              # Sponge .schem v1/v2/v3 리더
  legacy_schematic.py   # 레거시 MCEdit .schematic 리더
  legacy_ids.py         # 레거시 숫자 ID -> 최신 Java 블록명 테이블
  block_mapping.py      # Java -> Bedrock 블록/상태 매핑 엔진
  bedrock_structure.py  # .mcstructure NBT 빌더/직렬화
  hollow.py             # 내부 비우기 + 다중 재질 표면(layered_shell) (BFS 기반, 표면 보존 보장)
  tiling.py             # 큰 BlockGrid를 조각(Tile)으로 분할
  installer.py          # 함수 설치용 + 구조물 블록 설치용 생성
  converter.py          # 포맷 감지 + 전체 변환 파이프라인 (+ 분할 모드)
  cli.py                # `buildstick` 커맨드
  gui.py                # `buildstick-gui` Tkinter 데스크톱 앱
  objmesh.py            # 최소한의 .obj 파서 (v/f만, 다각형은 팬 삼각분할)
  voxelize.py           # 메쉬 표면 복셀화 + 내부 채우기(flood fill)
  model_cli.py          # `buildstick-model` 커맨드 (.obj -> .mcstructure)
  png_writer.py          # 의존성 없는 최소 PNG 인코더 (RGB, 논-인터레이스)
  concrete_palette.py     # 콘크리트 색상 팔레트 생성 (HLS 색상x명도 격자)
  concrete_addon.py       # 콘크리트 색상 애드온(BP+RP) 빌더 + .mcaddon 패키징
  concrete_addon_cli.py   # `buildstick-concrete-addon` 커맨드
```

## 알려진 한계

- 블록 상태(방향 등)는 위에서 설명한 범위 밖에서는 기본값으로 처리됩니다.
- 엔티티, 인벤토리를 가진 블록 엔티티(상자 내용물 등)는 변환하지 않습니다
  (구조물 자체의 블록 형태만 옮깁니다).
- 레거시 `.schematic`은 자주 쓰이는 바닐라 블록 위주로만 지원합니다.
- Litematica `.litematic` 포맷은 아직 지원하지 않습니다.
- 구조물 블록 설치용의 NBT 자동 채움은 베스트 에포트입니다 (위 "큰 구조물
  쪼개서 설치하기" 섹션 참고).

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

## 사용법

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
Converted examples/demo.schem (2x2x2, 8 blocks, format=sponge-schem-v2) -> examples/demo.mcstructure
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

grid, mapper = convert("input.schem", "output.mcstructure")
print(mapper.summary())
```

## 지원 입력 포맷

| 포맷 | 확장자 | 상태 |
|---|---|---|
| Sponge Schematic v1/v2/v3 (WorldEdit, FAWE 등 최신 도구) | `.schem` | 기본 지원 대상. 블록 상태 문자열을 그대로 파싱합니다. |
| 레거시 MCEdit `.schematic` (1.12 이전, 숫자 블록 ID) | `.schematic` | 자주 쓰이는 바닐라 블록 위주로 지원 (`src/buildstick/legacy_ids.py`). 완전한 pre-flattening 테이블은 아닙니다. |

확장자가 없거나 알 수 없는 경우 파일 내용을 보고 자동으로 포맷을
판별합니다.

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

## 워터로깅

Java의 `waterlogged=true` 속성은 Bedrock 구조물 포맷의 두 번째 블록
레이어(물 레이어)에 `minecraft:water` 항목을 채워 표현합니다. 워터로깅이
아닌 위치는 두 번째 레이어를 `-1`(변경 없음)로 둡니다.

## 구조물 크기 제한

Bedrock 구조물/명령 한계에 맞춰 한 축이 512블록을 넘으면 변환을
거부합니다.

## 테스트

```bash
pip install pytest
pytest
```

NBT 리더/라이터의 바이트 단위 정확성, `.schem`/`.schematic` 파서, 블록
매핑 규칙, `.mcstructure` 직렬화(팔레트 중복 제거, 인덱스 공식,
워터로깅 레이어)까지 전 구간을 커버하는 테스트가 포함되어 있습니다.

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
  converter.py          # 포맷 감지 + 전체 변환 파이프라인
  cli.py                # `buildstick` 커맨드
```

## 알려진 한계

- 블록 상태(방향 등)는 위에서 설명한 범위 밖에서는 기본값으로 처리됩니다.
- 엔티티, 인벤토리를 가진 블록 엔티티(상자 내용물 등)는 변환하지 않습니다
  (구조물 자체의 블록 형태만 옮깁니다).
- 레거시 `.schematic`은 자주 쓰이는 바닐라 블록 위주로만 지원합니다.
- Litematica `.litematic` 포맷은 아직 지원하지 않습니다.

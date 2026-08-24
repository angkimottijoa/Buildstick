from buildstick.block_mapping import BlockMapper, CONFIDENCE_HANDLED, CONFIDENCE_PASSTHROUGH, CONFIDENCE_PLACEHOLDER, CONFIDENCE_OVERRIDE
from buildstick.blockgrid import JavaBlock


def test_simple_passthrough():
    mapper = BlockMapper()
    result = mapper.map(JavaBlock("minecraft:diamond_block"))
    assert result.block.name == "minecraft:diamond_block"
    assert result.confidence == CONFIDENCE_PASSTHROUGH


def test_name_exception():
    mapper = BlockMapper()
    result = mapper.map(JavaBlock("minecraft:grass_block"))
    assert result.block.name == "minecraft:grass"
    assert result.confidence == CONFIDENCE_HANDLED


def test_stairs_orientation():
    mapper = BlockMapper()
    result = mapper.map(JavaBlock("minecraft:oak_stairs", {"facing": "north", "half": "top", "shape": "straight"}))
    assert result.block.name == "minecraft:oak_stairs"
    assert result.block.states == {"weirdo_direction": 3, "upside_down_bit": True}
    assert result.confidence == CONFIDENCE_HANDLED


def test_waterlogged_flag_extracted():
    mapper = BlockMapper()
    result = mapper.map(JavaBlock("minecraft:oak_stairs", {"facing": "east", "half": "bottom", "waterlogged": "true"}))
    assert result.waterlogged is True


def test_log_axis():
    mapper = BlockMapper()
    result = mapper.map(JavaBlock("minecraft:oak_log", {"axis": "x"}))
    assert result.block.states == {"pillar_axis": "x"}


def test_slab_top_bottom():
    mapper = BlockMapper()
    bottom = mapper.map(JavaBlock("minecraft:stone_slab", {"type": "bottom"}))
    top = mapper.map(JavaBlock("minecraft:stone_slab", {"type": "top"}))
    assert bottom.block.states == {"top_slot_bit": False}
    assert top.block.states == {"top_slot_bit": True}


def test_door_states():
    mapper = BlockMapper()
    result = mapper.map(
        JavaBlock("minecraft:oak_door", {"facing": "west", "half": "upper", "open": "true", "hinge": "right"})
    )
    assert result.block.states == {
        "direction": 1,
        "open_bit": True,
        "upper_block_bit": True,
        "door_hinge_bit": True,
    }


def test_unresolved_legacy_placeholder():
    mapper = BlockMapper()
    block = JavaBlock("buildstick:unresolved_legacy_block", {"legacy_id": "999", "legacy_data": "0"})
    result = mapper.map(block)
    assert result.block.name == "minecraft:info_update"
    assert result.confidence == CONFIDENCE_PLACEHOLDER


def test_override_by_bare_name():
    mapper = BlockMapper({"minecraft:my_custom_block": {"name": "minecraft:barrel", "states": {"facing_direction": 1}}})
    result = mapper.map(JavaBlock("minecraft:my_custom_block", {"some": "prop"}))
    assert result.block.name == "minecraft:barrel"
    assert result.block.states == {"facing_direction": 1}
    assert result.confidence == CONFIDENCE_OVERRIDE


def test_override_by_exact_blockstate():
    mapper = BlockMapper({"minecraft:stone[variant=weird]": {"name": "minecraft:bedrock"}})
    hit = mapper.map(JavaBlock("minecraft:stone", {"variant": "weird"}))
    miss = mapper.map(JavaBlock("minecraft:stone", {"variant": "normal"}))
    assert hit.block.name == "minecraft:bedrock"
    assert miss.block.name == "minecraft:stone"


def test_mapping_is_cached_and_counted_once_per_key():
    mapper = BlockMapper()
    mapper.map(JavaBlock("minecraft:diamond_block"))
    mapper.map(JavaBlock("minecraft:diamond_block"))
    assert mapper.stats[CONFIDENCE_PASSTHROUGH] == 1


def test_trapdoor_uses_the_5_minus_direction_order_not_the_door_order():
    """Bedrock stores trapdoor facing as 5 - direction against PocketMine's
    Facing constants (north 2, south 3, west 4, east 5), which is a
    different order from the south/west/north/east one doors use."""
    mapper = BlockMapper()
    expected = {"east": 0, "west": 1, "south": 2, "north": 3}
    for facing, want in expected.items():
        r = mapper.map(JavaBlock("minecraft:iron_trapdoor", {"facing": facing, "open": "true"}))
        assert r.block.states["direction"] == want, facing
        assert r.block.states["open_bit"] is True

    # A door with the same facing must still use the door order, so the two
    # tables cannot silently be collapsed into one.
    door = mapper.map(JavaBlock("minecraft:oak_door", {"facing": "east"}))
    assert door.block.states["direction"] == 3

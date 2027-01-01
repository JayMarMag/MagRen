import json

import pytest

from magren.mapping import MappingConfigError, load_mapping


def test_load_mapping_merges_valid_config(tmp_path):
    config = tmp_path / "mapping.json"
    config.write_text(json.dumps({"jpeg": ".jpeg"}), encoding="utf-8")

    mapping = load_mapping(config)

    assert mapping["jpeg"] == ".jpeg"
    assert "png" in mapping


@pytest.mark.parametrize("value", ["jpg", "", "/tmp/x", ".."])
def test_load_mapping_rejects_invalid_extension(tmp_path, value):
    config = tmp_path / "mapping.json"
    config.write_text(json.dumps({"jpeg": value}), encoding="utf-8")

    with pytest.raises(MappingConfigError):
        load_mapping(config)

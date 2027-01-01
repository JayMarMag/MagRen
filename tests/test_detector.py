from magren.detector import _extract_label


def test_extract_label_supports_result_output_shape():
    data = [{"result": {"value": {"output": {"label": "JPEG"}}}}]
    assert _extract_label(data) == "JPEG"


def test_extract_label_supports_direct_shape():
    assert _extract_label({"label": "png"}) == "png"

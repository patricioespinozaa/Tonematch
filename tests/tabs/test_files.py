import pytest

from tonematch.tabs.files import TabReadError, read_tab


def test_reads_json_with_a_byte_order_mark(tmp_path):
    path = tmp_path / "tab.json"
    path.write_bytes(b'\xef\xbb\xbf{"title": "Ca\xc3\xb1\xc3\xb3n"}')
    assert read_tab(path) == {"title": "Cañón"}


@pytest.mark.parametrize(
    "content", [b"hola", b"", b'{"base_bpm": NaN}', b"\xff\xfe", b"[" * 100_000]
)
def test_what_is_not_json_is_an_error(tmp_path, content):
    path = tmp_path / "mi-tab.json"
    path.write_bytes(content)
    with pytest.raises(TabReadError, match=r"No se pudo leer mi-tab\.json: no es un JSON válido\."):
        read_tab(path)


def test_missing_file_is_an_error(tmp_path):
    with pytest.raises(TabReadError, match=r"No se pudo abrir nada\.json"):
        read_tab(tmp_path / "nada.json")

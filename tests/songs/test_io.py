import io as io_module
import json

import pytest

from tonematch.songs import io
from tonematch.songs.model import read_song


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv(io.DIR_VARIABLE, str(tmp_path / "songs"))
    return tmp_path / "songs"


def test_folder_argument_wins_over_the_variable(folder, monkeypatch):
    assert io.songs_dir("otra").name == "otra"
    assert io.songs_dir() == folder
    monkeypatch.delenv(io.DIR_VARIABLE)
    assert io.songs_dir() == io.DEFAULT_DIR


def test_create_uses_the_valid_template(folder):
    path = io.create_sheet("r-u-mine")
    assert path == folder / "r-u-mine.json"
    assert read_song(io.read_sheet(path))[1] == []


def test_create_does_not_overwrite(folder):
    path = io.create_sheet("r-u-mine")
    path.write_text("mía", encoding="utf-8")
    with pytest.raises(io.SongFileError, match="Ya existe una ficha r-u-mine"):
        io.create_sheet("r-u-mine")
    assert path.read_text(encoding="utf-8") == "mía"


@pytest.mark.parametrize("slug", ["", "R-U-Mine", "a b", "../x", "-a", "a--b", "canción"])
def test_create_rejects_bad_names(slug):
    with pytest.raises(io.SongFileError, match="no sirve como nombre"):
        io.create_sheet(slug)


def test_create_when_the_folder_is_a_file(folder):
    folder.write_text("")
    with pytest.raises(io.SongFileError):
        io.create_sheet("x")


def test_slug_and_path_targets(folder, tmp_path):
    assert io.sheet_path("loser") == folder / "loser.json"
    assert io.sheet_path(tmp_path / "loser.json") == tmp_path / "loser.json"


def test_names_from_the_list_can_be_opened(folder):
    folder.mkdir()
    path = folder / "My Song.json"
    path.write_text("{}")
    assert io.sheet_path("My Song") == io.sheet_path("My Song.json") == path


def test_read_problems_are_explained(tmp_path):
    with pytest.raises(io.SongFileError, match="No existe"):
        io.read_sheet(tmp_path / "no.json")
    bad = (b'{"a": 1,}', b"\xff\xfe\x00", b'{"a": 1, "a": 2}', b"[" * 100_000, b"1" * 5000)
    for content in bad:
        (tmp_path / "bad.json").write_bytes(content)
        with pytest.raises(io.SongFileError, match="bad.json"):
            io.read_sheet(tmp_path / "bad.json")


def test_read_accepts_a_windows_byte_order_mark(tmp_path):
    (tmp_path / "bom.json").write_text(json.dumps({"a": 1}), encoding="utf-8-sig")
    assert io.read_sheet(tmp_path / "bom.json") == {"a": 1}


def test_files_are_sorted_and_optional(folder):
    assert io.sheet_files() == []
    for slug in ("b", "a"):
        io.create_sheet(slug)
    assert [p.stem for p in io.sheet_files()] == ["a", "b"]


def test_save_keeps_a_backup_and_the_layout(folder):
    path = io.create_sheet("x")
    before = path.read_text(encoding="utf-8")
    data = io.read_sheet(path)
    data["title"] = "Canción nueva"
    backup = io.save_sheet(path, data)
    assert backup.read_text(encoding="utf-8") == before
    assert io.read_sheet(path) == data
    text = path.read_text(encoding="utf-8")
    assert '"tuning": ["E", "A", "D", "G", "B", "E"]' in text
    assert max(map(len, text.splitlines())) <= 110
    assert [p.name for p in io.sheet_files()] == ["x.json"]
    assert sorted(p.name for p in folder.iterdir()) == ["x.json", "x.json.bak"]


def test_save_explains_a_failure(tmp_path):
    with pytest.raises(io.SongFileError, match="No se pudo guardar"):
        io.save_sheet(tmp_path / "falta.json", {})


def test_text_that_cannot_be_saved(folder):
    path = io.create_sheet("x")
    path.write_text('{"title": "Beyonc\\ud83c"}')
    with pytest.raises(io.SongFileError, match="no parece una ficha"):
        io.read_sheet(path)
    with pytest.raises(UnicodeEncodeError):
        io.save_sheet(path, {"title": "\ud83c"})
    assert not list(folder.glob("*.tmp"))


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("R U Mine?", "r-u-mine"),
        ("Canción de Otoño", "cancion-de-otono"),
        ("Don't Stop", "dont-stop"),
        ("  ¿?  ", ""),
        ("夜に", ""),
        ("a" * 200, "a" * io.MAX_SLUG),
    ],
)
def test_slug_for_a_title(title, slug):
    assert io.slug_for(title) == slug


def test_create_with_fields_keeps_the_rest_of_the_template():
    path = io.create_sheet("loser", fields={"title": "Loser", "artist": "Tame Impala"})
    data = io.read_sheet(path)
    template = io.read_sheet(io.create_sheet("x"))
    assert (data["title"], data["artist"]) == ("Loser", "Tame Impala")
    assert data["patches"] == template["patches"]


def test_failed_creation_does_not_block_the_name(folder, monkeypatch):
    class FullDisk(io_module.BytesIO):
        def write(self, _):
            raise OSError("No space left on device")

    real_open = io.Path.open

    def open_full(self, mode="r", **options):
        if mode != "xb":
            return real_open(self, mode, **options)
        self.touch()
        return FullDisk()

    with monkeypatch.context() as patch:
        patch.setattr(io.Path, "open", open_full)
        with pytest.raises(io.SongFileError, match="No se pudo crear"):
            io.create_sheet("loser")
    assert io.create_sheet("loser") == folder / "loser.json"

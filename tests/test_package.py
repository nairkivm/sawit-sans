import io
import zipfile

import pytest
from fontTools.ttLib import TTFont

from bakom_sans.build import PARODY_NOTICE, save
from bakom_sans.package import make_package
from bakom_sans.speed import make_texts
from conftest import build_prototype


@pytest.fixture(scope="module")
def fonts(tmp_path_factory):
    return save(*build_prototype(), tmp_path_factory.mktemp("dist"))


def test_package_contents(fonts, tmp_path):
    path = make_package(fonts, tmp_path)
    with zipfile.ZipFile(path) as archive:
        files = {name.split("/")[1]: archive.read(name) for name in archive.namelist()}
        assert {name.split("/")[0] for name in archive.namelist()} == {path.stem}
    assert set(files) == {"BakomSans.ttf", "BakomSans.woff2", "OFL.txt", "README.txt"}
    for name in ("BakomSans.ttf", "BakomSans.woff2"):
        assert TTFont(io.BytesIO(files[name]))["name"].getDebugName(1) == "Bakom Sans"
    assert b"SIL OPEN FONT LICENSE Version 1.1" in files["OFL.txt"]
    assert PARODY_NOTICE in files["README.txt"].decode("utf-8")


def test_package_is_reproducible(fonts, tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    first, second = (make_package(fonts, tmp_path / d).read_bytes() for d in "ab")
    assert first == second


def test_speed_texts_have_exact_length_and_differ():
    texts = make_texts(["Pemerintah lambat", "Menteri tidak becus!"], rounds=3, words=50)
    assert [len(t.split()) for t in texts] == [50] * 3
    assert len(set(texts)) == 3

"""Membuat font, lalu membungkusnya ke dist/BakomSans-<versi>.zip.

Pakai: python -m bakom_sans.package
"""

import zipfile

from . import build
from .build import FILE_NAME, ROOT, SOURCE, VERSION

README = ROOT / "package" / "README.txt"
# Tanggal tetap supaya isi zip selalu sama untuk font yang sama.
TIMESTAMP = (1980, 1, 1, 0, 0, 0)


def make_package(fonts, out):
    folder = f"{FILE_NAME}-{VERSION}"
    path = out / f"{folder}.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for source in (*fonts, SOURCE.parent / "OFL.txt", README):
            info = zipfile.ZipInfo(f"{folder}/{source.name}", TIMESTAMP)
            info.external_attr = 0o644 << 16
            archive.writestr(info, source.read_bytes(), zipfile.ZIP_DEFLATED)
    return path


def main():
    # Font dibuat ulang supaya paket tidak pernah berisi font lama.
    path = make_package(build.main(), ROOT / "dist")
    print(f"{path}: {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()

import sys
from pathlib import Path

import pytest
import yaml

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import unity_meta  # noqa: E402


@pytest.mark.parametrize("name, importer", [
    ("Hero.png", "TextureImporter"),
    ("Photo.jpg", "TextureImporter"),
    ("Photo.jpeg", "TextureImporter"),
    ("Skybox.tga", "TextureImporter"),
    ("Layered.psd", "TextureImporter"),
    ("Scan.tif", "TextureImporter"),
    ("Scan.tiff", "TextureImporter"),
    ("Sky.exr", "TextureImporter"),
    ("UPPER.PNG", "TextureImporter"),
    ("Red.mat", "NativeFormatImporter"),
    ("Enemy.prefab", "PrefabImporter"),
    ("Main.unity", "DefaultImporter"),
])
def test_meta_uses_importer_for_suffix(tmp_path, name, importer):
    assets = tmp_path / "Assets"
    assets.mkdir()
    asset = assets / name
    asset.touch()

    meta = yaml.safe_load(unity_meta.meta_text(asset, assets))

    assert meta["fileFormatVersion"] == 2
    assert meta["guid"] == unity_meta.guid_for(name)
    assert set(meta) == {"fileFormatVersion", "guid", importer}
    assert meta[importer]["externalObjects"] == {}


def test_material_meta_points_at_material_object(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    material = assets / "Red.mat"
    material.touch()

    meta = yaml.safe_load(unity_meta.meta_text(material, assets))

    # 2100000 is the file ID Unity gives the Material object inside a .mat file.
    assert meta["NativeFormatImporter"]["mainObjectFileID"] == 2100000


def test_texture_meta_has_default_import_settings(tmp_path):
    assets = tmp_path / "Assets"
    assets.mkdir()
    texture = assets / "Hero.png"
    texture.touch()

    importer = yaml.safe_load(unity_meta.meta_text(texture, assets))["TextureImporter"]

    assert importer["textureType"] == 0
    assert importer["spriteMode"] == 0
    assert importer["mipmaps"]["enableMipMap"] == 1
    assert importer["spritePivot"] == {"x": 0.5, "y": 0.5}
    assert importer["platformSettings"][0]["buildTarget"] == "DefaultTexturePlatform"
    assert importer["spriteSheet"]["nameFileIdTable"] == {}


def test_fix_writes_texture_and_prefab_metas(tmp_path):
    assets = tmp_path / "Assets"
    (assets / "Art").mkdir(parents=True)
    (assets / "Art.meta").write_text(unity_meta.meta_text(assets / "Art", assets), encoding="utf-8")
    (assets / "Art" / "Hero.png").touch()
    (assets / "Art" / "Enemy.prefab").touch()

    assert unity_meta.main(["--assets", str(assets), "--fix", "--quiet"]) == 0

    png_meta = yaml.safe_load((assets / "Art" / "Hero.png.meta").read_text(encoding="utf-8"))
    prefab_meta = yaml.safe_load((assets / "Art" / "Enemy.prefab.meta").read_text(encoding="utf-8"))
    assert "TextureImporter" in png_meta
    assert "PrefabImporter" in prefab_meta

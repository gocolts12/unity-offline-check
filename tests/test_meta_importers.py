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
    ("Walk.anim", "NativeFormatImporter"),
    ("Hero.controller", "NativeFormatImporter"),
    ("Body.ttf", "TrueTypeFontImporter"),
    ("Title.otf", "TrueTypeFontImporter"),
    ("Music.mp3", "AudioImporter"),
    ("Hero.FBX", "ModelImporter"),
    ("Prop.obj", "ModelImporter"),
    ("Scene.blend", "ModelImporter"),
    ("Surface.shadergraph", "ScriptedImporter"),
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


@pytest.mark.parametrize("name, file_id", [
    ("Settings.asset", 11400000),
    ("Red.mat", 2100000),
    ("Walk.anim", 7400000),
    ("Hero.controller", 9100000),
])
def test_native_meta_points_at_main_object(tmp_path, name, file_id):
    assets = tmp_path / "Assets"
    assets.mkdir()
    asset = assets / name
    asset.touch()

    meta = yaml.safe_load(unity_meta.meta_text(asset, assets))

    assert meta["NativeFormatImporter"]["mainObjectFileID"] == file_id


@pytest.mark.parametrize("name", ["Body.ttf", "Title.OTF"])
def test_font_meta_has_dynamic_font_defaults(tmp_path, name):
    font = tmp_path / name
    font.touch()

    importer = yaml.safe_load(unity_meta.meta_text(font, tmp_path))["TrueTypeFontImporter"]

    assert importer["fontSize"] == 16
    assert importer["forceTextureCase"] == -2
    assert importer["includeFontData"] == 1
    assert importer["fallbackFontReferences"] == []


def test_model_meta_keeps_source_units(tmp_path):
    model = tmp_path / "Prop.obj"
    model.touch()

    importer = yaml.safe_load(unity_meta.meta_text(model, tmp_path))["ModelImporter"]

    assert importer["meshes"]["globalScale"] == 1
    assert importer["meshes"]["useFileUnits"] == 1
    assert importer["internalIDToNameTable"] == []


def test_shader_graph_meta_references_package_importer(tmp_path):
    graph = tmp_path / "Surface.shadergraph"
    graph.touch()

    assert unity_meta.main(["--assets", str(tmp_path), "--fix", "--quiet"]) == 0

    meta = yaml.safe_load((tmp_path / "Surface.shadergraph.meta").read_text(encoding="utf-8"))
    assert meta["ScriptedImporter"]["script"] == {
        "fileID": 11500000, "guid": "625f186215c104763be7675aa2d941aa", "type": 3,
    }


def test_fix_writes_mp3_with_default_audio_settings(tmp_path):
    (tmp_path / "Music.mp3").touch()

    assert unity_meta.main(["--assets", str(tmp_path), "--fix", "--quiet"]) == 0

    meta = yaml.safe_load((tmp_path / "Music.mp3.meta").read_text(encoding="utf-8"))
    importer = meta["AudioImporter"]
    assert importer["defaultSettings"]["sampleRateSetting"] == 0
    assert importer["defaultSettings"]["compressionFormat"] == 1
    assert importer["platformSettingOverrides"] == {}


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

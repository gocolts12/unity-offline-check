import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN = ROOT / "scripts" / "offline_unity_compile" / "generate_projects.py"
STUBS = ROOT / "scripts" / "offline_unity_compile"


def test_generate_projects_includes_unity_mathematics_stub(tmp_path):
    project = tmp_path / "UnityProj"
    scripts = project / "Assets" / "Scripts"
    scripts.mkdir(parents=True)
    (scripts / "MathConsumer.asmdef").write_text(
        json.dumps({"name": "MathConsumer", "references": ["Unity.Mathematics"]}),
        encoding="utf-8",
    )
    (scripts / "MathConsumer.cs").write_text(
        "using Unity.Mathematics;\n"
        "public class MathConsumer {\n"
        "    public float3 Step(float3 a, float3 b) => math.normalize(a + b);\n"
        "}\n",
        encoding="utf-8",
    )

    cache = tmp_path / "cache"
    (cache / "Managed" / "UnityEngine").mkdir(parents=True)
    out = tmp_path / "out"

    proc = subprocess.run(
        [
            sys.executable,
            str(GEN),
            "--project",
            str(project),
            "--cache",
            str(cache),
            "--out",
            str(out),
            "--stubs",
            str(STUBS),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr

    math_csproj = out / "editor" / "proj" / "Unity.Mathematics" / "Unity.Mathematics.csproj"
    assert math_csproj.exists()
    assert "UnityMathematicsStub.cs" in math_csproj.read_text(encoding="utf-8")

    consumer_csproj = out / "editor" / "proj" / "MathConsumer" / "MathConsumer.csproj"
    assert consumer_csproj.exists()
    assert str(math_csproj) in consumer_csproj.read_text(encoding="utf-8")

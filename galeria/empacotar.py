"""Recria o HTML autônomo com o visualizador e os arquivos do acervo."""

from base64 import b64encode
import json
from pathlib import Path
import shutil
import subprocess

GALLERY = Path(__file__).resolve().parent


def bundle_javascript():
    npx = shutil.which("npx")
    if not npx:
        raise SystemExit("Instale o Node.js com npm para empacotar a galeria.")
    bundle = subprocess.run(
        [npx, "--yes", "esbuild@0.25.10", "galeria.js", "--bundle", "--minify",
         "--format=iife", "--legal-comments=inline",
         "--alias:three=./vendor/three/build/three.module.js"],
        cwd=GALLERY, check=True, stdout=subprocess.PIPE, encoding="utf-8",
    )
    return bundle.stdout


def main():
    models = GALLERY / "modelos"
    sources = {
        "victor": ("personagens", {"glb": "victor.glb", "blend": "victor.blend", "png": "victor.png"}),
        "severino": ("personagens", {
            "glb": "severino-galeria.glb",
            "blend": "severino-v2.blend",
            "png": "severino-referencia.png",
        }),
        "sala-ti": ("cenarios", {"glb": "sala-ti.glb", "blend": "sala-ti.blend", "png": "sala-ti.png"}),
    }
    files = {
        name: {
            suffix: {
                "name": filename,
                "data": b64encode((models / category / name / filename).read_bytes()).decode("ascii"),
            }
            for suffix, filename in assets.items()
        }
        for name, (category, assets) in sources.items()
    }
    html = (GALLERY / "index.template.html").read_text(encoding="utf-8")
    license_text = (GALLERY / "vendor" / "three" / "LICENSE").read_text(encoding="utf-8")
    html = html.replace("/* GALERIA_CSS */", (GALLERY / "galeria.css").read_text(encoding="utf-8"))
    html = html.replace("/* GALERIA_ARQUIVOS */", json.dumps(files, separators=(",", ":")))
    html = html.replace("/* GALERIA_JS */", f"/*\n{license_text}\n*/\n{bundle_javascript()}")
    destination = GALLERY / "index.html"
    destination.write_text(html, encoding="utf-8", newline="\n")
    print(f"{destination.name} ({destination.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()

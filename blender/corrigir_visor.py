"""Corrige a posição de repouso da sobrancelha no GLB fornecido."""

import json
from pathlib import Path
import struct

DIRECTORY = Path(__file__).resolve().parents[1] / "galeria/modelos/personagens/severino"


def main():
    original = (DIRECTORY / "severino-animado.glb").read_bytes()
    magic, version, length, json_size, chunk = struct.unpack_from("<4s4I", original)
    if (magic, version, length, chunk) != (b"glTF", 2, len(original), 0x4E4F534A):
        raise ValueError("Esperado um arquivo GLB 2.0.")

    model = json.loads(original[20:20 + json_size])
    nodes = {node.get("name"): node for node in model["nodes"]}
    x, y, z = nodes["OLED_Brow_L"]["translation"]
    nodes["OLED_Brow_R"]["translation"] = [-x, y, z]

    contents = json.dumps(model, separators=(",", ":")).encode("utf-8")
    contents += b" " * (-len(contents) % 4)
    remainder = original[20 + json_size:]
    header = struct.pack("<4s4I", magic, version, 20 + len(contents) + len(remainder), len(contents), chunk)
    (DIRECTORY / "severino-galeria.glb").write_bytes(header + contents + remainder)


if __name__ == "__main__":
    main()

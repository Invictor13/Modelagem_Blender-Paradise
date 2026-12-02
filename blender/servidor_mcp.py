"""Servidor MCP stdio com os geradores do laboratório."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
GALLERY = HERE.parent / "galeria" / "modelos"
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
CHARACTERS = ("victor", "severino")
TOOL = {
    "name": "gerar_personagem",
    "description": "Gera a cena .blend, o modelo web .glb e a prévia PNG de Victor ou Severino no Blender.",
    "inputSchema": {
        "type": "object",
        "properties": {"personagem": {"type": "string", "enum": list(CHARACTERS)}},
        "required": ["personagem"],
        "additionalProperties": False,
    },
}
SCENE_TOOL = {
    "name": "gerar_cenario",
    "description": "Gera a Sala de TI como cena .blend, modelo web .glb e prévia PNG no Blender.",
    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
}


def find_blender():
    override = os.environ.get("PARADISE_BLENDER")
    if override:
        return override
    executable = shutil.which("blender")
    if executable:
        return executable
    programs = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
    installed = sorted((programs / "Blender Foundation").glob("Blender */blender.exe"), reverse=True)
    if not installed:
        raise FileNotFoundError("Configure PARADISE_BLENDER com o caminho do executável do Blender.")
    return str(installed[0])


def generate(name, category, script, arguments):
    destination = GALLERY / category / name
    destination.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".geracao-", dir=destination) as staging:
        output = Path(staging)
        process = subprocess.run(
            [find_blender(), "--background", "--factory-startup", "--threads", "6",
             "--python-exit-code", "1", "--python", str(HERE / script),
             "--", *arguments, str(output)],
            cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace", timeout=300, check=False,
        )
        files = [f"{name}.{extension}" for extension in ("blend", "glb", "png")]
        if process.returncode or any(not (output / file).is_file() for file in files):
            raise RuntimeError(process.stdout[-4500:])
        for file in files:
            (output / file).replace(destination / file)
    return "Gerados pelo Blender: " + ", ".join(files)


def dispatch(method, params):
    if method == "initialize":
        requested = params.get("protocolVersion")
        return {
            "protocolVersion": requested if requested in VERSIONS else VERSIONS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "paradise-blender", "version": "0.1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL, SCENE_TOOL]}
    if method == "tools/call":
        arguments = params.get("arguments", {})
        tool = params.get("name")
        try:
            if tool == TOOL["name"]:
                if set(arguments) != {"personagem"} or arguments["personagem"] not in CHARACTERS:
                    raise ValueError("Use personagem = victor ou severino.")
                name = arguments["personagem"]
                result = generate(name, "personagens", "gerar_personagens.py", [name])
            elif tool == SCENE_TOOL["name"]:
                if arguments:
                    raise ValueError("A ferramenta gerar_cenario não recebe argumentos.")
                result = generate("sala-ti", "cenarios", "gerar_sala_ti.py", [])
            else:
                raise ValueError("Ferramenta desconhecida.")
            return {"content": [{"type": "text", "text": result}]}
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            return {"isError": True, "content": [{"type": "text", "text": str(error)}]}
    raise LookupError("Método desconhecido.")


def main():
    for line in sys.stdin:
        response = {"jsonrpc": "2.0", "id": None}
        try:
            message = json.loads(line)
            if "id" not in message:
                continue
            response["id"] = message["id"]
            response["result"] = dispatch(message["method"], message.get("params", {}))
        except json.JSONDecodeError:
            response["error"] = {"code": -32700, "message": "JSON inválido."}
        except LookupError as error:
            response["error"] = {"code": -32601, "message": str(error)}
        except (KeyError, TypeError, ValueError) as error:
            response["error"] = {"code": -32602, "message": str(error)}
        print(json.dumps(response, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()

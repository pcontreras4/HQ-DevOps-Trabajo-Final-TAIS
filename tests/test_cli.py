"""Interfaz de línea de comandos usada por los workflows."""
import json

from hqdevops.__main__ import main


def test_cli_ejecutar_ci(tmp_path, capsys):
    assert main(["ejecutar", "--escala", "ci", "--salida", str(tmp_path)]) == 0
    salida = json.loads(capsys.readouterr().out)
    assert salida["mejor_es_optimo"] and salida["puertas"]["aprobado"]


def test_cli_deriva_ci_pasa(tmp_path):
    destino = tmp_path / "deriva.json"
    assert main(["deriva", "--escala", "ci", "--salida", str(destino)]) == 0
    d = json.loads(destino.read_text())
    assert d["veredicto"] == "pasa" and len(d["resultados"]) == 3

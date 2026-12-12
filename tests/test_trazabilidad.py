"""RNF-05: la trazabilidad entre el cap. 4, los ADR, los requisitos y el código se comprueba
automáticamente, para que la documentación no se desincronice del pipeline."""
import re

import yaml

from hqdevops import flujo

FASES_CAP4 = {
    # 4.3.2 envolvente (8), 4.3.3 workflow (6), 4.3.4 circuito (8), 4.3.5 operaciones (5) = 27
    *(f"4.3.2.{i}" for i in range(1, 9)),
    *(f"4.3.3.{i}" for i in range(1, 7)),
    *(f"4.3.4.{i}" for i in range(1, 9)),
    *(f"4.3.5.{i}" for i in range(1, 6)),
}


def test_matriz_cubre_las_27_fases(raiz):
    texto = (raiz / "docs" / "03_trazabilidad_cap4_devops.md").read_text(encoding="utf-8")
    filas = set(re.findall(r"^\|\s*(4\.3\.[2-5]\.\d)\s*\|", texto, flags=re.M))
    assert filas == FASES_CAP4, sorted(FASES_CAP4 ^ filas)


def test_fases_de_las_etapas_existen_en_el_capitulo():
    for eid, (_, _, fases, _) in flujo.ETAPAS.items():
        assert set(fases) <= FASES_CAP4, eid


def test_adr_citados_existen(raiz):
    archivos = {p.name[:4] for p in (raiz / "docs" / "adr").glob("0*.md")}
    for _, (_, _, _, adrs) in flujo.ETAPAS.items():
        for a in adrs:
            assert a.removeprefix("ADR-") in archivos, a


def test_requisitos_de_las_puertas_existen(raiz, evidencia_ci):
    texto = (raiz / "docs" / "01_requisitos.md").read_text(encoding="utf-8")
    definidos = set(re.findall(r"^\|\s*(R(?:F|NF)-\d+[a-z]?)\s*\|", texto, flags=re.M))
    usados = {d["requisito"] for d in evidencia_ci["puertas_calidad"]["detalle"]}
    assert usados <= definidos, usados - definidos


def test_umbral_de_ar_coincide_con_el_requisito(raiz):
    pol = yaml.safe_load((raiz / "config" / "politicas.yaml").read_text(encoding="utf-8"))
    umbral = pol["puertas_calidad"]["ci"]["ratio_esperado_min"]
    texto = (raiz / "docs" / "01_requisitos.md").read_text(encoding="utf-8")
    fila = next(linea for linea in texto.splitlines() if linea.startswith("| RNF-01c"))
    assert f"{umbral:.2f}".replace(".", ",") in fila

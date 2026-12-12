"""4.3.5.1 y 4.3.5.2: el modelo de topología es coherente con lo que realmente se despliega."""
import re
import subprocess
import sys

import yaml

RELACIONES = {"hostedOn", "connectsTo", "dependsOn"}


def _topologia(raiz):
    return yaml.safe_load((raiz / "deploy" / "topologia.yaml").read_text(encoding="utf-8"))["nodos"]


def test_relaciones_validas_y_destinos_existentes(raiz):
    nodos = _topologia(raiz)
    for nombre, n in nodos.items():
        for rel in n["relaciones"]:
            (tipo, destino), = rel.items()
            assert tipo in RELACIONES, (nombre, tipo)
            assert destino in nodos, (nombre, destino)


def test_hostedon_es_aciclico_y_termina_en_el_motor(raiz):
    nodos = _topologia(raiz)
    host = {k: next((r["hostedOn"] for r in n["relaciones"] if "hostedOn" in r), None) for k, n in nodos.items()}
    for inicio in ("api_rest", "nucleo_hqdevops"):
        visto, actual = set(), inicio
        while host[actual] is not None:
            assert actual not in visto, "ciclo hostedOn"
            visto.add(actual)
            actual = host[actual]
        assert actual == "motor_docker"


def test_coherente_con_dockerfile_y_compose(raiz):
    nodos = _topologia(raiz)
    docker = (raiz / "Dockerfile").read_text(encoding="utf-8")
    compose = yaml.safe_load((raiz / "docker-compose.yml").read_text(encoding="utf-8"))
    base = re.search(r"^FROM\s+(\S+)", docker, flags=re.M).group(1)
    assert nodos["contenedor"]["propiedades"]["imagen_base"] == base
    assert nodos["contenedor"]["propiedades"]["servicio_compose"] in compose["services"]
    puerto = nodos["api_rest"]["propiedades"]["puerto"]
    assert f"{puerto}:{puerto}" in compose["services"]["hqdevops"]["ports"]
    assert "3.12" in base and nodos["runtime_python"]["propiedades"]["version"] == "3.12"


def test_qiskit_de_la_topologia_coincide_con_requirements(raiz):
    req = (raiz / "requirements.txt").read_text(encoding="utf-8")
    assert f"qiskit=={_topologia(raiz)['nucleo_hqdevops']['propiedades']['qiskit']}" in req


def test_topologia_no_contiene_secretos(raiz):
    ibm = _topologia(raiz)["ibm_quantum"]["propiedades"]
    assert ibm["token"] == {"secreto": "IBM_QUANTUM_TOKEN"}
    assert ibm["instancia"] == {"secreto": "IBM_QUANTUM_INSTANCE"}


def test_escaneo_de_secretos_limpio(raiz):
    r = subprocess.run([sys.executable, "scripts/escanear_secretos.py"], cwd=raiz, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_escaneo_detecta_un_secreto_plantado(raiz):
    """Control positivo: el escáner debe reconocer un CRN y un token literales falsos."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("esc", raiz / "scripts" / "escanear_secretos.py")
    esc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(esc)
    crn_falso = "crn:v1:bluemix:public:quantum-computing:us-east:a/" + "0" * 32 + ":" + "1" * 8 + "-" + "2" * 4 + "-" + "3" * 4 + "-" + "4" * 4 + "-" + "5" * 12
    token_falso = 'token = "' + "A" * 44 + '"'
    assert esc.PATRONES["CRN de instancia IBM"].search(crn_falso)
    assert esc.PATRONES["token literal"].search(token_falso)

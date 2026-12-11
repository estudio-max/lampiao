"""Leitores de progresso do Spec Kit e do Taskmaster, e a precedência na ordem do config."""

import json

import pytest

from lampiao import coleta, painel
from lampiao.fontes import progresso
from tests.conftest import cfg_para, escrever

TASKS_SK = """# Tasks
- [X] T001 Create project structure
- [ ] T012 [P] [US1] Create model in src/models/x.py
- [x] T013 Escrever testes
"""


def _speckit(pasta, specify=True):
    if specify:
        (pasta / ".specify").mkdir(parents=True)
    escrever(pasta / "specs" / "002-b" / "tasks.md", "- [ ] T001 a\n- [ ] T002 b\n")
    escrever(pasta / "specs" / "001-a" / "tasks.md", TASKS_SK)
    escrever(pasta / "specs" / "003-sem-tasks" / "spec.md", "x")


def _coletar(pasta, **extra):
    projs = [{"pasta": str(pasta)}]
    progresso.coletar(cfg_para(pasta.parent, **extra), projs)
    return projs[0]["progresso"]


def test_speckit_soma_features_ordenadas(tmp_path):
    p = tmp_path / "p"
    _speckit(p)
    assert _coletar(p) == {
        "concluido": 2,
        "pendente": 3,
        "bloqueado": 0,
        "features": [
            {"nome": "001-a", "concluido": 2, "pendente": 1},
            {"nome": "002-b", "concluido": 0, "pendente": 2},
        ],
        "fonte": "speckit",
    }


def test_speckit_sem_specify_nao_conta(tmp_path):
    p = tmp_path / "p"
    _speckit(p, specify=False)
    assert _coletar(p) is None


def test_speckit_sem_tasks_nao_conta(tmp_path):
    p = tmp_path / "p"
    (p / ".specify").mkdir(parents=True)
    escrever(p / "specs" / "001" / "spec.md", "x")
    assert _coletar(p) is None


def _tm(pasta, dados):
    escrever(pasta / ".taskmaster" / "tasks" / "tasks.json", dados if isinstance(dados, str) else json.dumps(dados))


TAREFAS = [
    {"id": 1, "status": "done", "subtasks": [{"id": 1, "status": "pending"}]},
    {"id": 2, "status": "COMPLETED"},
    {"id": 3, "status": "pending"},
    {"id": 4, "status": "in-progress"},
    {"id": 5},
    {"id": 6, "status": "Blocked"},
    {"id": 7, "status": "cancelled"},
    {"id": 8, "status": "canceled"},
    {"id": 9, "status": "deferred"},
]


def test_taskmaster_formato_simples(tmp_path):
    p = tmp_path / "p"
    _tm(p, {"tasks": TAREFAS})
    assert _coletar(p) == {"concluido": 2, "pendente": 4, "bloqueado": 1, "fonte": "taskmaster"}


def test_taskmaster_com_etiquetas_usa_master(tmp_path):
    p = tmp_path / "p"
    _tm(p, {"master": {"tasks": TAREFAS[:2], "metadata": {}}, "outra": {"tasks": [{"status": "pending"}]}})
    assert _coletar(p)["concluido"] == 2 and _coletar(p)["pendente"] == 0


def test_taskmaster_com_etiquetas_sem_master_soma_todas(tmp_path):
    p = tmp_path / "p"
    _tm(p, {"a": {"tasks": [{"status": "done"}]}, "b": {"tasks": [{"status": "pending"}, {"status": "blocked"}]}})
    assert _coletar(p) == {"concluido": 1, "pendente": 1, "bloqueado": 1, "fonte": "taskmaster"}


@pytest.mark.parametrize(
    "texto", ["{nao e json", "[]", '{"tasks": 3}', '{"a": 1}', '{"tasks": [1]}', '{"a": {"tasks": 1}}']
)
def test_taskmaster_invalido_levanta_valueerror(tmp_path, texto):
    arq = tmp_path / "tasks.json"
    arq.write_text(texto, encoding="utf-8")
    with pytest.raises(ValueError):
        progresso.ler_taskmaster(arq)


def test_taskmaster_invalido_vira_erro_da_fonte(tmp_path):
    raiz = tmp_path / "projetos"
    _tm(raiz / "p", "{quebrado")
    st = coleta.montar(cfg_para(raiz))
    assert "erro" in st["fontes"]["progresso"]


def test_precedencia_segue_progresso_ordem(tmp_path):
    p = tmp_path / "p"
    _speckit(p)
    _tm(p, {"tasks": [{"status": "done"}]})
    escrever(p / "STEPS.md", "- [ ] x\n")
    assert _coletar(p)["fonte"] == "speckit"  # ordem padrão
    assert _coletar(p, progresso_ordem=["taskmaster", "speckit"])["fonte"] == "taskmaster"
    assert _coletar(p, progresso_ordem=["STEPS.md", "speckit"])["fonte"] == "STEPS.md"
    assert _coletar(p, progresso_ordem=["openspec", "STEPS.md"])["fonte"] == "STEPS.md"


def test_painel_lista_features_e_schema_valida(tmp_path):
    p = tmp_path / "projetos" / "p"
    _speckit(p)
    st = coleta.montar(cfg_para(tmp_path / "projetos"))
    assert "001-a: 2 de 3" in painel.gerar(st)
    jsonschema = pytest.importorskip("jsonschema")
    import json as _j
    from importlib import resources

    schema = _j.loads(resources.files("lampiao").joinpath("schema/status-v2.json").read_text(encoding="utf-8"))
    jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)

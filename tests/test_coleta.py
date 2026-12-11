import json
import os
import subprocess
import sys

import pytest

from lampiao import __main__ as cli
from lampiao import coleta, sanear
from lampiao.fontes import progresso
from tests.conftest import cfg_para, escrever


def test_montar_na_fixture(raiz):
    st = coleta.montar(cfg_para(raiz))
    assert st["versao"] == 2 and st["fontes"] == {"projetos": "ok", "progresso": "ok", "worktrees": "ok"}
    assert "hostname" not in st and st["duracao_s"] >= 0
    por = {p["id"]: p for p in st["projetos"]}
    assert set(por) == {"app-a", "site-b", "repo-c", "repo-c-suja", "repo-c-limpa"}  # sem node_modules nem .oculta
    a = por["app-a"]
    assert a["git"]["sujo"] == 2 and a["git"]["branch"] == "main" and a["git"]["a_frente"] == 0
    assert a["progresso"] == {"concluido": 2, "pendente": 1, "bloqueado": 1, "fonte": "STEPS.md"}
    assert a["descricao"] == "Aplicativo de exemplo para os testes do Lampião."
    assert por["site-b"]["git"] is None and por["site-b"]["tipo"] == "site"
    assert por["site-b"]["progresso"] == {"concluido": 1, "pendente": 2, "bloqueado": 0, "fonte": "TODO.md"}
    assert por["repo-c"]["progresso"] is None and por["repo-c"]["worktree_de"] is None
    assert por["repo-c-suja"]["worktree_de"] == "repo-c" and por["repo-c-suja"]["git"]["sujo"] == 1
    w = st["worktrees"]["repo-c"]
    estados = {i["pasta"]: i["estado"] for i in w["itens"]}
    assert estados == {"repo-c": "P", "repo-c-suja": "A", "repo-c-limpa": "B"} and w["erro"] is None
    assert {(a["chave"], a["gravidade"]) for a in st["acoes"]} == {
        ("git-sujo:app-a", "info"),
        ("passos-bloqueados:app-a", "aviso"),
        ("worktrees-a:repo-c", "aviso"),
        ("worktrees-b:repo-c", "aviso"),
    }


def test_fonte_que_levanta_vira_erro_e_acao(raiz, monkeypatch):
    def quebra(cfg, projs):
        raise RuntimeError("falhou de propósito")

    monkeypatch.setattr(progresso, "coletar", quebra)
    st = coleta.montar(cfg_para(raiz))
    assert st["fontes"]["progresso"] == {"erro": "RuntimeError: falhou de propósito"}
    assert st["fontes"]["projetos"] == "ok" and len(st["projetos"]) == 5  # a coleta continua
    assert all(p["progresso"] is None for p in st["projetos"])
    a = next(x for x in st["acoes"] if x["chave"] == "fonte-erro:progresso")
    assert a["gravidade"] == "aviso" and a["titulo"] == "Fonte com erro: progresso"
    coleta.gravar(st, raiz.parent / "status.json")  # erro saneado passa na verificação


def test_erro_truncado_e_saneado():
    def quebra():
        raise ValueError("token=segredo " + "x" * 500)

    _, est = coleta.seguro(quebra)
    assert len(est["erro"]) <= 200 and "segredo" not in est["erro"]


def test_config_de_projeto_inexistente_na_coleta(raiz):
    st = coleta.montar(cfg_para(raiz, projetos={"fantasma": {"descricao": "Texto qualquer aqui."}}))
    assert any(a["chave"] == "config-projeto-inexistente:fantasma" for a in st["acoes"])


def test_fontes_desligadas(raiz):
    st = coleta.montar(cfg_para(raiz, fontes=["projetos"]))
    assert st["fontes"] == {"projetos": "ok"} and st["worktrees"] == {}
    assert all(p["progresso"] is None for p in st["projetos"])
    st = coleta.montar(cfg_para(raiz, fontes=[]))
    assert st["projetos"] == [] and st["fontes"] == {} and st["acoes"] == []


# ---------- segredos ----------
def test_segredos_do_readme_nao_chegam_ao_status(tmp_path):
    ghp = "ghp_" + "aB3dE5gH7jK9mN1pQ3sT5vX7zC9eG1iK3mOq"
    assert len(ghp) == 40
    r = tmp_path / "r"
    escrever(
        r / "seg-a" / "README.md",
        f"# Seg\n\nUsa a API com token=abc123 e a chave {ghp} para publicar em https://api.exemplo.com/v1 sempre.\n",
    )
    st = coleta.montar(cfg_para(r))
    saida = tmp_path / "status.json"
    coleta.gravar(st, saida)
    txt = saida.read_text(encoding="utf-8")
    for proibido in ("abc123", "ghp_", ghp, "https://", "http"):
        assert proibido not in txt
    assert json.loads(txt)["projetos"][0]["descricao"]


@pytest.mark.parametrize(
    "valor",
    [
        "https://exemplo.com/x",
        "token=abc",
        "ghp_" + "a" * 36,
        "github_pat_" + "A1" * 12,
        "sk-" + "b" * 20,
        "xoxb-" + "1" * 16,
        "xoxp-" + "1" * 16,
        "AKIA" + "Z" * 16,
        "a" * 30,
    ],
)
def test_verificar_status_rejeita_injecao_direta(tmp_path, valor):
    st = {"projetos": [{"id": "x", "pasta": "p", "nome": "n", "tipo": valor}]}
    with pytest.raises(ValueError):
        sanear.verificar_status(st)
    saida = tmp_path / "status.json"
    with pytest.raises(ValueError):
        coleta.gravar(st, saida)
    assert not saida.exists() and list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("campo", ["descricao", "titulo", "branch", "pasta"])
def test_prefixo_de_token_barrado_ate_em_campo_livre(campo):
    st = {"projetos": [{"id": "x", "pasta": "p", campo: "veja ghp_" + "a" * 36}]}
    with pytest.raises(ValueError):
        sanear.verificar_status(st)


def test_prefixo_nao_pega_palavra_comum():
    sanear.verificar_status({"projetos": [{"id": "x", "pasta": "p", "nome": "task-implementar-login-completo"}]})


def test_gravar_atomico_sem_sobras(tmp_path):
    saida = tmp_path / "sub" / "status.json"
    coleta.gravar({"versao": 2, "x": "acentuação"}, saida)
    assert json.loads(saida.read_text(encoding="utf-8")) == {"versao": 2, "x": "acentuação"}
    assert "acentuação" in saida.read_text(encoding="utf-8")
    assert [p.name for p in saida.parent.iterdir()] == ["status.json"]


# ---------- schema ----------
def test_status_valida_contra_o_schema(raiz):
    jsonschema = pytest.importorskip("jsonschema")
    from importlib import resources

    schema = json.loads(resources.files("lampiao").joinpath("schema/status-v2.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator.check_schema(schema)
    st = coleta.montar(cfg_para(raiz))
    jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)
    st["fontes"]["worktrees"] = {"erro": "X: y"}
    jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)
    st["versao"] = 1
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)


# ---------- CLI ----------
def test_cli_coletar_cria_arquivo(raiz, tmp_path, capsys):
    cfg = tmp_path / "config.toml"
    cfg.write_text(f'raizes = ["{raiz.as_posix()}"]\n', encoding="utf-8")
    saida = tmp_path / "out" / "status.json"
    assert cli.main(["coletar", "--config", str(cfg), "--saida", str(saida)]) == 0
    linha = capsys.readouterr().out.strip()
    assert linha.startswith("5 projetos, 4 ações (0 críticas) em ") and linha.endswith(f"s -> {saida}")
    assert json.loads(saida.read_text(encoding="utf-8"))["versao"] == 2


def test_cli_config_invalida_devolve_2(tmp_path, capsys):
    cfg = tmp_path / "config.toml"
    cfg.write_text("raizes = []\n", encoding="utf-8")
    assert cli.main(["coletar", "--config", str(cfg), "--saida", str(tmp_path / "s.json")]) == 2
    assert "raizes" in capsys.readouterr().err and not (tmp_path / "s.json").exists()
    assert cli.main(["coletar", "--config", str(tmp_path / "nao.toml")]) == 2


def test_cli_verificacao_de_segredos_devolve_3(tmp_path, monkeypatch, capsys):
    cfg = tmp_path / "config.toml"
    cfg.write_text(f'raizes = ["{tmp_path.as_posix()}"]\n', encoding="utf-8")
    monkeypatch.setattr(
        coleta, "montar", lambda c: {"projetos": [{"id": "x", "pasta": "p", "tipo": "token=1"}], "acoes": []}
    )
    assert cli.main(["coletar", "--config", str(cfg), "--saida", str(tmp_path / "s.json")]) == 3
    assert "nada foi gravado" in capsys.readouterr().err and not (tmp_path / "s.json").exists()


def test_cli_exemplo_config_via_processo(tmp_path):
    r = subprocess.run(
        [sys.executable, "-m", "lampiao", "exemplo-config"],
        capture_output=True,
        check=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
    )
    texto = r.stdout.decode("utf-8")
    assert "raizes" in texto and "Configuração" in texto


# ---------- OpenSpec ----------
def _projeto_openspec(raiz):
    d = raiz / "spec-d"
    escrever(d / "STEPS.md", "- [x] a\n- [ ] b\n")
    ch = d / "openspec" / "changes"
    escrever(ch / "add-login" / "tasks.md", "- [x] 1.1 a\n- [x] 1.2 b\n- [ ] 1.3 c\n")
    escrever(ch / "fix-bug" / "tasks.md", "- [x] 1.1 a\n- [x] 1.2 b\n")
    (ch / "sem-tarefas").mkdir(parents=True)
    (ch / "archive" / "2026-01-01-antiga").mkdir(parents=True)
    escrever(d / "openspec" / "specs" / "auth" / "spec.md", "# auth\n")
    escrever(d / "openspec" / "specs" / "billing" / "spec.md", "# billing\n")
    (d / "openspec" / "specs" / "vazia").mkdir(parents=True)


def test_openspec_precedencia_contagens_e_acao(tmp_path):
    _projeto_openspec(tmp_path)
    st = coleta.montar(cfg_para(tmp_path))
    prog = st["projetos"][0]["progresso"]
    assert prog == {
        "concluido": 4,
        "pendente": 1,
        "bloqueado": 0,
        "fonte": "openspec",
        "changes_ativas": [
            {"nome": "add-login", "concluido": 2, "pendente": 1},
            {"nome": "fix-bug", "concluido": 2, "pendente": 0},
            {"nome": "sem-tarefas", "concluido": 0, "pendente": 0},
        ],
        "changes_arquivadas": 1,
        "specs": 2,
    }
    arq = [a for a in st["acoes"] if a["chave"].startswith("openspec-arquivar")]
    assert [a["chave"] for a in arq] == ["openspec-arquivar:spec-d:fix-bug"]
    assert arq[0]["titulo"] == "Change pronta para arquivar: spec-d/fix-bug" and arq[0]["gravidade"] == "info"
    assert arq[0]["detalhe"] == "2 tarefas concluídas em openspec/changes/fix-bug/tasks.md."
    assert arq[0]["como_resolver"] == "Revise e arquive com: openspec archive fix-bug (na pasta do projeto)."


def test_openspec_ordem_do_config_e_schema(tmp_path):
    _projeto_openspec(tmp_path)
    st = coleta.montar(cfg_para(tmp_path, progresso_ordem=["STEPS.md", "openspec"]))
    assert st["projetos"][0]["progresso"]["fonte"] == "STEPS.md"
    projs = [{"pasta": str(tmp_path / "spec-d")}]
    with pytest.raises(progresso.ErroConfig):
        progresso.coletar(cfg_para(tmp_path, progresso_ordem=["openspecc"]), projs)
    jsonschema = pytest.importorskip("jsonschema")
    from importlib import resources

    schema = json.loads(resources.files("lampiao").joinpath("schema/status-v2.json").read_text(encoding="utf-8"))
    jsonschema.validate(coleta.montar(cfg_para(tmp_path)), schema, cls=jsonschema.Draft202012Validator)

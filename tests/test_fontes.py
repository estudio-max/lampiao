"""Fontes: tipo, atividade, worktree_de, progresso e auditoria de worktrees (portado, nomes fictícios)."""

import os

import pytest

from lampiao.config import ErroConfig
from lampiao.fontes import progresso, projetos, worktrees


@pytest.mark.parametrize(
    "arquivos,tipo",
    [
        (["build.gradle.kts", "package.json"], "android"),
        (["build.gradle"], "android"),
        (["package.json", "requirements.txt"], "node"),
        (["pyproject.toml"], "python"),
        (["requirements.txt"], "python"),
        (["composer.json", "index.html"], "php"),
        (["index.html"], "site"),
        (["README.md"], "docs"),
        ([], "docs"),
    ],
)
def test_tipo(tmp_path, arquivos, tipo):
    for a in arquivos:
        (tmp_path / a).write_text("x")
    assert projetos.tipo_projeto(tmp_path) == tipo


def test_atividade_git_e_mtime_sem_git(tmp_path):
    assert projetos.atividade(tmp_path, {"ultimo_commit": "2026-11-27T10:00:00-03:00"}) == "2026-11-27T10:00:00-03:00"
    f = tmp_path / "a.txt"
    f.write_text("x")
    os.utime(f, (1_700_000_000, 1_700_000_000))
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "fundo.txt").write_text("x")  # 2º nível: não deve ser lido
    os.utime(sub, (1_600_000_000, 1_600_000_000))
    r = projetos.atividade(tmp_path, None)
    assert r.startswith("2023-11-1") and "T" in r
    assert projetos.atividade(tmp_path / "nao-existe", None) is None


@pytest.mark.parametrize(
    "conteudo,esperado",
    [
        ("gitdir: C:/dev/repo-c/.git/worktrees/wt-1\n", "repo-c"),
        ("gitdir: C:\\dev\\app-x\\.git\\worktrees\\y", "app-x"),
        ("gitdir: /home/u/repo/.git/modules/sub", None),
        ("lixo", None),
    ],
)
def test_worktree_de(tmp_path, conteudo, esperado):
    (tmp_path / ".git").write_text(conteudo)
    assert projetos.worktree_de(tmp_path) == esperado


def test_worktree_de_pasta_git_e_sem_git(tmp_path):
    assert projetos.worktree_de(tmp_path) is None
    (tmp_path / ".git").mkdir()
    assert projetos.worktree_de(tmp_path) is None


def test_projetos_ids_repetidos_ignorados_e_copia(tmp_path):
    from tests.conftest import cfg_para

    for r in ("r1", "r2"):
        (tmp_path / r / "app-a").mkdir(parents=True)
    (tmp_path / "r1" / "app-a-orig").mkdir()
    (tmp_path / "r1" / ".oculta").mkdir()
    (tmp_path / "r1" / "node_modules").mkdir()
    (tmp_path / "r1" / "arquivo.txt").write_text("x")
    cfg = cfg_para(tmp_path / "r1", sufixos_copia=["-orig"])
    cfg["raizes"].append(tmp_path / "r2")
    cfg["projetos"] = {"app-a-2": {"descricao": "Descrição manual do segundo app."}}
    r = {p["id"]: p for p in projetos.coletar(cfg)}
    assert set(r) == {"app-a", "app-a-orig", "app-a-2"}
    assert r["app-a-orig"]["copia"] is True and r["app-a"]["copia"] is False
    assert r["app-a-2"]["nome"] == "app-a" and r["app-a-2"]["descricao"] == "Descrição manual do segundo app."
    assert r["app-a"]["descricao"] is None
    assert set(r["app-a"]) == {
        "id", "nome", "pasta", "git", "tipo", "descricao", "atividade", "worktree_de", "copia", "ci",
    }  # fmt: skip


# ---------- progresso ----------
def test_ler_steps_e_checkboxes(tmp_path):
    f = tmp_path / "STEPS.md"
    f.write_text(
        "- [x] a\n- [X] b\n- [ ] c bloqueado por d\n- [~] e\n\n| P | **Status** |\n|--|--|\n| x | `Bloqueado` |\n| y | ok |\n"
        "\n| outra | tabela |\n|--|--|\n| z | bloqueado |\n",
        encoding="utf-8",
    )
    assert progresso.ler_steps(f) == {"concluido": 2, "pendente": 1, "bloqueado": 2}
    en = tmp_path / "STEPS-en.md"
    en.write_text("- [ ] a blocked by b\n- [ ] c\n\n| Step | Status |\n|--|--|\n| x | blocked |\n", encoding="utf-8")
    assert progresso.ler_steps(en) == {"concluido": 0, "pendente": 2, "bloqueado": 2}
    g = tmp_path / "TODO.md"
    g.write_text("- [x] a\n* [ ] b\n- [ ] c bloqueado\n| x | bloqueado |\n", encoding="utf-8")
    assert progresso.ler_checkboxes(g) == {"concluido": 1, "pendente": 2, "bloqueado": 0}


def test_progresso_ordem_e_fonte(tmp_path):
    from tests.conftest import cfg_para

    a, b, c = (tmp_path / n for n in ("a", "b", "c"))
    for d in (a, b, c):
        d.mkdir()
    (a / "STEPS.md").write_text("- [x] x\n")
    (a / "TODO.md").write_text("- [ ] y\n")
    (b / "TODO.md").write_text("- [ ] y\n")
    projs = [{"pasta": str(d)} for d in (a, b, c)]
    progresso.coletar(cfg_para(tmp_path), projs)
    assert projs[0]["progresso"] == {"concluido": 1, "pendente": 0, "bloqueado": 0, "fonte": "STEPS.md"}
    assert projs[1]["progresso"]["fonte"] == "TODO.md" and projs[2]["progresso"] is None
    progresso.coletar(cfg_para(tmp_path, progresso_ordem=["TODO.md", "STEPS.md"]), projs)
    assert projs[0]["progresso"]["fonte"] == "TODO.md"
    with pytest.raises(ErroConfig):
        progresso.coletar(cfg_para(tmp_path, progresso_ordem=["LEIAME.md"]), projs)


# ---------- worktrees ----------
PORCELAIN = """worktree C:/dev/repo
HEAD aaa
branch refs/heads/main

worktree C:/dev/wt-sujo
HEAD bbb
branch refs/heads/f/sujo

worktree C:/dev/wt-local
HEAD ccc
branch refs/heads/f/local

worktree C:/dev/wt-mesclada
HEAD ddd
branch refs/heads/f/mesclada

worktree C:/dev/wt-enviada
HEAD eee
branch refs/heads/f/enviada

worktree C:/dev/wt-solta
HEAD fff
detached
"""
REFS = """main|[ahead 0]|origin/main
f/sujo||origin/f/sujo
f/local||
f/mesclada||origin/f/mesclada
f/enviada||origin/f/enviada
"""


def fake(merged="* main\n+ f/mesclada\n", falha=None, base_ok=("origin/main",), chamadas=None, status_out=""):
    def run(args, cwd, timeout=20):
        if chamadas is not None:
            chamadas.append(args)
        if falha and args[0] == falha:
            raise RuntimeError("boom")
        if args[0] == "worktree":
            return 0, PORCELAIN
        if args[:2] == ["branch", "--merged"]:
            return (0, merged) if args[2] in base_ok else (128, "")
        if args[0] == "for-each-ref":
            return 0, REFS
        if args[0] == "status":
            return 0, status_out
        raise AssertionError(args)

    return run


PROJS = [
    {"id": "repo", "pasta": "C:/dev/repo", "git": {"sujo": 0}},
    {"id": "wt-sujo", "pasta": "C:/dev/wt-sujo", "git": {"sujo": 4}},
]


@pytest.fixture
def repo_dir(monkeypatch):
    monkeypatch.setattr(os.path, "isdir", lambda p: str(p).replace("\\", "/").endswith("repo/.git"))


def test_estados_A_B_C_D(repo_dir):
    r = worktrees.coletar(PROJS, fake())["repo"]
    por = {i["pasta"]: i for i in r["itens"]}
    assert r["base"] == "origin/main" and r["erro"] is None
    assert por["repo"]["principal"] and por["repo"]["estado"] == "P"
    assert por["wt-sujo"]["estado"] == "A" and por["wt-sujo"]["sujo"] == 4  # sujo vem do projeto, sem chamada
    assert por["wt-local"]["estado"] == "B" and por["wt-solta"]["estado"] == "B"
    assert por["wt-mesclada"]["estado"] == "C" and por["wt-enviada"]["estado"] == "D"
    assert por["wt-sujo"]["comando"] == 'git -C "C:/dev/wt-sujo" status'
    assert por["wt-local"]["comando"] == 'git -C "C:/dev/wt-local" push -u origin f/local'
    assert por["wt-mesclada"]["comando"] == 'git -C "C:/dev/repo" worktree remove "C:/dev/wt-mesclada"'
    assert "pull request" in por["wt-enviada"]["orientacao"] and "worktree remove" in por["wt-enviada"]["comando"]


def test_poucas_chamadas_e_status_so_para_desconhecida(repo_dir):
    ch = []
    worktrees.coletar(PROJS, fake(chamadas=ch))
    nomes = [c[0] for c in ch]
    assert nomes.count("worktree") == 1 and nomes.count("for-each-ref") == 1 and nomes.count("branch") == 1
    assert nomes.count("status") == 4  # wt-local, mesclada, enviada, solta (repo e wt-sujo vêm do projeto)


def test_pasta_desconhecida_suja_vira_A_pela_chamada_de_status(repo_dir):
    r = worktrees.coletar(PROJS, fake(status_out=" M a\n M b\n"))["repo"]
    por = {i["pasta"]: i for i in r["itens"]}
    assert por["wt-local"]["estado"] == "A" and por["wt-local"]["sujo"] == 2


def test_branch_a_frente_com_upstream_e_B():
    refs = worktrees._refs("f/x|[ahead 2]|origin/f/x\nf/y|[behind 1]|origin/f/y")
    assert worktrees._estado(0, "f/x", refs, set()) == "B"
    assert worktrees._estado(0, "f/y", refs, set()) == "D"


def test_base_master_e_base_ausente(repo_dir):
    r = worktrees.coletar(PROJS, fake(base_ok=("origin/master",)))["repo"]
    assert r["base"] == "origin/master"
    r = worktrees.coletar(PROJS, fake(base_ok=()))["repo"]
    assert r["base"] is None and not any(i["estado"] == "C" for i in r["itens"])


def test_erro_por_repo_e_repo_com_uma_worktree(repo_dir):
    r = worktrees.coletar(PROJS, fake(falha="for-each-ref"))["repo"]
    assert r["itens"] == [] and "boom" in r["erro"]

    def um(a, c, t=20):
        return 0, "worktree C:/dev/repo\nbranch refs/heads/main\n"

    assert worktrees.coletar(PROJS, um) == {}

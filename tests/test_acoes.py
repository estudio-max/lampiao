from lampiao import acoes
from lampiao.fontes import worktrees
from tests.test_fontes import PROJS, fake, repo_dir  # noqa: F401


def _status_wt():
    extra = {"id": "wt-local", "pasta": "C:/dev/wt-local", "git": {"sujo": 0}, "worktree_de": "repo"}
    w = worktrees.coletar([*PROJS, extra], fake())
    solo = {
        "id": "solo",
        "pasta": "C:/dev/solo",
        "git": {"sujo": 2},
        "progresso": {"bloqueado": 1, "fonte": "STEPS.md"},
    }
    return {"projetos": [*PROJS, extra, solo], "worktrees": w}


def test_acoes_agrupadas_por_repositorio(repo_dir):  # noqa: F811
    a = acoes.derivar(_status_wt())
    por = {x["titulo"]: x for x in a}
    assert "repo: 1 worktree com trabalho não salvo" in por  # só wt-sujo
    assert por["repo: 1 worktree com trabalho não salvo"]["detalhe"] == "wt-sujo"
    assert por["repo: 1 worktree com trabalho não salvo"]["como_resolver"] == (
        "Abra o projeto, rode git status em cada pasta listada e faça commit do que for trabalho. Detalhes na janela de repo."
    )
    b = por["repo: 2 branches só existem nesta máquina"]
    assert b["gravidade"] == "aviso" and b["chave"] == "worktrees-b:repo"
    assert b["como_resolver"] == "Envie ao GitHub: git push -u origin <branch> (comandos na janela de repo)."
    c = por["repo: 1 worktree já mesclada e limpa — pode ser removida (comandos na janela)"]
    assert c["gravidade"] == "info" and c["projeto_id"] == "repo"
    assert not any(x["titulo"].startswith("Alterações não commitadas: wt-sujo") for x in a)  # sem ação por membro
    assert any(x["titulo"] == "Alterações não commitadas: solo" for x in a)  # isolado segue


def test_agrupada_lista_ate_6_e_mais_k():
    itens = [{"pasta": f"w{i}", "caminho": f"C:/w{i}", "estado": "A", "sujo": 1} for i in range(9)]
    a = acoes.derivar({"projetos": [], "worktrees": {"r": {"base": None, "itens": itens, "erro": None}}})
    assert a[0]["titulo"] == "r: 9 worktrees com trabalho não salvo"
    assert a[0]["detalhe"] == "w0, w1, w2, w3, w4, w5 e mais 3"


def test_repo_com_erro_cai_no_git_sujo_por_projeto():
    st = {
        "projetos": [{"id": "r", "pasta": "C:/r", "git": {"sujo": 2}}],
        "worktrees": {"r": {"base": None, "itens": [], "erro": "x"}},
    }
    assert acoes.derivar(st)[0]["titulo"] == "Alterações não commitadas: r"


def test_git_sujo_e_bloqueados_singular_plural_e_fonte():
    def um(sujo, bloq):
        p = {"id": "p", "pasta": "C:/p", "git": {"sujo": sujo}, "progresso": {"bloqueado": bloq, "fonte": "TODO.md"}}
        return acoes.derivar({"projetos": [p]})

    a = um(1, 1)
    assert next(x for x in a if x["titulo"].startswith("Alterações"))["como_resolver"] == (
        'Rode git -C "C:/p" status, faça commit do que for trabalho (git add <arquivos>; git commit) ou descarte o que não for.'
    )
    txt = " | ".join(x["detalhe"] + x["como_resolver"] for x in a)
    assert (
        "1 arquivo alterado" in txt and "1 linha bloqueada no TODO.md" in txt and "destrave o passo bloqueado." in txt
    )
    txt = " | ".join(x["detalhe"] + x["como_resolver"] for x in um(5, 3))
    assert "5 arquivos alterados" in txt and "3 linhas bloqueadas" in txt and "os 3 passos bloqueados" in txt


def test_gravidade_git_sujo_e_ordenacao():
    projs = [
        {"id": "a", "pasta": "x", "git": {"sujo": 5}},
        {"id": "b", "pasta": "y", "git": {"sujo": 21}},
    ]
    r = acoes.derivar({"projetos": projs})
    assert [(x["projeto_id"], x["gravidade"]) for x in r] == [("b", "aviso"), ("a", "info")]


def test_fonte_com_erro_vira_aviso():
    r = acoes.derivar({"fontes": {"projetos": "ok", "worktrees": {"erro": "RuntimeError: x"}}, "projetos": []})
    assert len(r) == 1
    assert r[0]["gravidade"] == "aviso" and r[0]["chave"] == "fonte-erro:worktrees"
    assert r[0]["titulo"] == "Fonte com erro: worktrees" and r[0]["detalhe"] == "RuntimeError: x"
    assert "lampiao coletar" in r[0]["como_resolver"]


def test_config_projeto_inexistente():
    st = {"fontes": {"projetos": "ok"}, "projetos": [{"id": "app-a"}]}
    r = acoes.derivar(st, {"projetos": {"app-a": {}, "fantasma": {}}})
    assert [(x["chave"], x["gravidade"]) for x in r] == [("config-projeto-inexistente:fantasma", "aviso")]
    st["fontes"]["projetos"] = {"erro": "x"}  # fonte caiu: não acusa tudo como inexistente
    assert [x["chave"] for x in acoes.derivar(st, {"projetos": {"fantasma": {}}})] == ["fonte-erro:projetos"]


def test_chave_slug_e_colisao():
    assert acoes.slug("Ação Ñ/x") == "acao-n-x"
    projs = [{"id": "Ab", "pasta": "x", "git": {"sujo": 1}}, {"id": "aB", "pasta": "y", "git": {"sujo": 1}}]
    assert [x["chave"] for x in acoes.derivar({"projetos": projs})] == ["git-sujo:ab", "git-sujo:ab-2"]


def test_derivar_vazio():
    assert acoes.derivar({}) == []

import json
import re
from html import escape
from html.parser import HTMLParser

from lampiao import coleta, painel
from lampiao.__main__ import main
from tests.conftest import cfg_para


class Titulos(HTMLParser):
    def __init__(self):
        super().__init__()
        self.niveis = []

    def handle_starttag(self, tag, attrs):
        if re.fullmatch(r"h[1-6]", tag):
            self.niveis.append(int(tag[1]))


def _vazio():
    return {
        "versao": 2,
        "gerado_em": "2026-12-10T10:00:00-03:00",
        "lampiao": "0",
        "duracao_s": 0.1,
        "fontes": {},
        "projetos": [],
        "worktrees": {},
        "acoes": [],
    }


def _status_raiz(raiz):
    return coleta.montar(cfg_para(raiz))


def _texto_sem_css(html):
    sem = re.sub(r"<style>.*?</style>", "", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", sem)


def test_conteudo_do_status(raiz):
    st = _status_raiz(raiz)
    h = painel.gerar(st)
    assert h.count("<h1") == 1 and 'lang="pt-BR"' in h and h.count("<script") == 2
    for p in st["projetos"]:
        assert f'id="projeto-{p["id"]}"' in h
    for a in st["acoes"]:
        assert escape(a["titulo"]) in h
        assert re.search(rf"selo-{a['gravidade']}\">[^<]+</span>", h)
    for itens in st["worktrees"].values():
        for i in itens["itens"]:
            assert escape(i["pasta"]) in h
    assert st["acoes"] and st["worktrees"]


def test_hierarquia_de_titulos(raiz):
    p = Titulos()
    p.feed(painel.gerar(_status_raiz(raiz)))
    n = p.niveis
    assert n[0] == 1 and 4 in n
    assert all(b <= a + 1 for a, b in zip(n, n[1:], strict=False))


def test_sem_css(raiz):
    st = _status_raiz(raiz)
    txt = _texto_sem_css(painel.gerar(st))
    pos = [txt.index(x) for x in ("Precisa de você", "Projetos", "Worktrees", "Fontes")]
    assert pos == sorted(pos)
    for a in st["acoes"]:
        assert escape(a["titulo"]) in txt
        # selo separado do título mesmo sem CSS (o navegador junta elementos inline sem espaço)
        assert f"{painel.t.GRAVIDADE[a['gravidade']]} {escape(a['titulo'])}" in re.sub(r"<[^>]+>", "", painel.gerar(st))


def test_escape():
    st = _vazio()
    st["projetos"] = [
        {
            "id": "x",
            "nome": "x",
            "pasta": "/x",
            "git": None,
            "tipo": "docs",
            "descricao": "<script>alert(1)</script>",
            "atividade": None,
            "worktree_de": None,
            "copia": False,
            "ci": False,
            "progresso": None,
        }
    ]
    st["acoes"] = [
        {
            "gravidade": "aviso",
            "titulo": "t <b>x</b>",
            "detalhe": "d",
            "projeto_id": "x",
            "origem": "projetos",
            "como_resolver": "c",
            "chave": "k",
        }
    ]
    h = painel.gerar(st)
    assert h.count("<script") == 2 and "<b>" not in h and "<script>alert" not in h
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in h and "t &lt;b&gt;x&lt;/b&gt;" in h
    assert 'href="#projeto-x"' in h and "sem git" in h and "sem arquivo de progresso" in h


def test_status_vazio():
    h = painel.gerar(_vazio())
    assert "Nada precisa de você agora." in h and "Nenhum repositório com worktrees." in h


def test_sem_recursos_externos(raiz):
    h = painel.gerar(_status_raiz(raiz))
    ext = re.findall(r'(?:src|href)="(https?:[^"]*)"', h)
    assert ext == ["https://github.com/estudio-max/lampiao"]


def test_cli(tmp_path):
    ent, saida = tmp_path / "s.json", tmp_path / "p.html"
    assert main(["gerar", "--status", str(tmp_path / "nao.json"), "--saida", str(saida)]) == 4
    ent.write_text("{ruim", encoding="utf-8")
    assert main(["gerar", "--status", str(ent), "--saida", str(saida)]) == 4
    ent.write_text(json.dumps({**_vazio(), "versao": 1}), encoding="utf-8")
    assert main(["gerar", "--status", str(ent), "--saida", str(saida)]) == 4
    ent.write_text(json.dumps({**_vazio(), "projetos": [{"id": "x"}]}), encoding="utf-8")  # incompleto
    assert main(["gerar", "--status", str(ent), "--saida", str(saida)]) == 4
    assert not saida.exists()
    ent.write_text(json.dumps(_vazio()), encoding="utf-8")
    assert main(["gerar", "--status", str(ent), "--saida", str(saida)]) == 0
    assert saida.exists()


def test_cli_segredo(tmp_path):
    st = _vazio()
    st["fontes"] = {"x": {"erro": "ghp_" + "a" * 36}}
    ent, saida = tmp_path / "s.json", tmp_path / "p.html"
    ent.write_text(json.dumps(st), encoding="utf-8")
    assert main(["gerar", "--status", str(ent), "--saida", str(saida)]) == 3
    assert not saida.exists()


# ---- visual de área de trabalho ----


def _proj(id_, tipo="python", git="x", copia=False, ci=False, prog="x", atividade="2026-12-10T09:00:00-03:00", **kw):
    g = {"branch": "main", "ultimo_commit": atividade, "sujo": 0, "a_frente": 0} if git == "x" else git
    pr = {"concluido": 7, "pendente": 3, "bloqueado": 0, "fonte": "STEPS.md"} if prog == "x" else prog
    return {
        "id": id_,
        "nome": id_,
        "pasta": f"/{id_}",
        "git": g,
        "tipo": tipo,
        "descricao": kw.pop("descricao", f"Descrição de {id_}"),
        "atividade": atividade,
        "worktree_de": kw.pop("worktree_de", None),
        "copia": copia,
        "ci": ci,
        "progresso": pr,
        **kw,
    }


def _acao(grav, projeto_id, chave="k"):
    return {
        "gravidade": grav,
        "titulo": f"Título {chave}",
        "detalhe": "d",
        "projeto_id": projeto_id,
        "origem": "projetos",
        "como_resolver": f"resolva {chave}",
        "chave": chave,
    }


def _li(h, id_):
    ini = h.index(f'<li id="projeto-{id_}"')
    return h[ini : h.index("</li>", ini)]


def _mesa(projetos, acoes=()):
    st = _vazio()
    st["projetos"], st["acoes"] = projetos, list(acoes)
    return painel.gerar(st)


def test_icone_por_tipo_e_pasta():
    tipos = ["python", "node", "php", "android", "site", "docs"]
    h = _mesa([_proj(f"p-{t_}", tipo=t_) for t_ in tipos] + [_proj("sem", tipo="node", git=None)])
    for t_ in tipos:
        assert f'glifo-{t_}"' in _li(h, f"p-{t_}") and f"t-{t_}" in _li(h, f"p-{t_}")
    assert "glifo-pasta" in _li(h, "sem") and "glifo-node" not in _li(h, "sem")
    assert 'class="so-leitor">Pasta sem git' in _li(h, "sem")
    assert 'aria-hidden="true"' in _li(h, "p-node")


def test_linha_de_estado_e_selos():
    ac = [_acao("critica", "a", "c1"), _acao("aviso", "b", "c2")]
    ps = [
        _proj("a"),
        _proj("b", git={"branch": "m", "ultimo_commit": None, "sujo": 27, "a_frente": 2}),
        _proj("c", git=None, worktree_de="mae", prog={"concluido": 1, "pendente": 0, "bloqueado": 2, "fonte": "x"}),
        _proj("d"),
        _proj("e", prog={"concluido": 1, "pendente": 0, "bloqueado": 1, "fonte": "x"}),
    ]
    h = _mesa(ps, ac)
    assert ">ERRO<" in _li(h, "a") and ">OK<" not in _li(h, "a")
    b = _li(h, "b")
    assert ">PENDÊNCIA<" in b and ">GIT SUJO 27<" in b and ">2 À FRENTE<" in b
    c = _li(h, "c")
    assert ">SEM GIT<" in c and ">WORKTREE DE mae<" in c and ">2 BLOQUEADOS<" in c
    d = _li(h, "d")
    assert ">OK<" in d and "GIT SUJO" not in d and "À FRENTE" not in d and "WORKTREE" not in d and "BLOQUEADO" not in d
    assert ">1 BLOQUEADO<" in _li(h, "e")


def test_bolinha_pior_gravidade_e_texto():
    ac = [_acao("info", "a", "1"), _acao("aviso", "a", "2"), _acao("critica", "b", "3"), _acao("info", "c", "4")]
    h = _mesa([_proj("a"), _proj("b"), _proj("c"), _proj("d")], ac)
    assert "b-aviso" in _li(h, "a") and "2 ações, a mais grave é de aviso" in _li(h, "a")
    assert "b-critica" in _li(h, "b") and "1 ação crítica" in _li(h, "b")
    assert "b-info" in _li(h, "c") and "1 ação informativa" in _li(h, "c")
    assert "b-ok" in _li(h, "d") and "Nada pendente" in _li(h, "d") and "✓" in _li(h, "d")


def test_anel_de_progresso():
    h = _mesa(
        [
            _proj("a"),
            _proj("b", prog=None),
            _proj("c", prog={"concluido": 0, "pendente": 0, "bloqueado": 0, "fonte": "x"}),
        ]
    )
    assert 'style="--p:70"' in _li(h, "a") and "com-anel" in _li(h, "a")
    assert "--p:" not in _li(h, "b") and "sem-anel" in _li(h, "b") and "sem arquivo de progresso" in _li(h, "b")
    assert "--p:" not in _li(h, "c") and "com-anel" not in _li(h, "c")


def test_detalhes_do_icone_ci_copia_inativo_calor():
    gerado = "2026-12-10T10:00:00-03:00"
    ps = [
        _proj("ci", ci=True, atividade="2026-12-10T08:00:00-03:00"),
        _proj("cp", copia=True, atividade="2026-12-01T08:00:00-03:00"),
        _proj("velho", atividade="2026-10-01T08:00:00-03:00"),
        _proj("meio", atividade="2026-11-20T08:00:00-03:00"),
    ]
    st = _vazio()
    st["projetos"], st["gerado_em"] = ps, gerado
    h = painel.gerar(st)
    assert "engrenagem" in _li(h, "ci") and "tem CI" in _li(h, "ci") and "calor" in _li(h, "ci")
    assert "engrenagem" not in _li(h, "cp") and "calor" not in _li(h, "cp") and "calor" not in _li(h, "velho")
    assert ">CÓPIA<" in _li(h, "cp") and 'class="selo' in _li(h, "cp") and "fita" not in _li(h, "ci")
    v = _li(h, "velho")
    assert "zzz" in v and ">INATIVO<" in v and "inativo" in v.split(">")[0]
    assert "INATIVO" not in _li(h, "meio") and "zzz" not in _li(h, "meio")


def test_forma_por_gravidade_e_contadores():
    ac = [_acao("critica", "a", "1"), _acao("critica", "a", "2"), _acao("aviso", "a", "3")]
    h = _mesa([_proj("a")], ac)
    barra = h[h.index('<div class="barra">') : h.index("</nav>")]
    assert "CRÍTICO 2" in barra and "AVISO 1" in barra and "INFO" not in barra and "Nada precisa" not in barra
    for g in ("critica", "aviso", "info", "ok"):  # forma própria de cada estado, no CSS, sem depender da cor
        assert f".selo-{g}::before" in painel.CSS
    assert (
        ".selo-aviso::before{transform:rotate(45deg)" in painel.CSS
        and ".selo-info::before{background:none;border" in painel.CSS
    )
    assert "clip-path:polygon(50% 0,100% 50%,50% 100%,0 50%)" in painel.CSS  # losango da bolinha de aviso
    vazio = painel.gerar(_vazio())
    assert (
        "Nada precisa de você</p>" in vazio
        and "CRÍTICO" not in vazio[vazio.index('<div class="barra">') : vazio.index("</nav>")]
    )


def test_ordem_dos_icones_e_da_tabela():
    ps = [
        _proj("zeta", atividade="2026-12-10T09:00:00-03:00"),
        _proj("alfa", atividade="2026-12-10T09:00:00-03:00"),
        _proj("recente", atividade="2026-12-10T09:30:00-03:00"),
        _proj("copia", copia=True, atividade="2026-12-10T09:59:00-03:00"),
        _proj("aviso", atividade="2025-01-01T09:00:00-03:00"),
        _proj("erro", atividade="2025-01-01T09:00:00-03:00"),
    ]
    h = _mesa(ps, [_acao("aviso", "aviso", "a"), _acao("critica", "erro", "b")])
    esperado = ["erro", "aviso", "recente", "alfa", "zeta", "copia"]
    assert re.findall(r'<li id="projeto-([^"]+)"', h) == esperado
    assert re.findall(r'<tr id="detalhe-([^"]+)"', h) == esperado


def test_dica_rica_com_os_campos():
    ac = [_acao("critica", "a", "c1")]
    h = _mesa([_proj("a", descricao="Faz coisas"), _proj("b", descricao=None, git=None, prog=None)], ac)
    a = _li(h, "a")
    assert 'class="dica"' in a and "Projeto Python" in a and "Faz coisas" in a
    assert "Há uma ação crítica pendente." in a and "branch main" in a and "7 de 10 passos concluídos" in a
    assert "<progress" in a and "Título c1" in a and "Como resolver:" in a and "resolva c1" in a
    b = _li(h, "b")
    assert (
        "Sem descrição no README" in b
        and "sem git" in b
        and "sem arquivo de progresso" in b
        and "Como resolver" not in b
    )


def test_filtros_so_css_e_classes_nos_li():
    ps = [
        _proj("a", git={"branch": "m", "ultimo_commit": None, "sujo": 3, "a_frente": 0}),
        _proj("b", atividade="2025-01-01T00:00:00-03:00"),
    ]
    h = _mesa(ps, [_acao("aviso", "a")])
    assert "<legend>Mostrar</legend>" in h and h.count('type="radio"') == 4
    for k, r in (("todos", "Todos"), ("problema", "Com problema"), ("sujo", "Git sujo"), ("inativo", "Inativos")):
        assert f'<label for="f-{k}"><input type="radio" name="filtro" id="f-{k}"' in h and f">{r}</label>" in h
    assert 'id="f-todos" value="todos" checked' in h and h.count(" checked") == 1
    assert "tem-problema" in _li(h, "a").split(">")[0] and "git-sujo" in _li(h, "a").split(">")[0]
    assert "inativo" in _li(h, "b").split(">")[0] and "tem-problema" not in _li(h, "b").split(">")[0]
    for k, cls in (("problema", "tem-problema"), ("sujo", "git-sujo"), ("inativo", "inativo")):
        assert f"#f-{k}:checked) .mesa li:not(.{cls})" in painel.CSS


def test_ids_unicos_e_sem_script_nem_recurso_externo(raiz):
    st = _status_raiz(raiz)
    st["projetos"].append({**st["projetos"][0], "id": "App-A"})  # mesmo slug de app-a
    h = painel.gerar(st)
    ids = re.findall(r'\bid="([^"]+)"', h)
    assert len(ids) == len(set(ids)) and "projeto-app-a-2" in ids and "detalhe-app-a-2" in ids
    assert h.count("<script") == 2 and "javascript:" not in h
    assert re.findall(r'(?:src|href)="(https?:[^"]*)"', h) == ["https://github.com/estudio-max/lampiao"]
    assert "url(" not in painel.CSS + painel.CSS_JS and "@import" not in painel.CSS + painel.CSS_JS


def test_estrutura_sem_css_h1_unico_e_barra_primeiro():
    h = painel.gerar(_vazio())
    assert h.count("<h1") == 1
    assert h.index('class="pular"') < h.index('class="barra"') < h.index("<main")
    assert h.index("<h1") < h.index('class="contadores"') < h.index("<nav") < h.index("Precisa de você")
    assert "overflow:hidden" not in painel.CSS.split("body{")[1].split("}")[0]
    assert "prefers-reduced-motion" in painel.CSS

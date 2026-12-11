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
    assert h.count("<h1") == 1 and 'lang="pt-BR"' in h and "<script" not in h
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
    assert "<script" not in h and "<b>" not in h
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

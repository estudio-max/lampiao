"""Fase 11: idioma configurável (pt-BR e en): paridade dos textos, painel, contexto, MCP, CLI e formatos."""

import json
import re
import string
from importlib import resources

import pytest

from lampiao import acoes, coleta, config, contexto, mcp, painel, textos
from lampiao.__main__ import main
from lampiao.textos_en import TEXTOS
from tests.conftest import cfg_para

MARCADORES = re.compile(
    r"não|ção|ções|ões|você|Projetos|Gerado em|concluídos|Como resolver|Esconder|Precisa de|Alterações|Última|"
    r"Descrição|Rotinas|Saldos|Atualizado|Previsão|Origem|à frente|Mostrar|Fechar|Buscar|Ocultos|Fontes"
)
ACENTUADAS = re.compile(r"[áàâãéêíóôõúç]", re.I)


def _campos(valor):
    """Nomes dos campos de formatação de um texto (ou de cada texto de uma tupla ou dicionário)."""
    if isinstance(valor, str):
        return sorted(f for _, f, _, _ in string.Formatter().parse(valor) if f)
    if isinstance(valor, dict):
        return {k: _campos(v) for k, v in valor.items()}
    return [_campos(v) for v in valor]


def test_paridade_de_chaves_e_de_campos():
    assert set(TEXTOS) == textos.chaves_publicas()
    for k in TEXTOS:
        pt, en = textos._PT[k], TEXTOS[k]
        assert type(pt) is type(en), k
        if isinstance(pt, dict):
            assert set(pt) == set(en), k
        if isinstance(pt, tuple):
            assert len(pt) == len(en), k
        assert _campos(pt) == _campos(en), k


def _status_rico(raiz):
    """Status com projetos, worktrees, rotinas, saldos (esgotado, a acabar, erro) e ocultos, nos textos ativos."""
    st = coleta.montar(cfg_para(raiz))
    st["rotinas"] = {
        "local": {
            "erro": None,
            "itens": [
                {
                    "nome": "backup",
                    "agenda": None,
                    "comando": "x.py",
                    "ultima_execucao": "2026-12-11T03:00:00-03:00",
                    "proxima_execucao": None,
                    "resultado": textos.ROT_FALHOU.format(codigo="0x1"),
                    "falhou": True,
                }
            ],
        },
        "servidor-a": {"erro": textos.ROT_ERRO_CRONTAB.format(rc=1, erro="x"), "itens": []},
    }
    base = dict.fromkeys(("saldo", "gasto_30d", "consumo_dia", "dias_restantes", "atualizado_em", "aviso"))
    st["saldos"] = {
        "Mistral": {**base, "origem": "manual", "provedor": None, "erro": None, "moeda": "EUR", "saldo": 0.8,
                    "consumo_dia": 1.1, "dias_restantes": -0.5, "atualizado_em": "2026-12-09"},
        "DeepSeek": {**base, "origem": "api", "provedor": "deepseek", "erro": None, "moeda": "USD", "saldo": 1234.5,
                     "consumo_dia": 1.6, "dias_restantes": 4.0, "atualizado_em": "2026-12-10T09:30:00-03:00"},
        "Falha": {**base, "origem": "api", "provedor": "openai", "erro": textos.SAL_VAR_NAO_DEFINIDA.format(var="K")},
        textos.SAL_REGISTRO_MANUAL: {**base, "origem": "manual", "provedor": None, "erro": "x"},
    }  # fmt: skip
    st["gerado_em"] = "2026-12-11T09:30:00-03:00"
    st["acoes"] = acoes.derivar(st, cfg_para(raiz))
    st["ocultos"] = ["git-sujo:app-a"]
    st["acoes_ocultas"] = 1
    return st


def _visivel(html):
    """HTML sem o CSS e sem o script executável (que é código, não texto); o JSON de textos fica."""
    html = re.sub(r"<style>.*?</style>", "", html, flags=re.S)
    return re.sub(r"<script>.*?</script>", "", html, flags=re.S)


def _sem_portugues(texto):
    texto = texto.replace("Lampião", "")
    assert not MARCADORES.findall(texto), MARCADORES.findall(texto)
    assert not ACENTUADAS.findall(texto), sorted(set(ACENTUADAS.findall(texto)))


def test_painel_em_ingles_sem_palavras_em_portugues(raiz):
    textos.usar("en")
    st = _status_rico(raiz)
    for js in (True, False):
        html = painel.gerar(st, js=js)
        assert '<html lang="en"' in html and "<title>Lampião — dashboard</title>" in html
        _sem_portugues(_visivel(html))
    h = painel.gerar(st)
    for esperado in (
        "Skip to content",
        "Needs your attention",
        "UNCOMMITTED",
        "Generated <time",
        "2026-12-11 09:30</time>",
        "Hidden",
    ):
        assert esperado in h


def test_json_de_textos_do_painel_em_ingles(raiz):
    textos.usar("en")
    h = painel.gerar(_status_rico(raiz))
    bloco = re.search(r'<script type="application/json" id="lampiao-textos">(.*?)</script>', h, re.S).group(1)
    dados = json.loads(bloco)
    assert dados == TEXTOS["JS"] and dados["esconder"] == "Hide"
    _sem_portugues(bloco)


def test_painel_em_portugues_continua_igual(raiz):
    h = painel.gerar(_status_rico(raiz))
    assert (
        '<html lang="pt-BR"' in h
        and "Gerado em <time" in h
        and "11/12/2026 09:30</time>" in h
        and "Precisa de você" in h
    )


def test_contexto_em_ingles(raiz):
    textos.usar("en")
    st = _status_rico(raiz)
    p = next(p for p in st["projetos"] if p["id"] == "repo-c")
    geral = contexto.texto_geral(st)
    proj = contexto.texto_projeto(st, p)
    wt = contexto.texto_worktrees(st, p)
    assert "## Lampião — overview" in geral and "critical" in geral and "Status from 2026-12-11 09:30" in geral
    assert "### Worktrees" in wt
    for texto in (geral, proj, wt):
        _sem_portugues(texto)


def test_mcp_em_ingles(raiz, tmp_path):
    textos.usar("en")
    st = _status_rico(raiz)
    arq = tmp_path / "status.json"
    arq.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")

    def chamar(nome, args=None):
        r = mcp.despachar(
            {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": nome, "arguments": args or {}}}, arq
        )
        return r["result"]["content"][0]["text"], r["result"]["isError"]

    lista = mcp.despachar({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, arq)["result"]["tools"]
    ini = mcp.despachar({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {}}, arq)["result"]
    _sem_portugues(json.dumps(lista, ensure_ascii=False) + ini["instructions"])
    assert ini["instructions"].startswith("Read-only") and lista[0]["title"] == "Summary of what needs your attention"
    saidas = [
        chamar("resumo"),
        chamar("acoes"),
        chamar("acoes", {"gravidade": "x"}),
        chamar("acoes", {"projeto": "nenhum"}),
        chamar("acoes", {"foo": "1"}),
        chamar("projeto", {"id": "repo-c"}),
        chamar("projeto", {"id": "nenhum"}),
        chamar("projeto", {}),
        chamar("acoes", "x"),
    ]
    for texto, _ in saidas:
        _sem_portugues(texto)
    assert saidas[3] == ("No actions found.", False)
    assert saidas[4] == ("Unknown argument: foo.", True)
    assert saidas[2][1] and saidas[6][1] and saidas[7][1] and saidas[8][1]
    assert (
        _sem_portugues(
            mcp.despachar({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "z"}}, arq)["error"][
                "message"
            ]
        )
        is None
    )


def test_chaves_das_acoes_iguais_nos_dois_idiomas_e_oculto_continua_oculto(raiz):
    pt = _status_rico(raiz)
    textos.usar("en")
    en = _status_rico(raiz)
    assert [a["chave"] for a in pt["acoes"]] == [a["chave"] for a in en["acoes"]]
    assert [a["gravidade"] for a in pt["acoes"]] == [a["gravidade"] for a in en["acoes"]]
    assert [a["titulo"] for a in pt["acoes"]] != [a["titulo"] for a in en["acoes"]]
    assert "saldo-erro:registro-manual" in [a["chave"] for a in en["acoes"]]
    alvo = next(a for a in pt["acoes"] if a["chave"].startswith("saldo-esgotado"))
    coleta.ocultar(en, [alvo["chave"]])
    assert alvo["chave"] not in [a["chave"] for a in en["acoes"]] and en["acoes_ocultas"] == 1


def test_status_ganha_idioma_e_valida_no_schema(raiz):
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(resources.files("lampiao").joinpath("schema/status-v2.json").read_text(encoding="utf-8"))
    assert coleta.montar(cfg_para(raiz))["idioma"] == "pt-BR"
    textos.usar("en")
    st = coleta.montar(cfg_para(raiz))
    assert st["idioma"] == "en"
    jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)
    st["idioma"] = "fr"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)


def test_datas_e_numeros_por_idioma():
    assert acoes.valor(1234567.891, "USD") == "1.234.567,89 USD" and acoes.valor_pt(0.5) == "0,50"
    assert acoes._data("2026-12-11T09:30:00") == "11/12/2026 09:30" and acoes._data_curta("2026-12-11") == "11/12/2026"
    textos.usar("en")
    assert acoes.valor(1234567.891, "USD") == "1,234,567.89 USD" and acoes.valor(6.4, "USD") == "6.40 USD"
    assert acoes._data("2026-12-11T09:30:00") == "2026-12-11 09:30" and acoes._data_curta("2026-12-11") == "2026-12-11"
    assert (
        acoes.pl(1, textos.DIA_UM, textos.DIA_VARIOS) == "1 day"
        and acoes.pl(3, textos.DIA_UM, textos.DIA_VARIOS) == "3 days"
    )


def test_painel_em_ingles_formata_datas_e_valores(raiz):
    textos.usar("en")
    h = painel.gerar(_status_rico(raiz))
    assert "1,234.50 USD" in h and "0.80 EUR" in h and "2026-12-09" in h and "2026-12-10 09:30" in h
    assert "1.234,50" not in h and "09/12/2026" not in h


def test_singular_e_plural_em_ingles(raiz):
    textos.usar("en")
    h = painel.gerar(_status_rico(raiz))
    assert re.search(r"1 hidden alert\.", h) and "1 worktree with unsaved work" in h
    st = _status_rico(raiz)
    st["acoes_ocultas"] = 3
    assert "3 hidden alerts." in painel.gerar(st)
    assert painel._leitor_acoes("critica", 1) == "1 critical action"
    assert painel._leitor_acoes("aviso", 3) == "3 actions, the most serious is a warning"


# ---------------------------------------------------------------- escolha do idioma (CLI)


def _cfg(tmp_path, linha=""):
    arq = tmp_path / "config.toml"
    arq.write_text(f'{linha}\nraizes = ["{tmp_path.as_posix()}"]\n', encoding="utf-8")
    return arq


def _contexto_sem_status(tmp_path, *extra):
    """`lampiao contexto` sem status.json: a mensagem sai no idioma ativo (e o código é sempre 0)."""
    return ["contexto", "--config", str(tmp_path / "config.toml"), "--status", str(tmp_path / "nada.json"), *extra]


def test_precedencia_opcao_ambiente_config_padrao(tmp_path, monkeypatch, capsys):
    _cfg(tmp_path, 'idioma = "en"')
    en, pt = "No status.json at", "Sem status.json em"

    def msg(*extra):
        assert main(_contexto_sem_status(tmp_path, *extra)) == 0
        return capsys.readouterr().err

    assert en in msg()  # só o config
    monkeypatch.setenv("LAMPIAO_IDIOMA", "pt-BR")
    assert pt in msg()  # ambiente vence o config
    assert en in msg("--idioma", "en")  # opção vence o ambiente
    monkeypatch.setenv("LAMPIAO_IDIOMA", "en")
    assert pt in msg("--idioma=pt")  # 'pt' vale como pt-BR
    monkeypatch.delenv("LAMPIAO_IDIOMA")
    _cfg(tmp_path)
    assert pt in msg()  # padrão: pt-BR, sem detectar o sistema


@pytest.mark.parametrize("onde", ["opcao", "ambiente", "config"])
def test_idioma_invalido_e_erro_de_codigo_2(tmp_path, monkeypatch, capsys, onde):
    _cfg(tmp_path, 'idioma = "fr"' if onde == "config" else "")
    if onde == "ambiente":
        monkeypatch.setenv("LAMPIAO_IDIOMA", "fr")
    extra = ["--idioma", "fr"] if onde == "opcao" else []
    saida = tmp_path / "status.json"
    if onde == "config":
        assert main(["coletar", "--config", str(tmp_path / "config.toml"), "--saida", str(saida)]) == 2
        assert "'idioma'" in capsys.readouterr().err
    else:
        assert main(["exemplo-config", *extra]) == 2
        assert "idioma inválido" in capsys.readouterr().err
    assert not saida.exists()


def test_help_e_exemplo_em_ingles(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--idioma", "en", "--help"])
    assert e.value.code == 0
    out = capsys.readouterr().out
    assert "Dashboard of what needs your attention" in out and "collects the state of the projects" in out
    _sem_portugues(out)
    with pytest.raises(SystemExit):
        main(["atualizar", "--idioma", "en", "--help"])
    out = capsys.readouterr().out
    assert "output folder for status.json" in out and "output language" in out
    assert main(["exemplo-config", "--idioma", "en"]) == 0
    assert "Language of the dashboard" in capsys.readouterr().out
    assert main(["exemplo-config"]) == 0
    assert "Idioma do painel" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(["--help"])
    assert "Painel do que precisa de você" in capsys.readouterr().out


def test_exemplos_de_config_carregam_e_tem_as_mesmas_chaves(tmp_path):
    for nome, idioma in (("config.exemplo.toml", None), ("config.example.en.toml", "en")):
        texto = resources.files("lampiao").joinpath(nome).read_text(encoding="utf-8")
        arq = tmp_path / nome
        arq.write_text(texto, encoding="utf-8")
        assert config.carregar(arq)["idioma"] == idioma
    pt = resources.files("lampiao").joinpath("config.exemplo.toml").read_text(encoding="utf-8")
    en = resources.files("lampiao").joinpath("config.example.en.toml").read_text(encoding="utf-8")

    def ativas(t):
        return [x.partition("=")[0].strip("# ") for x in t.splitlines() if re.match(r"#? ?[a-z_]+ = ", x)]

    assert sorted(ativas(en)) == sorted(ativas(pt))


def test_erros_de_config_em_ingles(tmp_path):
    textos.usar("en")
    for conteudo, trecho in (
        ('raizes = "x"', "must be a list of strings"),
        ("", "'raizes' is required"),
        ('raizes = ["x"]\nfontes = ["cron"]', "Unknown source"),
    ):
        arq = tmp_path / "c.toml"
        arq.write_text(conteudo, encoding="utf-8")
        with pytest.raises(config.ErroConfig, match=trecho):
            config.carregar(arq)
    with pytest.raises(config.ErroConfig, match="not found"):
        config.carregar(tmp_path / "nada.toml")


def test_atualizar_coleta_e_gera_no_idioma_do_config(tmp_path, raiz):
    arq = tmp_path / "cfg" / "config.toml"
    arq.parent.mkdir()
    arq.write_text(f'idioma = "en"\nraizes = ["{raiz.as_posix()}"]\n', encoding="utf-8")
    assert main(["atualizar", "--config", str(arq)]) == 0
    st = json.loads((arq.parent / "status.json").read_text(encoding="utf-8"))
    html = (arq.parent / "painel.html").read_text(encoding="utf-8")
    assert st["idioma"] == "en" and '<html lang="en"' in html
    assert any(a["titulo"].startswith("Uncommitted changes") for a in st["acoes"])
    _sem_portugues(_visivel(html))


def test_gerar_usa_o_idioma_do_status_salvo_se_a_opcao_nao_vier(tmp_path, raiz):
    textos.usar("en")
    st = _status_rico(raiz)
    textos.usar("pt-BR")
    arq = tmp_path / "status.json"
    arq.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")

    def gerar(*extra):
        saida = tmp_path / "p.html"
        assert main(["gerar", "--status", str(arq), "--saida", str(saida), *extra]) == 0
        return saida.read_text(encoding="utf-8")

    h = gerar()
    assert '<html lang="en"' in h and "Needs your attention" in h
    h = gerar("--idioma", "pt-BR")  # só o painel muda; as ações continuam como foram coletadas
    assert '<html lang="pt-BR"' in h and "Precisa de você" in h and "Balance probably depleted" in h
    del st["idioma"]
    arq.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
    assert '<html lang="pt-BR"' in gerar()  # status antigo, sem idioma: pt-BR


def test_bandeja_e_agendar_em_ingles(capsys):
    from lampiao import agendar, bandeja

    textos.usar("en")
    assert bandeja.resumo({"acoes": []}, agora=None)["titulo"].startswith("Lampião: nothing needs your attention")
    t = bandeja.resumo({"acoes": [{"gravidade": "critica", "chave": "k"}] * 2})["titulo"]
    assert "2 alerts (2 critical)" in t
    assert "error — boom" in bandeja.resumo(None, erro="boom")["titulo"]
    for plataforma in ("win32", "linux"):
        _sem_portugues(agendar.texto(plataforma, "python.exe", "c", "p", 7))
    assert main(["agendar", "--idioma", "en", "--minutos", "1"]) == 2
    assert "--minutos must be an integer between 5 and 1440." in capsys.readouterr().err

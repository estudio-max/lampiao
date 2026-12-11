import json
import re
from datetime import UTC, date, datetime

import pytest

from lampiao import acoes, coleta, config, painel
from lampiao.fontes import saldos
from tests.conftest import cfg_para, escrever

CHAVE = "sk-test-" + "aB3dE6gH9j" * 4  # chave falsa: nunca pode aparecer em nada
AGORA = datetime(2026, 12, 10, 12, 0, 0, tzinfo=UTC)
HOJE = date(2026, 12, 10)


# ---------- config ----------
def _carregar(tmp_path, extra=""):
    arq = tmp_path / "pasta" / "config.toml"
    escrever(arq, f'raizes = ["{tmp_path.as_posix()}"]\n{extra}')
    return config.carregar(arq)


def test_config_padroes(tmp_path):
    assert _carregar(tmp_path)["saldos"] == {"alerta_dias": 7, "registro": None, "api": []}
    assert "saldos" in config.FONTES and "saldos" not in config.PADROES["fontes"]
    assert _carregar(tmp_path, 'fontes = ["saldos"]')["fontes"] == ["saldos"]  # não depende de projetos


def test_config_completo_e_registro_relativo_a_pasta_do_config(tmp_path):
    cfg = _carregar(
        tmp_path,
        'fontes = ["saldos"]\n[saldos]\nalerta_dias = 3\nregistro = "saldos.toml"\n'
        '[[saldos.api]]\nprovedor = "deepseek"\nnome = "DS"\nchave_env = "DEEPSEEK_API_KEY"\n',
    )["saldos"]
    assert cfg["alerta_dias"] == 3
    assert cfg["registro"] == tmp_path / "pasta" / "saldos.toml"
    assert cfg["api"] == [{"provedor": "deepseek", "nome": "DS", "chave_env": "DEEPSEEK_API_KEY"}]


def test_config_registro_absoluto_e_til(tmp_path):
    absoluto = (tmp_path / "x" / "r.toml").as_posix()
    assert _carregar(tmp_path, f'[saldos]\nregistro = "{absoluto}"')["saldos"]["registro"] == tmp_path / "x" / "r.toml"
    til = _carregar(tmp_path, '[saldos]\nregistro = "~/r.toml"')["saldos"]["registro"]
    assert til.is_absolute() and "~" not in str(til)


API = '[[saldos.api]]\nprovedor = "{}"\nnome = "{}"\nchave_env = "{}"\n'


@pytest.mark.parametrize(
    "extra,trecho",
    [
        ("[saldos]\nalerta_dias = 0", "alerta_dias"),
        ("[saldos]\nalerta_dias = true", "alerta_dias"),
        ('[saldos]\nalerta_dias = "7"', "alerta_dias"),
        ("[saldos]\nregistro = 3", "registro"),
        ('saldos = "x"', "tabela"),
        (API.format("gemini", "G", "GEMINI_KEY"), "provedor"),
        (API.format("openai", " ", "OPENAI_KEY"), "nome"),
        (API.format("openai", "A", "1ABC"), "chave_env"),
        (API.format("openai", "A", "TEM-HIFEN"), "chave_env"),
        (API.format("openai", "A", "sk-" + "a" * 40), "variável de ambiente"),
        (API.format("openai", "A", "A" * 65), "variável de ambiente"),
        (API.format("openai", "A", "OPENAI_KEY") + API.format("deepseek", "A", "DS_KEY"), "repetido"),
    ],
)
def test_config_erros(tmp_path, extra, trecho):
    with pytest.raises(config.ErroConfig, match=trecho):
        _carregar(tmp_path, extra)


def test_config_chave_colada_nao_aparece_na_mensagem_de_erro_so_orienta(tmp_path):
    with pytest.raises(config.ErroConfig) as e:
        _carregar(tmp_path, API.format("openai", "A", CHAVE))
    assert "só o nome" in str(e.value)


# ---------- registro manual ----------
def _e(d, saldo, recarga=0.0, moeda="USD"):
    return {"data": d, "saldo": saldo, "recarga": recarga, "moeda": moeda}


def test_registro_um_so_sem_previsao():
    r = saldos.interpretar_registro([_e(date(2026, 12, 1), 50.0)], HOJE)
    assert r["saldo"] == 50.0 and r["consumo_dia"] is None and r["dias_restantes"] is None
    assert r["atualizado_em"] == "2026-12-01" and r["moeda"] == "USD" and r["gasto_30d"] is None


def test_registro_consumo_com_recarga_e_dias_ja_passados():
    # 50 -> 40 em 5 dias (consumo 10); recarga 20 e saldo 45 em +5 dias (50-... 40+20-45 = 15)
    ent = [_e(date(2026, 12, 1), 50.0), _e(date(2026, 12, 6), 40.0), _e(date(2026, 12, 11), 45.0, recarga=20.0)]
    r = saldos.interpretar_registro(ent, date(2026, 12, 13))
    assert r["consumo_dia"] == 2.5  # 25 em 10 dias
    # 45 / 2,5 = 18 dias a partir de 11/12; já passaram 2
    assert r["dias_restantes"] == 16.0 and r["saldo"] == 45.0


def test_registro_consumo_negativo_conta_zero_e_sem_consumo_sem_previsao():
    ent = [_e(date(2026, 12, 1), 10.0), _e(date(2026, 12, 3), 30.0)]  # saldo subiu sem recarga anotada
    r = saldos.interpretar_registro(ent, HOJE)
    assert r["consumo_dia"] == 0.0 and r["dias_restantes"] is None


def test_registro_mesma_data_nao_divide_por_zero():
    ent = [_e(date(2026, 12, 1), 10.0), _e(date(2026, 12, 1), 8.0)]
    assert saldos.interpretar_registro(ent, HOJE)["consumo_dia"] is None


def test_registro_previsao_esgotada_fica_negativa():
    ent = [_e(date(2026, 11, 1), 30.0), _e(date(2026, 11, 11), 10.0)]  # 2 por dia; acabaria em 5 dias
    assert saldos.interpretar_registro(ent, date(2026, 12, 1))["dias_restantes"] == -15.0


REG = """
[[registro]]
nome = "DeepSeek pessoal"
data = 2026-12-06
saldo = 40.00
moeda = "usd"

[[registro]]
nome = "DeepSeek pessoal"
data = 2026-12-01
saldo = 50
moeda = "USD"

[[registro]]
nome = "Outra"
data = 2026-12-02
saldo = 5.5
moeda = "BRL"
recarga = 1
"""


def test_ler_registro_ordena_agrupa_e_normaliza(tmp_path):
    escrever(tmp_path / "r.toml", REG)
    contas = saldos.ler_registro(tmp_path / "r.toml")
    assert list(contas) == ["DeepSeek pessoal", "Outra"]
    assert [e["data"] for e in contas["DeepSeek pessoal"]] == [date(2026, 12, 1), date(2026, 12, 6)]
    assert contas["DeepSeek pessoal"][1]["moeda"] == "USD" and contas["Outra"][0]["recarga"] == 1.0


@pytest.mark.parametrize(
    "bloco,trecho",
    [
        ('nome = "A"\ndata = "2026-12-01"\nsaldo = 1\nmoeda = "USD"', "data"),
        ('nome = "A"\ndata = 2026-13-45\nsaldo = 1\nmoeda = "USD"', "TOML inválido"),
        ('nome = "A"\nsaldo = 1\nmoeda = "USD"', "data"),
        ('nome = "A"\ndata = 2026-12-01\nsaldo = "x"\nmoeda = "USD"', "saldo"),
        ('nome = "A"\ndata = 2026-12-01\nsaldo = 1', "moeda"),
        ('data = 2026-12-01\nsaldo = 1\nmoeda = "USD"', "nome"),
        ('nome = "A"\ndata = 2026-12-01\nsaldo = 1\nmoeda = "USD"\nrecarga = -1', "recarga"),
    ],
)
def test_ler_registro_erros(tmp_path, bloco, trecho):
    escrever(tmp_path / "r.toml", f"[[registro]]\n{bloco}\n")
    with pytest.raises(saldos.ErroSaldo, match=trecho):
        saldos.ler_registro(tmp_path / "r.toml")


def test_registro_arquivo_ausente_e_erro_da_origem_manual(tmp_path):
    cfg = cfg_para(tmp_path, fontes=["saldos"], saldos={"alerta_dias": 7, "registro": tmp_path / "nao.toml", "api": []})
    r = saldos.coletar(cfg, hoje=HOJE, agora=AGORA)
    assert list(r) == ["Registro manual"]
    assert r["Registro manual"]["origem"] == "manual" and "não encontrado" in r["Registro manual"]["erro"]
    assert r["Registro manual"]["saldo"] is None


# ---------- interpretação das APIs ----------
def test_anthropic_centavos_para_dolar_e_paginas():
    p1 = {"data": [{"cost": {"amount": "41280.000000"}}], "has_more": True, "next_page": "p2"}
    p2 = {"data": [{"results": [{"cost": {"amount": "1000.500000"}}]}], "has_more": False}
    r = saldos.interpretar_anthropic([p1, p2])
    assert saldos.interpretar_anthropic([p1])["gasto_30d"] == 412.80
    assert r["gasto_30d"] == 422.81 and r["consumo_dia"] == round(422.81 / 30, 4)
    assert r["saldo"] is None and r["moeda"] == "USD"


def test_openai_soma_buckets():
    pg = {
        "data": [
            {
                "results": [
                    {"amount": {"value": 1.25, "currency": "usd"}},
                    {"amount": {"value": 2.0, "currency": "usd"}},
                ]
            },
            {"results": [{"amount": {"value": 0.5, "currency": "usd"}}]},
            {"results": []},
        ]
    }
    r = saldos.interpretar_openai([pg, {"data": [{"results": [{"amount": {"value": 1}}]}]}])
    assert r["gasto_30d"] == 4.75 and r["moeda"] == "USD" and r["consumo_dia"] == round(4.75 / 30, 4)
    assert saldos.interpretar_openai([{"data": []}])["gasto_30d"] == 0.0


def test_openrouter_com_e_sem_limite():
    r = saldos.interpretar_openrouter({"data": {"limit_remaining": 12.5, "usage_weekly": 7.0}})
    assert r["saldo"] == 12.5 and r["consumo_dia"] == 1.0 and r["gasto_30d"] is None
    r = saldos.interpretar_openrouter({"data": {"limit_remaining": None, "usage_weekly": None}})
    assert r["saldo"] is None and r["consumo_dia"] is None


def test_deepseek_prefere_usd_e_avisa_sem_saldo():
    infos = [{"currency": "CNY", "total_balance": "100.00"}, {"currency": "USD", "total_balance": "12.34"}]
    r = saldos.interpretar_deepseek({"is_available": True, "balance_infos": infos})
    assert r["saldo"] == 12.34 and r["moeda"] == "USD" and "aviso" not in r
    r = saldos.interpretar_deepseek({"is_available": False, "balance_infos": infos[:1]})
    assert r["saldo"] == 100.0 and r["moeda"] == "CNY" and r["aviso"] == "conta sem saldo disponível para uso"
    with pytest.raises(saldos.ErroSaldo):
        saldos.interpretar_deepseek({"balance_infos": []})


# ---------- coleta com buscar falso (nenhum teste usa a rede) ----------
class Falso:
    def __init__(self, respostas):
        self.respostas, self.chamadas = respostas, []

    def __call__(self, url, cabecalhos, timeout=20):
        self.chamadas.append((url, cabecalhos))
        r = self.respostas[url.split("?")[0]] if isinstance(self.respostas, dict) else self.respostas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def _cfg(api=(), registro=None, alerta=7):
    return cfg_para(
        "x",
        fontes=["saldos"],
        saldos={"alerta_dias": alerta, "registro": registro, "api": [dict(a) for a in api]},
    )


def _api(prov, nome, var="VAR"):
    return {"provedor": prov, "nome": nome, "chave_env": var}


def test_anthropic_url_cabecalhos_e_paginacao():
    f = Falso(
        [
            {"data": [{"cost": {"amount": "30000.000000"}}], "has_more": True, "next_page": "a b"},
            {"data": [{"cost": {"amount": "11280.000000"}}], "has_more": False},
        ]
    )
    r = saldos.coletar(
        _cfg([_api("anthropic", "Anthropic")]), buscar=f, ambiente={"VAR": CHAVE}, hoje=HOJE, agora=AGORA
    )
    c = r["Anthropic"]
    assert c["gasto_30d"] == 412.80 and c["consumo_dia"] == round(412.8 / 30, 4) and c["saldo"] is None
    assert c["dias_restantes"] is None and c["origem"] == "api" and c["provedor"] == "anthropic" and c["erro"] is None
    u1, cab = f.chamadas[0]
    assert u1 == (
        "https://api.anthropic.com/v1/organizations/analytics/cost"
        "?starting_at=2026-11-10T12:00:00Z&ending_at=2026-12-10T12:00:00Z&limit=1000"
    )
    assert f.chamadas[1][0] == u1 + "&page=a%20b"
    assert cab == {
        "x-api-key": CHAVE,
        "anthropic-version": "2026-10-21",
        "anthropic-beta": "analytics-usage-cost-2026-08-24",
    }
    assert datetime.fromisoformat(c["atualizado_em"]) == AGORA


def test_paginacao_limitada_a_20_paginas_e_avisa():
    pg = {"data": [{"cost": {"amount": "100"}}], "has_more": True, "next_page": "n"}
    f = Falso([dict(pg) for _ in range(40)])
    c = saldos.coletar(_cfg([_api("anthropic", "A")]), buscar=f, ambiente={"VAR": CHAVE}, hoje=HOJE, agora=AGORA)["A"]
    assert len(f.chamadas) == 20 and c["gasto_30d"] == 20.0 and "parcial" in c["aviso"]


def test_openai_url_e_bearer():
    f = Falso(
        {
            "https://api.openai.com/v1/organization/costs": {
                "data": [{"results": [{"amount": {"value": 3, "currency": "usd"}}]}]
            }
        }
    )
    c = saldos.coletar(_cfg([_api("openai", "OAI")]), buscar=f, ambiente={"VAR": CHAVE}, hoje=HOJE, agora=AGORA)["OAI"]
    url, cab = f.chamadas[0]
    assert (
        url == f"https://api.openai.com/v1/organization/costs?start_time={int(AGORA.timestamp()) - 30 * 86400}&limit=31"
    )
    assert cab == {"Authorization": f"Bearer {CHAVE}"}
    assert c["gasto_30d"] == 3.0 and c["moeda"] == "USD"


def test_openrouter_e_deepseek_com_previsao():
    f = Falso(
        {
            "https://openrouter.ai/api/v1/key": {"data": {"limit_remaining": 10.0, "usage_weekly": 14.0}},
            "https://api.deepseek.com/user/balance": {
                "is_available": False,
                "balance_infos": [{"currency": "USD", "total_balance": "3.00"}],
            },
        }
    )
    cfg = _cfg([_api("openrouter", "OR", "A"), _api("deepseek", "DS", "B")])
    r = saldos.coletar(cfg, buscar=f, ambiente={"A": CHAVE, "B": CHAVE}, hoje=HOJE, agora=AGORA)
    assert r["OR"]["saldo"] == 10.0 and r["OR"]["consumo_dia"] == 2.0 and r["OR"]["dias_restantes"] == 5.0
    assert r["DS"]["saldo"] == 3.0 and r["DS"]["dias_restantes"] is None and "sem saldo" in r["DS"]["aviso"]


def test_variavel_ausente_ou_vazia_e_contas_isoladas():
    f = Falso({"https://api.deepseek.com/user/balance": {"balance_infos": [{"currency": "USD", "total_balance": "1"}]}})
    cfg = _cfg([_api("openai", "Sem", "NAO_EXISTE"), _api("openai", "Vazia", "VAZIA"), _api("deepseek", "DS", "B")])
    r = saldos.coletar(cfg, buscar=f, ambiente={"VAZIA": "  ", "B": CHAVE}, hoje=HOJE, agora=AGORA)
    assert r["Sem"]["erro"] == "variável de ambiente NAO_EXISTE não definida"
    assert r["Vazia"]["erro"] == "variável de ambiente VAZIA não definida"
    assert r["DS"]["erro"] is None and r["DS"]["saldo"] == 1.0
    assert len(f.chamadas) == 1  # sem chave, nem chama a API


def test_erro_http_401_nao_vaza_a_chave_nem_a_resposta_que_a_ecoa():
    eco = saldos.ErroSaldo("HTTP 401: " + saldos.sanear.sanear(f"invalid key {CHAVE} https://x.example/?k=1"))
    f = Falso({"https://api.openai.com/v1/organization/costs": eco})
    c = saldos.coletar(_cfg([_api("openai", "OAI")]), buscar=f, ambiente={"VAR": CHAVE}, hoje=HOJE, agora=AGORA)["OAI"]
    assert c["erro"].startswith("HTTP 401") and CHAVE not in json.dumps(c) and "https://" not in c["erro"]


def test_chave_ecoada_sem_prefixo_conhecido_e_removida():
    chave = "zzz" + "q" * 10  # curta e sem prefixo: o sanear sozinho não pegaria
    f = Falso({"https://api.deepseek.com/user/balance": saldos.ErroSaldo(f"HTTP 400: key {chave} ruim")})
    c = saldos.coletar(_cfg([_api("deepseek", "DS")]), buscar=f, ambiente={"VAR": chave}, hoje=HOJE, agora=AGORA)["DS"]
    assert chave not in c["erro"] and c["erro"].startswith("HTTP 400")


def test_resposta_inesperada_vira_erro_da_conta():
    f = Falso({"https://openrouter.ai/api/v1/key": {"outra": 1}})
    c = saldos.coletar(_cfg([_api("openrouter", "OR")]), buscar=f, ambiente={"VAR": CHAVE}, hoje=HOJE, agora=AGORA)[
        "OR"
    ]
    assert c["erro"] == "resposta inesperada de openrouter"


def test_nomes_repetidos_entre_api_e_registro_ganham_sufixo(tmp_path):
    escrever(tmp_path / "r.toml", REG.replace("DeepSeek pessoal", "DS"))
    f = Falso({"https://api.deepseek.com/user/balance": {"balance_infos": [{"currency": "USD", "total_balance": "1"}]}})
    cfg = _cfg([_api("deepseek", "DS")], registro=tmp_path / "r.toml")
    r = saldos.coletar(cfg, buscar=f, ambiente={"VAR": CHAVE}, hoje=HOJE, agora=AGORA)
    assert list(r) == ["DS", "DS (2)", "Outra"] and r["DS"]["origem"] == "api" and r["DS (2)"]["origem"] == "manual"
    assert r["DS (2)"]["provedor"] is None


# ---------- buscar (urllib simulado, sem rede) ----------
class _Resp:
    def __init__(self, corpo):
        self.corpo = corpo

    def read(self, n=-1):
        return self.corpo

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_buscar_ok_e_user_agent(monkeypatch):
    vistos = []

    def abrir(req, timeout):
        vistos.append((req.full_url, dict(req.header_items()), timeout))
        return _Resp(b'{"a": 1}')

    monkeypatch.setattr(saldos.urllib.request, "urlopen", abrir)
    assert saldos.buscar("https://x.example/a", {"X-Teste": "1"}) == {"a": 1}
    url, cab, timeout = vistos[0]
    assert cab["User-agent"].startswith("lampiao/") and cab["X-teste"] == "1" and timeout == 20


def test_buscar_http_error_sem_url_nem_chave(monkeypatch):
    import io
    import urllib.error

    def abrir(req, timeout):
        corpo = io.BytesIO(f'{{"erro":"chave {CHAVE} invalida", "x": "{"y" * 300}"}}'.encode())
        raise urllib.error.HTTPError(req.full_url, 401, "Unauthorized", {}, corpo)

    monkeypatch.setattr(saldos.urllib.request, "urlopen", abrir)
    with pytest.raises(saldos.ErroSaldo) as e:
        saldos.buscar("https://x.example/a?segredo=1", {"x-api-key": CHAVE})
    msg = str(e.value)
    assert msg.startswith("HTTP 401") and CHAVE not in msg and "x.example" not in msg and len(msg) <= 135


def test_buscar_erro_de_rede_so_o_tipo(monkeypatch):
    import urllib.error

    def abrir(req, timeout):
        raise urllib.error.URLError("falha em https://x.example/?k=segredo")

    monkeypatch.setattr(saldos.urllib.request, "urlopen", abrir)
    with pytest.raises(saldos.ErroSaldo) as e:
        saldos.buscar("https://x.example/", {})
    assert str(e.value) == "URLError"
    monkeypatch.setattr(saldos.urllib.request, "urlopen", lambda r, timeout: _Resp(b"nao e json"))
    with pytest.raises(saldos.ErroSaldo, match="JSONDecodeError"):
        saldos.buscar("https://x.example/", {})


# ---------- status, schema, ações, painel ----------
def _status(contas, alerta=7, gerado="2026-12-10T10:00:00-03:00"):
    st = {
        "versao": 2,
        "gerado_em": gerado,
        "lampiao": "0",
        "duracao_s": 0.1,
        "fontes": {"saldos": "ok"},
        "projetos": [],
        "worktrees": {},
        "saldos": contas,
    }
    st["acoes"] = acoes.derivar(st, {"saldos": {"alerta_dias": alerta}})
    return st


def _conta(**kw):
    c = {
        "origem": "manual",
        "provedor": None,
        "erro": None,
        "moeda": "USD",
        "saldo": 1234.5,
        "gasto_30d": None,
        "consumo_dia": 10.0,
        "dias_restantes": 20.0,
        "atualizado_em": "2026-12-01",
        "aviso": None,
    }
    c.update(kw)
    return c


def test_coleta_so_inclui_saldos_se_ligada(raiz, monkeypatch):
    assert "saldos" not in coleta.montar(cfg_para(raiz))
    monkeypatch.setattr(saldos, "coletar", lambda cfg: {"A": _conta()})
    st = coleta.montar(cfg_para(raiz, fontes=["projetos", "saldos"]))
    assert st["saldos"] == {"A": _conta()} and st["fontes"]["saldos"] == "ok"


def test_coleta_falha_da_fonte_nao_derruba(raiz, monkeypatch):
    def quebra(cfg):
        raise RuntimeError("boom")

    monkeypatch.setattr(saldos, "coletar", quebra)
    st = coleta.montar(cfg_para(raiz, fontes=["projetos", "saldos"]))
    assert st["saldos"] == {} and "erro" in st["fontes"]["saldos"] and st["projetos"]


def test_schema_valida_status_com_saldos():
    jsonschema = pytest.importorskip("jsonschema")
    from importlib import resources

    schema = json.loads(resources.files("lampiao").joinpath("schema/status-v2.json").read_text(encoding="utf-8"))
    contas = {
        "ok": _conta(),
        "erro": saldos._item("api", "openai", erro="HTTP 401"),
        "api": saldos._item("api", "anthropic", moeda="USD", gasto_30d=412.8, consumo_dia=13.76),
    }
    st = _status(contas)
    jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)
    st["saldos"]["ok"]["origem"] = "outra"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)


def test_chave_nunca_aparece_no_status_nem_no_html(tmp_path):
    # a API devolve erro que ecoa a chave; a chave está no ambiente
    eco = saldos.ErroSaldo(f"HTTP 401: invalid x-api-key {CHAVE}")
    f = Falso({"https://api.anthropic.com/v1/organizations/analytics/cost": eco})
    sal = saldos.coletar(
        _cfg([_api("anthropic", "Anthropic")]), buscar=f, ambiente={"VAR": CHAVE}, hoje=HOJE, agora=AGORA
    )
    st = _status(sal)
    alvo = tmp_path / "status.json"
    coleta.gravar(st, alvo)  # passa pela verificação de segredos
    assert CHAVE not in alvo.read_text(encoding="utf-8") and CHAVE not in painel.gerar(st)
    assert CHAVE[:12] not in json.dumps(st) and "Anthropic" in json.dumps(st)


def test_gravar_com_nome_longo_de_conta_nao_quebra(tmp_path):
    nome = "Conta_Pessoal_Console_Anthropic_2026"
    st = _status({nome: _conta(dias_restantes=2.0)})
    coleta.gravar(st, tmp_path / "s.json")
    assert any(nome in a["titulo"] for a in st["acoes"])


def _acoes_de(contas, alerta=7):
    return [(a["gravidade"], a["titulo"]) for a in _status(contas, alerta)["acoes"] if a["origem"] == "saldos"]


@pytest.mark.parametrize(
    "dias,esperado",
    [
        (-3.0, [("critica", "Saldo provavelmente esgotado: C")]),
        (0.0, [("critica", "Saldo provavelmente esgotado: C")]),
        (0.4, [("aviso", "Saldo acaba em cerca de 1 dia: C")]),
        (6.6, [("aviso", "Saldo acaba em cerca de 7 dias: C")]),
        (7.0, [("aviso", "Saldo acaba em cerca de 7 dias: C")]),
        (7.1, []),
        (8.0, []),
        (None, []),
    ],
)
def test_acoes_nos_limites(dias, esperado):
    assert _acoes_de({"C": _conta(dias_restantes=dias)}) == esperado


def test_acoes_respeitam_alerta_dias_do_config():
    assert _acoes_de({"C": _conta(dias_restantes=3.0)}, alerta=2) == []
    assert _acoes_de({"C": _conta(dias_restantes=3.0)}, alerta=3) != []
    st = _status({"C": _conta(dias_restantes=10.0)})
    assert [a for a in acoes.derivar(st) if a["origem"] == "saldos"] == []  # sem cfg: padrão 7
    st["saldos"]["C"]["dias_restantes"] = 7.0
    assert len([a for a in acoes.derivar(st) if a["origem"] == "saldos"]) == 1


def test_acoes_aviso_e_detalhe_formatado():
    st = _status({"C": _conta(dias_restantes=0.0, aviso="conta sem saldo disponível para uso")})
    por_titulo = {a["titulo"]: a for a in st["acoes"] if a["origem"] == "saldos"}
    assert "Atenção ao saldo: C" in por_titulo
    d = por_titulo["Saldo provavelmente esgotado: C"]
    assert d["detalhe"] == "Saldo de 1.234,50 USD, consumo de 10,00 USD por dia (em 01/12/2026)."
    assert d["gravidade"] == "critica" and d["chave"] == "saldo-esgotado:c"


def test_acoes_de_erro_orientam_conforme_o_tipo():
    contas = {
        "Var": saldos._item("api", "deepseek", erro="variável de ambiente X_KEY não definida"),
        "Adm": saldos._item("api", "anthropic", erro="HTTP 401: nope"),
        "Chave": saldos._item("api", "deepseek", erro="HTTP 403"),
        "Rede": saldos._item("api", "openai", erro="URLError"),
    }
    a = {x["titulo"]: x for x in _status(contas)["acoes"] if x["origem"] == "saldos"}
    assert all(x["gravidade"] == "aviso" for x in a.values()) and len(a) == 4
    assert "lampiao coletar" in a["Saldo indisponível: Var"]["como_resolver"]
    assert "ADMINISTRADOR" in a["Saldo indisponível: Adm"]["como_resolver"]
    assert "recusada" in a["Saldo indisponível: Chave"]["como_resolver"]
    assert "ADMINISTRADOR" not in a["Saldo indisponível: Chave"]["como_resolver"]
    assert "Tente de novo" in a["Saldo indisponível: Rede"]["como_resolver"]
    assert len({x["chave"] for x in a.values()}) == 4


def test_valor_pt():
    assert acoes.valor_pt(1234567.891, "USD") == "1.234.567,89 USD" and acoes.valor_pt(0.5) == "0,50"


def _pos(html, marca):
    return html.index(marca)


def _secao(html, id_):
    return html[html.index(f'<section id="{id_}"') :].split("</section>")[0]


def test_painel_secao_ordem_e_formatacao():
    contas = {
        "Manual <b>": _conta(dias_restantes=20.0),
        "Gasto": saldos._item("api", "anthropic", moeda="USD", gasto_30d=412.8, consumo_dia=13.76),
        "Acaba": _conta(dias_restantes=5.4, saldo=70.0, consumo_dia=13.0),
        "Zerou": _conta(dias_restantes=-2.0),
    }
    st = _status(contas)
    st["rotinas"] = {}
    h = painel.gerar(st)
    assert _pos(h, 'id="rotinas"') < _pos(h, 'id="saldos"') < _pos(h, 'id="fontes"')
    assert '<li><a href="#saldos">Saldos</a></li>' in h and '<h2 id="h-saldos">Saldos</h2>' in h
    assert "<dt>Previsão</dt>" in h and "<caption>" not in _secao(h, "saldos")
    assert "<h3>Manual &lt;b&gt;</h3>" in h and "Manual <b>" not in h
    assert "API anthropic" in h and "registro manual" in h
    assert "1.234,50 USD" in h and "412,80 USD" in h and "13,76 USD" in h
    assert "acaba em cerca de 20 dias (30/12/2026)" in h  # 10/12 + 20 dias, não destacada
    assert "<strong>acaba em cerca de 5 dias (15/12/2026)</strong>" in h  # dentro do alerta
    assert "<strong>provavelmente esgotado</strong>" in h
    assert '<time datetime="2026-12-01">01/12/2026</time>' in h
    assert (
        "Valores informativos, calculados a partir das APIs e do seu registro; confira sempre no site do provedor." in h
    )


def test_painel_conta_com_erro_e_aviso():
    st = _status(
        {
            "Quebrou": saldos._item("api", "openai", erro="HTTP 401: <script>x</script>"),
            "DS": _conta(
                origem="api", provedor="deepseek", aviso="conta sem saldo disponível para uso", dias_restantes=None
            ),
        }
    )
    h = painel.gerar(st)
    assert "Erro: HTTP 401: &lt;script&gt;x&lt;/script&gt;" in h and h.count("<script>") == 1
    assert "conta sem saldo disponível para uso" in h
    cartao = h[_pos(h, "<h3>Quebrou</h3>") :].split("</article>")[0]
    campos = re.findall(r"<dt>([^<]+)</dt>", cartao)
    assert campos == ["Origem", "Saldo", "Gasto em 30 dias", "Consumo por dia", "Previsão", "Atualizado em"]
    assert cartao.count("<dd>") == 6 and "Erro: HTTP 401" in cartao  # cada conta tem seu cartão com os seis campos


def test_painel_saldos_medidor_limitado_e_cores():
    contas = {
        "Longe": _conta(dias_restantes=400.0),
        "Zero": _conta(dias_restantes=-5.0),
        "Perto": _conta(dias_restantes=5.0),
        "Urgente": _conta(dias_restantes=1.0),
        "Sem": _conta(dias_restantes=None),
    }
    h = painel.gerar(_status(contas))
    ds = [int(x) for x in re.findall(r'class="medidor [^"]*" style="--d:(-?\d+)"', h)]
    assert ds == [100, 0, 17, 3, 0] and all(0 <= d <= 100 for d in ds)
    cls = re.findall(r'class="medidor (m-\w+)"', h)
    assert cls == ["m-ok", "m-critica", "m-aviso", "m-critica", "m-nenhum"]
    assert h.count('<article class="conta">') == 5


def test_painel_atualizado_em_data_e_hora_de_api():
    h = painel.gerar(_status({"A": _conta(atualizado_em="2026-12-10T12:00:00-03:00", origem="api", provedor="openai")}))
    assert "10/12/2026 12:00" in h


def test_painel_sem_saldos_nao_mostra_secao():
    st = _status({})
    del st["saldos"]
    h = painel.gerar(st)
    assert 'id="saldos"' not in h and 'href="#saldos"' not in h
    assert 'id="saldos"' in painel.gerar(_status({}))  # fonte ligada e sem contas: seção com o aviso


def test_rede_bloqueada_nos_testes():
    with pytest.raises(saldos.ErroSaldo, match="URLError"):
        saldos.buscar("https://api.deepseek.com/user/balance", {})


def test_exemplo_de_config_com_saldos_descomentado_e_valido(tmp_path):
    import re
    import tomllib
    from importlib import resources

    texto = resources.files("lampiao").joinpath("config.exemplo.toml").read_text(encoding="utf-8")
    bloco = texto[texto.index("# Saldos e gasto") :]
    ativo = "\n".join(re.sub(r"^# (?=\[|\w+ = )", "", ln) for ln in bloco.splitlines())
    arq = tmp_path / "config.toml"
    escrever(arq, f'raizes = ["{tmp_path.as_posix()}"]\nfontes = ["saldos"]\n{ativo}')
    cfg = config.carregar(arq)
    assert cfg["saldos"]["api"][0]["chave_env"] == "DEEPSEEK_API_KEY" and cfg["saldos"]["alerta_dias"] == 7
    (reg,) = tomllib.loads(ativo)["registro"]
    assert reg["moeda"] == "USD" and reg["data"] == date(2026, 12, 1)

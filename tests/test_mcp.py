"""Servidor MCP só leitura: despacho direto e, de ponta a ponta, como subprocesso via stdio."""

import json
import subprocess
import sys

import pytest

from lampiao import mcp
from tests.test_contexto import acao, status_de


def req(id_, metodo, params=None):
    m = {"jsonrpc": "2.0", "id": id_, "method": metodo}
    if params is not None:
        m["params"] = params
    return m


def chamar(nome, args=None):
    return req(1, "tools/call", {"name": nome, "arguments": args if args is not None else {}})


def rodar(tmp_path, linhas, status="status.json"):
    """Sobe `lampiao mcp`, manda as linhas (dict, str ou bytes) e devolve (respostas, código, stderr)."""
    dados = b"".join(
        (
            x
            if isinstance(x, bytes)
            else (x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)).encode("utf-8")
        )
        + b"\n"
        for x in linhas
    )
    p = subprocess.run(
        [sys.executable, "-m", "lampiao", "mcp", "--status", str(tmp_path / status)],
        input=dados,
        capture_output=True,
        timeout=60,
    )
    saida = [json.loads(x) for x in p.stdout.decode("utf-8").splitlines()]
    return saida, p.returncode, p.stderr.decode("utf-8")


@pytest.fixture
def st(tmp_path):
    status_de(tmp_path)
    return tmp_path / "status.json"


# ---------- despacho direto ----------
def test_initialize_versoes(st):
    for pedida, esperada in (("2024-11-05", "2024-11-05"), ("2025-06-18", "2025-06-18"), ("1999-01-01", "2025-11-25")):
        r = mcp.despachar(req(1, "initialize", {"protocolVersion": pedida}), st)["result"]
        assert r["protocolVersion"] == esperada
        assert r["capabilities"] == {"tools": {}} and r["serverInfo"]["name"] == "lampiao"
        assert r["instructions"]
    assert mcp.despachar(req(1, "initialize"), st)["result"]["protocolVersion"] == "2025-11-25"


def test_notificacao_nao_responde_e_ping(st):
    assert mcp.despachar({"jsonrpc": "2.0", "method": "notifications/initialized"}, st) is None
    assert mcp.despachar({"jsonrpc": "2.0", "method": "qualquer/coisa"}, st) is None
    assert mcp.despachar(req(7, "ping"), st) == {"jsonrpc": "2.0", "id": 7, "result": {}}


def test_erros_jsonrpc(st):
    assert mcp.despachar(req(1, "server/discover"), st)["error"]["code"] == -32601
    assert mcp.despachar({"jsonrpc": "2.0", "id": 3}, st)["error"]["code"] == -32600
    assert mcp.despachar([1], st)["error"]["code"] == -32600
    e = mcp.despachar(chamar("nao-existe"), st)["error"]
    assert e["code"] == -32602


def test_tools_list():
    tools = mcp.despachar(req(1, "tools/list"), "x")["result"]["tools"]
    assert [x["name"] for x in tools] == ["resumo", "acoes", "projeto"]
    for x in tools:
        assert x["annotations"] == {"readOnlyHint": True, "openWorldHint": False}
        assert x["inputSchema"]["type"] == "object" and x["description"] and x["title"]
    assert tools[0]["inputSchema"] == {"type": "object", "properties": {}, "additionalProperties": False}


def texto(resp):
    r = resp["result"]
    assert r["content"][0]["type"] == "text"
    return r["content"][0]["text"], r["isError"]


def test_ferramentas_direto(st):
    t, erro = texto(mcp.despachar(chamar("resumo"), st))
    assert not erro and "visão geral" in t
    t, erro = texto(mcp.despachar(chamar("acoes", {"gravidade": "aviso"}), st))
    assert not erro and t.count("\n") == 1 and "Git sujo" in t and "Rotina" not in t
    t, _ = texto(mcp.despachar(chamar("acoes", {"projeto": "app"}), st))
    assert t.count("- [") == 2
    t, _ = texto(mcp.despachar(chamar("acoes", {"projeto": "nenhum"}), st))
    assert t == "Nenhuma ação encontrada."
    t, erro = texto(mcp.despachar(chamar("projeto", {"id": "app"}), st))
    assert not erro and "## Lampião — App" in t


def test_acoes_limita_a_50(tmp_path):
    arq = status_de(tmp_path, acoes=[acao("aviso", f"A{i}", None) for i in range(60)])
    t, _ = texto(mcp.despachar(chamar("acoes"), arq))
    assert t.count("\n- [") + 1 == 50 and t.endswith("… e mais 10.")


@pytest.mark.parametrize(
    "nome,args",
    [
        ("resumo", {"x": 1}),
        ("acoes", {"gravidade": "enorme"}),
        ("acoes", {"gravidade": 3}),
        ("acoes", []),
        ("projeto", {}),
        ("projeto", {"id": ""}),
        ("projeto", {"id": "fantasma"}),
    ],
)
def test_argumentos_invalidos_viram_iserror(st, nome, args):
    t, erro = texto(mcp.despachar(chamar(nome, args), st))
    assert erro and t


def test_status_ausente_e_relido_a_cada_chamada(tmp_path):
    arq = tmp_path / "status.json"
    t, erro = texto(mcp.despachar(chamar("resumo"), arq))
    assert erro and t == f"Sem status.json em {arq}: rode lampiao atualizar."
    status_de(tmp_path)
    assert not texto(mcp.despachar(chamar("resumo"), arq))[1]
    arq.write_text("{quebrado", encoding="utf-8")
    assert texto(mcp.despachar(chamar("resumo"), arq))[1]


def test_projeto_inclui_worktrees(tmp_path):
    wt = {
        "app": {
            "base": "main",
            "erro": None,
            "itens": [
                {"pasta": "app", "branch": "main", "estado": "P"},
                {"pasta": "app-x", "branch": "f/x", "estado": "C"},
            ],
        }
    }
    arq = status_de(tmp_path, worktrees=wt)
    t, _ = texto(mcp.despachar(chamar("projeto", {"id": "app"}), arq))
    assert "### Worktrees" in t and "- app-x: branch f/x, mesclada e limpa" in t
    assert "- app: branch main, principal" in t
    t, _ = texto(mcp.despachar(chamar("projeto", {"id": "sub"}), arq))
    assert "Worktrees" not in t


# ---------- subprocesso via stdio ----------
def test_fluxo_completo_via_stdio(tmp_path):
    status_de(tmp_path)
    linhas = [
        req(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}}),
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        req(2, "ping"),
        req(3, "server/discover"),
        req(4, "tools/list"),
        req(5, "tools/call", {"name": "resumo", "arguments": {}}),
        req(6, "tools/call", {"name": "acoes", "arguments": {"gravidade": "critica"}}),
        req(7, "tools/call", {"name": "projeto", "arguments": {"id": "app"}}),
        req(8, "tools/call", {"name": "nao-existe"}),
        req(9, "tools/call", {"name": "projeto", "arguments": {}}),
        "isto não é json",
        {"jsonrpc": "2.0", "id": 10},
        req(11, "ping"),
    ]
    resp, rc, err = rodar(tmp_path, linhas)
    assert rc == 0 and err == ""
    por_id = {r["id"]: r for r in resp if r["id"] is not None}
    assert [r["id"] for r in resp if r["id"] is not None] == [
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11,
    ]  # nada para 'initialized'
    assert por_id[1]["result"]["protocolVersion"] == "2025-06-18"
    assert por_id[2]["result"] == {}
    assert por_id[3]["error"]["code"] == -32601
    assert [x["name"] for x in por_id[4]["result"]["tools"]] == ["resumo", "acoes", "projeto"]
    assert not por_id[5]["result"]["isError"] and "visão geral" in por_id[5]["result"]["content"][0]["text"]
    assert "Rotina falhou" in por_id[6]["result"]["content"][0]["text"]  # acentos intactos
    assert "## Lampião — App" in por_id[7]["result"]["content"][0]["text"]
    assert por_id[8]["error"]["code"] == -32602
    assert por_id[9]["result"]["isError"] is True
    assert [r for r in resp if r["id"] is None][0]["error"]["code"] == -32700
    assert por_id[10]["error"]["code"] == -32600
    assert por_id[11]["result"] == {}


def test_initialize_versao_nao_suportada_via_stdio(tmp_path):
    resp, rc, _ = rodar(tmp_path, [req(1, "initialize", {"protocolVersion": "2030-01-01"})])
    assert rc == 0 and resp[0]["result"]["protocolVersion"] == "2025-11-25"


def test_status_ausente_via_stdio(tmp_path):
    resp, rc, _ = rodar(tmp_path, [chamar("resumo")], status="nao-existe.json")
    assert rc == 0
    assert resp[0]["result"]["isError"] is True and "rode lampiao atualizar" in resp[0]["result"]["content"][0]["text"]


def test_acentos_chegam_intactos_via_stdio(tmp_path):
    arq = status_de(tmp_path, acoes=[acao("aviso", "Ação não salva — ç ã é 日本", "app", "Rode ‘git commit’.")])
    assert arq.exists()
    resp, _, _ = rodar(tmp_path, [chamar("acoes")])
    assert resp[0]["result"]["content"][0]["text"] == "- [Aviso] Ação não salva — ç ã é 日本 — Rode ‘git commit’."


def test_bytes_invalidos_e_linhas_vazias(tmp_path):
    status_de(tmp_path)
    resp, rc, _ = rodar(tmp_path, [b"\xff\xfe", b"", req(1, "ping")])
    assert rc == 0 and resp[0]["error"]["code"] == -32700 and resp[1]["result"] == {}


def test_fim_do_stdin_encerra_com_0(tmp_path):
    resp, rc, _ = rodar(tmp_path, [])
    assert resp == [] and rc == 0

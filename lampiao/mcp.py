"""Servidor MCP só leitura via stdio (JSON-RPC 2.0, uma mensagem por linha). Relê o status.json a cada chamada."""

import json
import sys

from lampiao import __version__, contexto
from lampiao import textos as t

SUPORTADAS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
INSTRUCOES = (
    "Servidor só leitura do Lampião: os dados são os do último lampiao atualizar; nada é executado nem gravado."
)
MAX_ACOES = 50
_VAZIO = {"type": "object", "properties": {}, "additionalProperties": False}
_ANOTACOES = {"readOnlyHint": True, "openWorldHint": False}
FERRAMENTAS = [
    {
        "name": "resumo",
        "title": "Resumo do que precisa de você",
        "description": "Visão geral: contagem de ações por gravidade e as mais importantes, de todos os projetos.",
        "inputSchema": _VAZIO,
        "annotations": _ANOTACOES,
    },
    {
        "name": "acoes",
        "title": "Ações que precisam de você",
        "description": "Lista até 50 ações, da mais grave à menos, com filtro opcional por gravidade e projeto.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gravidade": {"type": "string", "enum": list(t.GRAVIDADE), "description": "critica, aviso ou info"},
                "projeto": {"type": "string", "description": "id do projeto"},
            },
            "additionalProperties": False,
        },
        "annotations": _ANOTACOES,
    },
    {
        "name": "projeto",
        "title": "Situação de um projeto",
        "description": "Progresso, git, ações e worktrees de um projeto, pelo id.",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "id do projeto"}},
            "required": ["id"],
            "additionalProperties": False,
        },
        "annotations": _ANOTACOES,
    },
]


class ErroFerramenta(Exception):
    """Falha da ferramenta (vira resultado com isError, não erro JSON-RPC)."""


def _argumentos(args, permitidos, obrigatorios=()):
    if not isinstance(args, dict):
        raise ErroFerramenta("Os argumentos devem ser um objeto.")
    for k in args:
        if k not in permitidos:
            raise ErroFerramenta(f"Argumento desconhecido: {k}.")
    for k in obrigatorios:
        if not isinstance(args.get(k), str) or not args[k].strip():
            raise ErroFerramenta(f"O argumento '{k}' é obrigatório e deve ser um texto.")
    for k, v in args.items():
        if not isinstance(v, str):
            raise ErroFerramenta(f"O argumento '{k}' deve ser um texto.")


def _resumo(status, args):
    _argumentos(args, ())
    return contexto.texto_geral(status)


def _acoes(status, args):
    _argumentos(args, ("gravidade", "projeto"))
    grav, proj = args.get("gravidade"), args.get("projeto")
    if grav is not None and grav not in t.GRAVIDADE:
        raise ErroFerramenta(f"'gravidade' deve ser um destes: {', '.join(t.GRAVIDADE)}.")
    acoes = [
        a
        for a in status["acoes"]
        if (grav is None or a["gravidade"] == grav) and (proj is None or a.get("projeto_id") == proj)
    ]
    return "\n".join(contexto.linhas_acoes(acoes, MAX_ACOES)) or "Nenhuma ação encontrada."


def _projeto(status, args):
    _argumentos(args, ("id",), ("id",))
    p = contexto.achar_projeto(status, args["id"])
    if p is None:
        raise ErroFerramenta(t.CTX_SEM_PROJETO.format(ref=args["id"]))
    texto = contexto.texto_projeto(status, p)
    wt = contexto.texto_worktrees(status, p)
    return f"{texto}\n\n{wt}" if wt else texto


_IMPL = {"resumo": _resumo, "acoes": _acoes, "projeto": _projeto}


def _erro(id_, codigo, msg):
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": codigo, "message": msg}}


def _resultado(id_, r):
    return {"jsonrpc": "2.0", "id": id_, "result": r}


def _chamar(id_, params, caminho_status):
    if not isinstance(params, dict) or params.get("name") not in _IMPL:
        nome = params.get("name") if isinstance(params, dict) else None
        return _erro(id_, -32602, f"Ferramenta desconhecida: {nome}")
    try:
        status, erro = contexto.carregar(caminho_status)
        if erro:
            raise ErroFerramenta(erro)
        texto, falhou = _IMPL[params["name"]](status, params.get("arguments", {})), False
    except ErroFerramenta as e:
        texto, falhou = str(e), True
    return _resultado(id_, {"content": [{"type": "text", "text": texto}], "isError": falhou})


def despachar(msg, caminho_status):
    """Resposta (dict) para uma mensagem JSON-RPC já decodificada, ou None se não há o que responder."""
    if not isinstance(msg, dict):
        return _erro(None, -32600, "Requisição inválida")
    id_ = msg.get("id")
    metodo = msg.get("method")
    if not isinstance(metodo, str):
        return _erro(id_, -32600, "Requisição inválida: falta 'method'")
    if "id" not in msg:  # notificação: nunca se responde
        return None
    params = msg.get("params")
    if metodo == "initialize":
        pedida = params.get("protocolVersion") if isinstance(params, dict) else None
        return _resultado(
            id_,
            {
                "protocolVersion": pedida if pedida in SUPORTADAS else SUPORTADAS[0],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "lampiao", "version": __version__},
                "instructions": INSTRUCOES,
            },
        )
    if metodo == "ping":
        return _resultado(id_, {})
    if metodo == "tools/list":
        return _resultado(id_, {"tools": FERRAMENTAS})
    if metodo == "tools/call":
        return _chamar(id_, params, caminho_status)
    return _erro(id_, -32601, "Method not found")


def _linha(dado):
    return (json.dumps(dado, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


def servir(entrada, saida, caminho_status):
    """Lê linhas de `entrada` (binário) e escreve respostas em `saida` (binário) até o fim da entrada."""
    for bruto in entrada:
        if not bruto.strip():
            continue
        try:
            resp = despachar(json.loads(bruto.decode("utf-8")), caminho_status)
        except ValueError:  # JSON inválido ou UTF-8 inválido
            resp = _erro(None, -32700, "Parse error")
        except Exception as e:  # nada derruba o servidor; o detalhe vai para o stderr, nunca para o stdout
            print(f"lampiao mcp: erro interno ({type(e).__name__}: {e})", file=sys.stderr)
            resp = _erro(None, -32603, "Internal error")
        if resp is not None:
            saida.write(_linha(resp))
            saida.flush()


def executar(args, caminho_status):
    servir(sys.stdin.buffer, sys.stdout.buffer, caminho_status)
    return 0

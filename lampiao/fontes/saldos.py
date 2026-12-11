"""Saldos e gasto: registro manual (TOML do usuário) e APIs (Anthropic, OpenAI, OpenRouter, DeepSeek).

A chave de API nunca é guardada: o config traz só o NOME da variável de ambiente, lida na hora da requisição.
"""

import json
import os
import tomllib
import urllib.error
import urllib.request
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

from lampiao import __version__, sanear

MAX_PAGINAS = 20
CAMPOS = ("moeda", "saldo", "gasto_30d", "consumo_dia", "dias_restantes", "atualizado_em", "aviso")


class ErroSaldo(Exception):
    """Falha de uma conta; a mensagem já é segura para ir ao status."""


def buscar(url, cabecalhos, timeout=20):
    """GET que devolve o JSON. Nunca inclui URL, cabeçalhos ou a chave na exceção."""
    req = urllib.request.Request(url, headers={"User-Agent": f"lampiao/{__version__}", **cabecalhos})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            corpo = sanear.sanear(e.read(500).decode("utf-8", "replace"))[:120]
        except Exception:
            corpo = ""
        raise ErroSaldo(f"HTTP {e.code}: {corpo}" if corpo else f"HTTP {e.code}") from None
    except Exception as e:
        raise ErroSaldo(type(e).__name__) from None


# ---------- registro manual ----------
def _numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def ler_registro(caminho):
    """{nome: [entradas ordenadas por data]}; levanta ErroSaldo com mensagem clara."""
    p = Path(caminho)
    try:
        bruto = tomllib.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ErroSaldo(f"arquivo de registro não encontrado: {p.name}") from None
    except (OSError, UnicodeDecodeError):
        raise ErroSaldo(f"não consegui ler o arquivo de registro: {p.name}") from None
    except tomllib.TOMLDecodeError as e:
        raise ErroSaldo(f"TOML inválido no registro: {e}") from None
    itens = bruto.get("registro", [])
    if not isinstance(itens, list) or not all(isinstance(x, dict) for x in itens):
        raise ErroSaldo("'registro' deve ser uma lista de tabelas: [[registro]].")
    contas = {}
    for n, x in enumerate(itens, 1):
        onde = f"[[registro]] nº {n}"
        nome, moeda, saldo, recarga = x.get("nome"), x.get("moeda"), x.get("saldo"), x.get("recarga", 0)
        d = x.get("data")
        if not isinstance(nome, str) or not nome.strip():
            raise ErroSaldo(f"{onde}: 'nome' deve ser um texto não vazio.")
        if isinstance(d, datetime):
            d = d.date()
        if not isinstance(d, date):
            raise ErroSaldo(f"{onde}: 'data' deve ser uma data TOML, sem aspas (ex.: data = 2026-12-01).")
        if not _numero(saldo):
            raise ErroSaldo(f"{onde}: 'saldo' deve ser um número.")
        if not isinstance(moeda, str) or not moeda.strip():
            raise ErroSaldo(f"{onde}: 'moeda' deve ser um texto não vazio (ex.: \"USD\").")
        if not _numero(recarga) or recarga < 0:
            raise ErroSaldo(f"{onde}: 'recarga' deve ser um número maior ou igual a zero.")
        contas.setdefault(nome, []).append(
            {"data": d, "saldo": float(saldo), "moeda": moeda.strip().upper(), "recarga": float(recarga)}
        )
    return {n: sorted(e, key=lambda e: e["data"]) for n, e in contas.items()}


def interpretar_registro(entradas, hoje):
    """Previsão de uma conta a partir das entradas (ordenadas por data). Função pura."""
    ult = entradas[-1]
    consumo = sum(
        max(0.0, a["saldo"] + b["recarga"] - b["saldo"]) for a, b in zip(entradas, entradas[1:], strict=False)
    )
    dias = (ult["data"] - entradas[0]["data"]).days
    por_dia = consumo / dias if len(entradas) >= 2 and dias > 0 else None
    restantes = None
    if por_dia:
        restantes = round(ult["saldo"] / por_dia - (hoje - ult["data"]).days, 1)
    return {
        "moeda": ult["moeda"],
        "saldo": round(ult["saldo"], 2),
        "gasto_30d": None,
        "consumo_dia": None if por_dia is None else round(por_dia, 4),
        "dias_restantes": restantes,
        "atualizado_em": ult["data"].isoformat(),
        "aviso": None,
    }


# ---------- APIs: interpretação pura ----------
def _previsao(saldo, consumo_dia):
    return round(saldo / consumo_dia, 1) if saldo is not None and consumo_dia and consumo_dia > 0 else None


def _linhas_anthropic(pagina):
    for x in pagina.get("data", []):
        yield from x["results"] if "results" in x else [x]


def interpretar_anthropic(paginas):
    """A API devolve centavos (string com casas decimais): divide por 100."""
    centavos = sum(float(r["cost"]["amount"]) for p in paginas for r in _linhas_anthropic(p))
    gasto = round(centavos / 100, 2)
    return {"moeda": "USD", "saldo": None, "gasto_30d": gasto, "consumo_dia": round(gasto / 30, 4)}


def interpretar_openai(paginas):
    total, moeda = 0.0, None
    for p in paginas:
        for bucket in p.get("data", []):
            for r in bucket.get("results", []):
                total += float(r["amount"]["value"])
                moeda = moeda or r["amount"].get("currency")
    gasto = round(total, 2)
    return {
        "moeda": (moeda or "USD").upper(),
        "saldo": None,
        "gasto_30d": gasto,
        "consumo_dia": round(gasto / 30, 4),
    }


def interpretar_openrouter(resp):
    d = resp["data"]
    restante, semanal = d.get("limit_remaining"), d.get("usage_weekly")
    return {
        "moeda": "USD",
        "saldo": float(restante) if _numero(restante) else None,
        "gasto_30d": None,
        "consumo_dia": round(semanal / 7, 4) if _numero(semanal) else None,
    }


def interpretar_deepseek(resp):
    infos = resp["balance_infos"]
    if not infos:
        raise ErroSaldo("resposta sem saldo")
    b = next((i for i in infos if i.get("currency") == "USD"), infos[0])
    r = {
        "moeda": str(b["currency"]).upper(),
        "saldo": float(b["total_balance"]),
        "gasto_30d": None,
        "consumo_dia": None,
    }
    if resp.get("is_available") is False:
        r["aviso"] = "conta sem saldo disponível para uso"
    return r


# ---------- APIs: requisição ----------
def _paginar(url, cabecalhos, buscar):
    """(páginas, truncado): segue `next_page` enquanto `has_more`, no máximo MAX_PAGINAS."""
    paginas, atual = [], url
    for _ in range(MAX_PAGINAS):
        p = buscar(atual, cabecalhos)
        paginas.append(p)
        if not p.get("has_more") or not p.get("next_page"):
            return paginas, False
        atual = f"{url}&page={quote(str(p['next_page']), safe='')}"
    return paginas, True


def _anthropic(chave, buscar, agora):
    utc = agora.astimezone(UTC)
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    url = (
        "https://api.anthropic.com/v1/organizations/analytics/cost"
        f"?starting_at={(utc - timedelta(days=30)).strftime(fmt)}&ending_at={utc.strftime(fmt)}&limit=1000"
    )
    cab = {"x-api-key": chave, "anthropic-version": "2026-10-21", "anthropic-beta": "analytics-usage-cost-2026-08-24"}
    paginas, truncado = _paginar(url, cab, buscar)
    r = interpretar_anthropic(paginas)
    if truncado:
        r["aviso"] = f"gasto parcial: mais de {MAX_PAGINAS} páginas de resposta"
    return r


def _openai(chave, buscar, agora):
    inicio = int((agora - timedelta(days=30)).timestamp())
    url = f"https://api.openai.com/v1/organization/costs?start_time={inicio}&limit=31"
    paginas, truncado = _paginar(url, {"Authorization": f"Bearer {chave}"}, buscar)
    r = interpretar_openai(paginas)
    if truncado:
        r["aviso"] = f"gasto parcial: mais de {MAX_PAGINAS} páginas de resposta"
    return r


def _openrouter(chave, buscar, agora):
    return interpretar_openrouter(buscar("https://openrouter.ai/api/v1/key", {"Authorization": f"Bearer {chave}"}))


def _deepseek(chave, buscar, agora):
    return interpretar_deepseek(buscar("https://api.deepseek.com/user/balance", {"Authorization": f"Bearer {chave}"}))


PROVEDORES = {"anthropic": _anthropic, "openai": _openai, "openrouter": _openrouter, "deepseek": _deepseek}


# ---------- coleta ----------
def _item(origem, provedor=None, erro=None, **campos):
    item = {"origem": origem, "provedor": provedor, "erro": erro, **dict.fromkeys(CAMPOS)}
    item.update(campos)
    return item


def _conta_api(conta, buscar, ambiente, agora):
    var, prov = conta["chave_env"], conta["provedor"]
    chave = (ambiente.get(var) or "").strip()
    try:
        if not chave:
            raise ErroSaldo(f"variável de ambiente {var} não definida")
        campos = PROVEDORES[prov](chave, buscar, agora)
        campos["dias_restantes"] = _previsao(campos["saldo"], campos["consumo_dia"])
        campos["atualizado_em"] = agora.astimezone().isoformat(timespec="seconds")
        return _item("api", prov, **campos)
    except ErroSaldo as e:
        msg = str(e)
    except Exception:  # resposta fora do formato esperado; só o tipo, nunca o conteúdo
        msg = f"resposta inesperada de {prov}"
    if chave:
        msg = msg.replace(chave, sanear.OCULTO)
    return _item("api", prov, erro=sanear.sanear(msg)[:200])


def coletar(cfg, buscar=buscar, ambiente=os.environ, hoje=None, agora=None):
    """{nome: conta}; cada conta é isolada, e o erro de uma não afeta as outras."""
    c = cfg["saldos"]
    agora = agora or datetime.now(UTC)
    hoje = hoje or date.today()
    saida = {}

    def por(nome, item):
        n, base = 2, nome
        while nome in saida:
            nome, n = f"{base} ({n})", n + 1
        saida[nome] = item

    for conta in c["api"]:
        por(conta["nome"], _conta_api(conta, buscar, ambiente, agora))
    if c["registro"]:
        try:
            for nome, entradas in ler_registro(c["registro"]).items():
                por(nome, _item("manual", **interpretar_registro(entradas, hoje)))
        except ErroSaldo as e:
            por("Registro manual", _item("manual", erro=sanear.sanear(str(e))[:200]))
    return saida

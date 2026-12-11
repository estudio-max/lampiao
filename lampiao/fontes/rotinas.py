"""Rotinas agendadas: Agendador do Windows, cron local e cron remoto por SSH (um `crontab -l` por servidor)."""

import json
import re
import subprocess
import sys

from lampiao import sanear
from lampiao import textos as t
from lampiao.fontes import SEM_JANELA

PS_WINDOWS = (
    "[Console]::OutputEncoding=[Text.Encoding]::UTF8; "
    "Get-ScheduledTask | Where-Object { $_.TaskPath -notlike '\\Microsoft\\*' } | ForEach-Object { "
    "$i = $_ | Get-ScheduledTaskInfo; "
    "[pscustomobject]@{ "
    "nome = $_.TaskName; pasta = $_.TaskPath; estado = [string]$_.State; "
    "ultima = $(if ($i.LastRunTime) { $i.LastRunTime.ToString('o') } else { $null }); "
    "resultado = [int64]$i.LastTaskResult; "
    "proxima = $(if ($i.NextRunTime) { $i.NextRunTime.ToString('o') } else { $null }); "
    "acao = (($_.Actions | ForEach-Object { ($_.Execute + ' ' + $_.Arguments).Trim() }) -join '; ') "
    "} } | ConvertTo-Json -Compress -Depth 3"
)

_AMBIENTE = re.compile(r"^[A-Za-z_]\w*\s*=")


def _resultados_windows():
    return {0: t.ROT_OK, 0x41301: t.ROT_EM_EXECUCAO, 0x41303: t.ROT_NUNCA, 0x41302: t.ROT_DESATIVADA}


def runner(args, timeout=30):
    """(returncode, stdout, stderr). Comando ausente ou tempo esgotado levantam; `coletar` os trata por origem."""
    p = subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
        creationflags=SEM_JANELA,
        timeout=timeout,
    )
    return p.returncode, p.stdout, p.stderr


def _item(nome, agenda, comando, ultima, proxima, resultado, falhou):
    comando = sanear.sanear(comando)[:300]
    return {
        "nome": sanear.sanear(nome),
        "agenda": agenda,
        "comando": comando,
        "ultima_execucao": ultima,
        "proxima_execucao": proxima,
        "resultado": resultado,
        "falhou": falhou,
    }


def _data_windows(v):
    """ISO ou None; ano < 2000 é o 'nunca rodou' do Windows (1999-11-30)."""
    if not isinstance(v, str) or not v:
        return None
    try:
        return v if int(v[:4]) >= 2000 else None
    except ValueError:
        return None


def interpretar_windows(texto):
    texto = (texto or "").strip()
    if not texto:
        return []
    dados = json.loads(texto)
    if isinstance(dados, dict):
        dados = [dados]
    itens = []
    resultados = _resultados_windows()
    for d in dados:
        res = d.get("resultado")
        res = res & 0xFFFFFFFF if isinstance(res, int) else 0x41303
        if str(d.get("estado")) == "Disabled":
            rotulo, falhou = t.ROT_DESATIVADA, False
        elif res in resultados:
            rotulo, falhou = resultados[res], False
        else:
            rotulo, falhou = t.ROT_FALHOU.format(codigo=f"0x{res:X}"), True
        itens.append(
            _item(
                str(d.get("nome") or ""),
                None,
                str(d.get("acao") or ""),
                _data_windows(d.get("ultima")),
                _data_windows(d.get("proxima")),
                rotulo,
                falhou,
            )
        )
    return itens


def interpretar_crontab(texto):
    itens = []
    for linha in (texto or "").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or _AMBIENTE.match(linha):
            continue
        if linha.startswith("@"):
            partes = linha.split(None, 1)
            agenda, comando = partes[0], partes[1] if len(partes) > 1 else ""
        else:
            partes = linha.split(None, 5)
            if len(partes) < 6:
                continue
            agenda, comando = " ".join(partes[:5]), partes[5]
        comando = sanear.sanear(comando)
        itens.append(_item(comando[:60], agenda, comando, None, None, t.ROT_SEM_REGISTRO, False))
    return itens


def filtrar(itens, filtro):
    if not filtro:
        return itens
    fs = [f.lower() for f in filtro]
    return [i for i in itens if any(f in i["nome"].lower() or f in i["comando"].lower() for f in fs)]


def _crontab(rc, out, err):
    if rc != 0:
        if "no crontab for" in err.lower():
            return []
        raise RuntimeError(t.ROT_ERRO_CRONTAB.format(rc=rc, erro=err.strip()[:150]))
    return interpretar_crontab(out)


def _windows(rc, out, err):
    if rc != 0:
        raise RuntimeError(t.ROT_ERRO_POWERSHELL.format(rc=rc, erro=err.strip()[:150]))
    try:
        return interpretar_windows(out)
    except (ValueError, AttributeError) as e:
        raise RuntimeError(t.ROT_ERRO_SAIDA) from e


def _origem(run, args, leitor, filtro, segredos=(), nome=None):
    try:
        itens = filtrar(leitor(*run(args)), filtro)
        return {"erro": None, "itens": itens}
    except FileNotFoundError:
        msg = t.ROT_NAO_ENCONTRADO.format(comando=args[0])
    except subprocess.TimeoutExpired:
        msg = t.ROT_TEMPO_ESGOTADO.format(comando=args[0])
    except Exception as e:
        msg = str(e) or type(e).__name__
    for s in segredos:  # o destino do ssh nunca vai para o status
        if s:
            msg = msg.replace(s, nome)
    return {"erro": sanear.sanear(msg)[:200], "itens": []}


def coletar(cfg, run=runner, plataforma=sys.platform):
    """{origem: {erro, itens}}; uma origem com erro não afeta as outras."""
    c = cfg["rotinas"]
    saida = {}
    if c["locais"]:
        if plataforma == "win32":
            args = ["powershell", "-NoProfile", "-NonInteractive", "-Command", PS_WINDOWS]
            saida["local"] = _origem(run, args, _windows, c["filtro"])
        else:
            saida["local"] = _origem(run, ["crontab", "-l"], _crontab, c["filtro"])
    for s in c["ssh"]:
        d = s["destino"]
        args = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--", d, "crontab -l"]
        host = d.rpartition("@")[2]
        saida[s["nome"]] = _origem(run, args, _crontab, c["filtro"], (d, host), s["nome"])
    return saida

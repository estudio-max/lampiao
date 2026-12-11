import argparse
import json
import os
import re
import sys
from importlib import resources
from pathlib import Path

from lampiao import __version__, agendar, bandeja, coleta, config, contexto, idioma, mcp, painel, sanear
from lampiao import textos as t


def _coletar_e_gravar(config_arg, saida, imprimir=True):
    """Coleta e grava o status. Devolve (código, status, mensagem de erro); só imprime se `imprimir`."""

    def falha(rc, msg):
        if imprimir:
            print(f"lampiao: {msg}", file=sys.stderr)
        return rc, None, msg

    try:
        cfg = config.carregar(config_arg)
    except config.ErroConfig as e:
        return falha(2, str(e))
    status = coleta.montar(cfg)
    try:
        coleta.gravar(status, Path(saida))
    except ValueError as e:
        return falha(3, t.CLI_SEGREDOS.format(erro=e))
    if imprimir:
        acoes = status["acoes"]
        criticas = sum(a["gravidade"] == "critica" for a in acoes)
        print(
            t.CLI_COLETA_OK.format(
                projetos=len(status["projetos"]),
                acoes=len(acoes),
                criticas=criticas,
                duracao=status["duracao_s"],
                saida=saida,
            )
        )
    return 0, status, None


def _coletar(args):
    return _coletar_e_gravar(args.config, args.saida)[0]


def _gerar_painel(status, saida, imprimir=True):
    """Gera e grava o painel. Devolve (código, mensagem de erro)."""

    def falha(rc, msg):
        if imprimir:
            print(f"lampiao: {msg}", file=sys.stderr)
        return rc, msg

    try:
        sanear.verificar_status(status)
    except ValueError as e:
        return falha(3, t.CLI_SEGREDOS.format(erro=e))
    try:
        html = painel.gerar(status)
    except (KeyError, TypeError, AttributeError) as e:
        return falha(4, t.CLI_STATUS_MALFORMADO.format(tipo=type(e).__name__, erro=e))
    painel.gravar(html, saida)
    if imprimir:
        print(t.CLI_PAINEL_OK.format(saida=saida))
    return 0, None


def atualizar(config_arg, pasta_arg=None, imprimir=True):
    """Coleta e gera o painel (o que `lampiao atualizar` faz). Devolve (código, status ou None, mensagem de erro)."""
    pasta = Path(pasta_arg) if pasta_arg else config.caminho(config_arg).parent
    rc, status, erro = _coletar_e_gravar(config_arg, pasta / "status.json", imprimir)
    if rc:
        return rc, None, erro
    rc, erro = _gerar_painel(status, pasta / "painel.html", imprimir)
    return rc, (status if rc == 0 else None), erro


def _atualizar(args):
    return atualizar(args.config, args.pasta)[0]


def _agendar(args):
    if not agendar.MIN <= args.minutos <= agendar.MAX:
        print(f"lampiao: {t.CLI_MINUTOS_ERRO.format(min=agendar.MIN, max=agendar.MAX)}", file=sys.stderr)
        return 2
    cfg = config.caminho(args.config)
    pasta = Path(args.pasta) if args.pasta else cfg.parent
    print(
        agendar.texto(sys.platform, sys.executable, os.path.abspath(cfg), os.path.abspath(pasta), args.minutos),
        end="",
    )
    return 0


def _ocultar(args):
    arq = config.caminho(args.config).parent / config.ARQ_OCULTOS
    try:
        if args.listar:
            for i in config.ler_ocultos(arq):
                print(i)
            return 0
        if not args.itens:
            print(f"lampiao: {t.CLI_OCULTAR_SEM_ITEM}", file=sys.stderr)
            return 2
        if any(re.search(r"[\s#]", i) for i in args.itens):
            print(f"lampiao: {t.CLI_OCULTAR_ITEM_INVALIDO}", file=sys.stderr)
            return 2
        config.alterar_ocultos(arq, args.itens, desfazer=args.desfazer)
    except (config.ErroConfig, OSError) as e:
        print(f"lampiao: {e}", file=sys.stderr)
        return 2
    print(f"{t.CLI_OCULTAR_REMOVIDOS if args.desfazer else t.CLI_OCULTAR_ACRESCENTADOS} {arq}: {', '.join(args.itens)}")
    return 0


def _gerar(args):
    try:
        status = json.loads(Path(args.status).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"lampiao: {t.CLI_STATUS_ILEGIVEL.format(status=args.status, erro=e)}", file=sys.stderr)
        return 4
    if not isinstance(status, dict) or status.get("versao") != 2:
        print(f"lampiao: {t.CLI_STATUS_SEM_V2}", file=sys.stderr)
        return 4
    if args.idioma_fixado is None and t.normalizar(status.get("idioma")):  # status antigo, sem idioma: pt-BR
        t.usar(status["idioma"])
    return _gerar_painel(status, args.saida)[0]


def _bandeja(args):
    return bandeja.executar(args)


def _contexto(args):
    return contexto.executar(args)


def _mcp(args):
    pasta = config.caminho(args.config).parent
    return mcp.executar(args, Path(args.status) if args.status else pasta / "status.json")


def _exemplo_config(_args):
    texto = resources.files("lampiao").joinpath(t.ARQ_EXEMPLO).read_text(encoding="utf-8")
    print(texto, end="")
    return 0


def main(argv=None):
    for f in (sys.stdout, sys.stderr):  # saída sempre UTF-8, mesmo redirecionada (o config.toml precisa ser UTF-8)
        try:
            f.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    argv = sys.argv[1:] if argv is None else list(argv)
    fixado, rc = idioma.preparar(argv)  # antes do parser: o --help já sai no idioma escolhido
    if rc:
        return rc
    p = argparse.ArgumentParser(prog="lampiao", description=t.CLI_DESCRICAO)
    p.add_argument("--version", action="version", version=f"lampiao {__version__}")
    p.add_argument("--idioma", default=argparse.SUPPRESS, help=t.CLI_H_IDIOMA)
    sub = p.add_subparsers(dest="comando")

    def novo(nome, ajuda):
        sp = sub.add_parser(nome, help=ajuda)
        sp.add_argument("--idioma", default=argparse.SUPPRESS, help=t.CLI_H_IDIOMA)
        return sp

    c = novo("coletar", t.CLI_H_COLETAR)
    c.add_argument("--config", help=t.CLI_H_CONFIG)
    c.add_argument("--saida", default="status.json", help=t.CLI_H_SAIDA_STATUS)
    c.set_defaults(func=_coletar)
    g = novo("gerar", t.CLI_H_GERAR)
    g.add_argument("--status", default="status.json", help=t.CLI_H_STATUS_ENTRADA)
    g.add_argument("--saida", default="painel.html", help=t.CLI_H_SAIDA_PAINEL)
    g.set_defaults(func=_gerar)
    a = novo("atualizar", t.CLI_H_ATUALIZAR)
    a.add_argument("--config", help=t.CLI_H_CONFIG)
    a.add_argument("--pasta", help=t.CLI_H_PASTA)
    a.set_defaults(func=_atualizar)
    ag = novo("agendar", t.CLI_H_AGENDAR)
    ag.add_argument("--config", help=t.CLI_H_CONFIG)
    ag.add_argument("--pasta", help=t.CLI_H_PASTA_AGENDAR)
    ag.add_argument("--minutos", type=int, default=60, help=t.CLI_H_MINUTOS.format(min=agendar.MIN, max=agendar.MAX))
    ag.set_defaults(func=_agendar)
    o = novo("ocultar", t.CLI_H_OCULTAR)
    o.add_argument("itens", nargs="*", help=t.CLI_H_ITENS)
    o.add_argument("--desfazer", action="store_true", help=t.CLI_H_DESFAZER)
    o.add_argument("--listar", action="store_true", help=t.CLI_H_LISTAR)
    o.add_argument("--config", help=t.CLI_H_CONFIG)
    o.set_defaults(func=_ocultar)
    ba = novo("bandeja", t.CLI_H_BANDEJA)
    bandeja.argumentos(ba)
    ba.set_defaults(func=_bandeja)
    cx = novo("contexto", t.CLI_H_CONTEXTO)
    cx.add_argument("projeto", nargs="?", help=t.CLI_H_PROJETO)
    cx.add_argument("--config", help=t.CLI_H_CONFIG)
    cx.add_argument("--status", help=t.CLI_H_STATUS_LER)
    cx.add_argument("--max", type=int, default=contexto.MAX_PADRAO, help=t.CLI_H_MAX)
    cx.set_defaults(func=_contexto)
    mc = novo("mcp", t.CLI_H_MCP)
    mc.add_argument("--config", help=t.CLI_H_CONFIG)
    mc.add_argument("--status", help=t.CLI_H_STATUS_LER)
    mc.set_defaults(func=_mcp)
    e = novo("exemplo-config", t.CLI_H_EXEMPLO)
    e.set_defaults(func=_exemplo_config)
    args = p.parse_args(argv)
    if not hasattr(args, "func"):
        p.print_help()
        return 0
    args.idioma_fixado = fixado
    if hasattr(args, "config"):
        idioma.aplicar_config(args.config, fixado)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

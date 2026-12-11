import argparse
import json
import os
import re
import sys
from importlib import resources
from pathlib import Path

from lampiao import __version__, agendar, bandeja, coleta, config, contexto, mcp, painel, sanear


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
        return falha(3, f"verificação de segredos falhou, nada foi gravado ({e})")
    if imprimir:
        acoes = status["acoes"]
        criticas = sum(a["gravidade"] == "critica" for a in acoes)
        print(
            f"{len(status['projetos'])} projetos, {len(acoes)} ações ({criticas} críticas) "
            f"em {status['duracao_s']} s -> {saida}"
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
        return falha(3, f"verificação de segredos falhou, nada foi gravado ({e})")
    try:
        html = painel.gerar(status)
    except (KeyError, TypeError, AttributeError) as e:
        return falha(4, f"o status está incompleto ou malformado ({type(e).__name__}: {e})")
    painel.gravar(html, saida)
    if imprimir:
        print(f"painel gerado -> {saida}")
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
        print(f"lampiao: --minutos deve ser um inteiro entre {agendar.MIN} e {agendar.MAX}.", file=sys.stderr)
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
            print("lampiao: informe ao menos um item (a chave de uma ação ou o id de um projeto).", file=sys.stderr)
            return 2
        if any(re.search(r"[\s#]", i) for i in args.itens):
            print("lampiao: um item não pode ter espaços nem '#'.", file=sys.stderr)
            return 2
        config.alterar_ocultos(arq, args.itens, desfazer=args.desfazer)
    except (config.ErroConfig, OSError) as e:
        print(f"lampiao: {e}", file=sys.stderr)
        return 2
    print(f"{'removidos de' if args.desfazer else 'acrescentados a'} {arq}: {', '.join(args.itens)}")
    return 0


def _gerar(args):
    try:
        status = json.loads(Path(args.status).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"lampiao: não consegui ler o status ({args.status}): {e}", file=sys.stderr)
        return 4
    if not isinstance(status, dict) or status.get("versao") != 2:
        print("lampiao: o status não está no contrato v2 (versao deve ser 2)", file=sys.stderr)
        return 4
    return _gerar_painel(status, args.saida)[0]


def _bandeja(args):
    return bandeja.executar(args)


def _contexto(args):
    return contexto.executar(args)


def _mcp(args):
    pasta = config.caminho(args.config).parent
    return mcp.executar(args, Path(args.status) if args.status else pasta / "status.json")


def _exemplo_config(_args):
    texto = resources.files("lampiao").joinpath("config.exemplo.toml").read_text(encoding="utf-8")
    print(texto, end="")
    return 0


def main(argv=None):
    for f in (sys.stdout, sys.stderr):  # saída sempre UTF-8, mesmo redirecionada (o config.toml precisa ser UTF-8)
        try:
            f.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    p = argparse.ArgumentParser(prog="lampiao", description="Painel do que precisa de você nos seus projetos.")
    p.add_argument("--version", action="version", version=f"lampiao {__version__}")
    sub = p.add_subparsers(dest="comando")
    c = sub.add_parser("coletar", help="coleta o estado dos projetos e grava o status.json")
    c.add_argument("--config", help="caminho do config.toml")
    c.add_argument("--saida", default="status.json", help="arquivo de saída (padrão: status.json)")
    c.set_defaults(func=_coletar)
    g = sub.add_parser("gerar", help="gera o painel HTML estático a partir do status.json")
    g.add_argument("--status", default="status.json", help="status.json de entrada (padrão: status.json)")
    g.add_argument("--saida", default="painel.html", help="arquivo de saída (padrão: painel.html)")
    g.set_defaults(func=_gerar)
    a = sub.add_parser("atualizar", help="coleta e gera o painel numa só chamada (é o que se agenda)")
    a.add_argument("--config", help="caminho do config.toml")
    a.add_argument("--pasta", help="pasta de saída de status.json e painel.html (padrão: a pasta do config.toml)")
    a.set_defaults(func=_atualizar)
    ag = sub.add_parser("agendar", help="imprime o comando para agendar o atualizar (não cria nada)")
    ag.add_argument("--config", help="caminho do config.toml")
    ag.add_argument("--pasta", help="pasta de saída (padrão: a pasta do config.toml)")
    ag.add_argument("--minutos", type=int, default=60, help="intervalo em minutos, de 5 a 1440 (padrão: 60)")
    ag.set_defaults(func=_agendar)
    o = sub.add_parser("ocultar", help="oculta (ou volta a mostrar) ações e projetos, sem apagar nada")
    o.add_argument("itens", nargs="*", help="chave de uma ação ou id de um projeto")
    o.add_argument("--desfazer", action="store_true", help="volta a mostrar os itens")
    o.add_argument("--listar", action="store_true", help="lista os itens ocultos")
    o.add_argument("--config", help="caminho do config.toml")
    o.set_defaults(func=_ocultar)
    ba = sub.add_parser("bandeja", help="ícone na bandeja do sistema que atualiza e avisa (extra desktop)")
    bandeja.argumentos(ba)
    ba.set_defaults(func=_bandeja)
    cx = sub.add_parser("contexto", help="resumo curto do último status, para agentes (não coleta)")
    cx.add_argument("projeto", nargs="?", help="id ou nome do projeto (padrão: o da pasta atual; senão, visão geral)")
    cx.add_argument("--config", help="caminho do config.toml")
    cx.add_argument("--status", help="status.json a ler (padrão: o da pasta do config.toml)")
    cx.add_argument("--max", type=int, default=contexto.MAX_PADRAO, help="máximo de ações listadas (padrão: 8)")
    cx.set_defaults(func=_contexto)
    mc = sub.add_parser("mcp", help="servidor MCP só leitura via stdio (dados do último atualizar)")
    mc.add_argument("--config", help="caminho do config.toml")
    mc.add_argument("--status", help="status.json a ler (padrão: o da pasta do config.toml)")
    mc.set_defaults(func=_mcp)
    e = sub.add_parser("exemplo-config", help="imprime um config.toml de exemplo comentado")
    e.set_defaults(func=_exemplo_config)
    args = p.parse_args(argv)
    if not hasattr(args, "func"):
        p.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())

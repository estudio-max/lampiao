"""Escolha do idioma: --idioma > LAMPIAO_IDIOMA > `idioma` do config.toml > pt-BR (nada é detectado pelo sistema)."""

import os
import sys

from lampiao import config, textos


def da_linha(argv):
    """Valor de --idioma (ou --idioma=valor) na linha de comando; vale o último. None se não veio."""
    for i in range(len(argv) - 1, -1, -1):
        if argv[i] == "--idioma":
            return argv[i + 1] if i + 1 < len(argv) else ""
        if argv[i].startswith("--idioma="):
            return argv[i].partition("=")[2]
    return None


def preparar(argv, ambiente=None):
    """Fixa o idioma pela opção ou pela variável (ou pt-BR). Devolve (idioma fixado ou None, código de erro ou 0)."""
    ambiente = os.environ if ambiente is None else ambiente
    bruto = da_linha(argv)
    if bruto is None:
        bruto = ambiente.get("LAMPIAO_IDIOMA") or None  # variável vazia = não definida
    fixado = None
    if bruto is not None:
        fixado = textos.normalizar(bruto)
        if fixado is None:
            textos.usar("pt-BR")
            print(f"lampiao: {textos.ERRO_IDIOMA.format(valor=bruto)}", file=sys.stderr)
            return None, 2
    textos.usar(fixado or "pt-BR")
    return fixado, 0


def aplicar_config(config_arg, fixado):
    """Sem opção nem variável, vale o `idioma` do config.toml (um valor inválido é recusado depois, por `carregar`)."""
    if fixado is None:
        valor = config.idioma_do_arquivo(config_arg)
        if valor and textos.normalizar(valor):
            textos.usar(valor)

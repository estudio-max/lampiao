"""Leitura e validação do config.toml do usuário."""

import os
import re
import tomllib
from pathlib import Path

from lampiao import textos as t

FONTES = ("projetos", "progresso", "worktrees", "rotinas", "saldos")
PROVEDORES_SALDOS = ("anthropic", "openai", "openrouter", "deepseek")
_NOME_VARIAVEL = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
ARQ_OCULTOS = "ocultos.txt"
PADROES = {
    "ignorar": ["node_modules", ".venv", "__pycache__"],
    "fontes": ["projetos", "progresso", "worktrees"],  # rotinas e saldos são opt-in
    "progresso_ordem": ["openspec", "speckit", "taskmaster", "STEPS.md", "TODO.md", "TASKS.md"],
    "sufixos_copia": [],
}


class ErroConfig(Exception):
    """Erro de configuração, com mensagem clara (no idioma ativo)."""


def caminho(arquivo=None):
    """Caminho do config.toml efetivamente usado: argumento, LAMPIAO_CONFIG ou o padrão do usuário."""
    if arquivo is not None:
        return Path(arquivo).expanduser()
    if os.environ.get("LAMPIAO_CONFIG"):
        return Path(os.environ["LAMPIAO_CONFIG"]).expanduser()
    return Path.home() / ".config" / "lampiao" / "config.toml"


def _itens_ocultos(texto):
    itens = []
    for linha in texto.splitlines():
        item = linha.split("#", 1)[0].strip()
        if item:
            itens.append(item)
    return itens


def ler_ocultos(arq):
    """Itens de `ocultos.txt` (um por linha, `#` comenta), ordenados e sem repetição; arquivo ausente = vazio."""
    try:
        texto = Path(arq).read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except (OSError, UnicodeDecodeError) as e:
        raise ErroConfig(t.CFG_OCULTOS_ILEGIVEL.format(arq=arq, erro=e)) from e
    return sorted(set(_itens_ocultos(texto)))


def alterar_ocultos(arq, itens, desfazer=False):
    """Acrescenta (sem duplicar) ou remove itens, preservando comentários. Grava de forma atômica."""
    arq = Path(arq)
    try:
        linhas = arq.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        linhas = []
    if desfazer:
        remover = set(itens)
        linhas = [x for x in linhas if not (_itens_ocultos(x) and _itens_ocultos(x)[0] in remover)]
    else:
        existentes = set(_itens_ocultos("\n".join(linhas)))
        for i in itens:
            if i not in existentes:
                existentes.add(i)
                linhas.append(i)
    arq.parent.mkdir(parents=True, exist_ok=True)
    tmp = arq.with_name(f"{arq.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text("".join(x + "\n" for x in linhas), encoding="utf-8")
        os.replace(tmp, arq)
    finally:
        tmp.unlink(missing_ok=True)


def _lista_de_texto(bruto, chave):
    v = bruto.get(chave, PADROES.get(chave))
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise ErroConfig(t.CFG_LISTA_TEXTOS.format(chave=chave))
    return v


def _rotinas(r):
    if not isinstance(r, dict):
        raise ErroConfig(t.CFG_ROTINAS_TABELA)
    locais = r.get("locais", True)
    if not isinstance(locais, bool):
        raise ErroConfig(t.CFG_LOCAIS_BOOL)
    filtro = r.get("filtro", [])
    if not isinstance(filtro, list) or not all(isinstance(x, str) for x in filtro):
        raise ErroConfig(t.CFG_FILTRO_LISTA)
    brutos = r.get("ssh", [])
    if not isinstance(brutos, list) or not all(isinstance(x, dict) for x in brutos):
        raise ErroConfig(t.CFG_SSH_LISTA)
    ssh, nomes = [], set()
    for s in brutos:
        nome, destino = s.get("nome"), s.get("destino")
        if not isinstance(nome, str) or not nome.strip():
            raise ErroConfig(t.CFG_SSH_NOME)
        if not isinstance(destino, str) or not destino.strip():
            raise ErroConfig(t.CFG_SSH_DESTINO.format(nome=nome))
        if destino.startswith("-"):
            raise ErroConfig(t.CFG_SSH_DESTINO_HIFEN.format(nome=nome))
        if nome in nomes:
            raise ErroConfig(t.CFG_SSH_REPETIDO.format(nome=nome))
        nomes.add(nome)
        ssh.append({"nome": nome, "destino": destino})
    return {"locais": locais, "filtro": filtro, "ssh": ssh}


def _saldos(s, base):
    """`base` é a pasta do config.toml, que resolve o caminho relativo do registro."""
    if not isinstance(s, dict):
        raise ErroConfig(t.CFG_SALDOS_TABELA)
    alerta = s.get("alerta_dias", 7)
    if not isinstance(alerta, int) or isinstance(alerta, bool) or alerta < 1:
        raise ErroConfig(t.CFG_ALERTA_DIAS)
    registro = s.get("registro")
    if registro is not None:
        if not isinstance(registro, str) or not registro.strip():
            raise ErroConfig(t.CFG_REGISTRO_TEXTO)
        registro = Path(registro).expanduser()
        if not registro.is_absolute():
            registro = base / registro
    brutos = s.get("api", [])
    if not isinstance(brutos, list) or not all(isinstance(x, dict) for x in brutos):
        raise ErroConfig(t.CFG_API_LISTA)
    apis, nomes = [], set()
    for a in brutos:
        prov, nome, var = a.get("provedor"), a.get("nome"), a.get("chave_env")
        if prov not in PROVEDORES_SALDOS:
            raise ErroConfig(t.CFG_API_PROVEDOR.format(provedores=", ".join(PROVEDORES_SALDOS)))
        if not isinstance(nome, str) or not nome.strip():
            raise ErroConfig(t.CFG_API_NOME)
        if nome in nomes:
            raise ErroConfig(t.CFG_API_REPETIDO.format(nome=nome))
        nomes.add(nome)
        if not isinstance(var, str) or not var:
            raise ErroConfig(t.CFG_API_CHAVE_ENV.format(nome=nome))
        if var.startswith("sk-") or len(var) > 64:
            raise ErroConfig(t.CFG_API_CHAVE_PARECE.format(nome=nome))
        if not _NOME_VARIAVEL.match(var):
            raise ErroConfig(t.CFG_API_CHAVE_NOME.format(nome=nome))
        apis.append({"provedor": prov, "nome": nome, "chave_env": var})
    return {"alerta_dias": alerta, "registro": registro, "api": apis}


def idioma_do_arquivo(arquivo=None):
    """Valor bruto de `idioma` no config.toml, ou None (ausente, ilegível ou inválido: quem reclama é `carregar`)."""
    try:
        valor = tomllib.loads(caminho(arquivo).read_text(encoding="utf-8")).get("idioma")
    except (OSError, ValueError):
        return None
    return valor if isinstance(valor, str) else None


def carregar(arquivo=None):
    """Devolve o dicionário de configuração com os padrões aplicados."""
    arq = caminho(arquivo)
    if not arq.is_file():
        raise ErroConfig(t.CFG_NAO_ENCONTRADO.format(arq=arq))
    try:
        bruto = tomllib.loads(arq.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise ErroConfig(t.CFG_TOML_INVALIDO.format(arq=arq, erro=e)) from e

    idioma = bruto.get("idioma")
    if idioma is not None and (not isinstance(idioma, str) or t.normalizar(idioma) is None):
        raise ErroConfig(t.CFG_IDIOMA.format(valor=idioma))

    raizes = bruto.get("raizes")
    if raizes is None or raizes == []:
        raise ErroConfig(t.CFG_RAIZES_OBRIGATORIA)
    if not isinstance(raizes, list) or not all(isinstance(x, str) for x in raizes):
        raise ErroConfig(t.CFG_RAIZES_LISTA)

    cfg = {"raizes": [Path(r).expanduser() for r in raizes], "idioma": t.normalizar(idioma) if idioma else None}
    for chave in PADROES:
        cfg[chave] = _lista_de_texto(bruto, chave)

    for f in cfg["fontes"]:
        if f not in FONTES:
            raise ErroConfig(t.CFG_FONTE_DESCONHECIDA.format(fonte=f, conhecidas=", ".join(FONTES)))
    if "projetos" not in cfg["fontes"] and ("progresso" in cfg["fontes"] or "worktrees" in cfg["fontes"]):
        raise ErroConfig(t.CFG_PROJETOS_OBRIGATORIA)

    from lampiao.fontes.progresso import LEITORES  # aqui para evitar importação circular

    for nome in cfg["progresso_ordem"]:
        if nome not in LEITORES:
            raise ErroConfig(t.CFG_PROGRESSO_DESCONHECIDO.format(nome=nome, conhecidos=", ".join(LEITORES)))

    projetos = bruto.get("projetos", {})
    if not isinstance(projetos, dict) or not all(isinstance(v, dict) for v in projetos.values()):
        raise ErroConfig(t.CFG_PROJETOS_TABELA)
    for pid, v in projetos.items():
        if not isinstance(v.get("descricao", ""), str):
            raise ErroConfig(t.CFG_DESCRICAO_TEXTO.format(pid=pid))
    cfg["projetos"] = projetos
    cfg["rotinas"] = _rotinas(bruto.get("rotinas", {}))
    cfg["saldos"] = _saldos(bruto.get("saldos", {}), arq.parent)
    cfg["ocultos"] = ler_ocultos(arq.parent / ARQ_OCULTOS)
    return cfg

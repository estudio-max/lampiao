"""Leitura e validação do config.toml do usuário."""

import os
import re
import tomllib
from pathlib import Path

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
    """Erro de configuração, com mensagem clara em português."""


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
        raise ErroConfig(f"Não consegui ler {arq}: {e}") from e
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
        raise ErroConfig(f"'{chave}' deve ser uma lista de textos.")
    return v


def _rotinas(r):
    if not isinstance(r, dict):
        raise ErroConfig("'rotinas' deve ser uma tabela: [rotinas].")
    locais = r.get("locais", True)
    if not isinstance(locais, bool):
        raise ErroConfig("'locais' de [rotinas] deve ser verdadeiro ou falso (true/false).")
    filtro = r.get("filtro", [])
    if not isinstance(filtro, list) or not all(isinstance(x, str) for x in filtro):
        raise ErroConfig("'filtro' de [rotinas] deve ser uma lista de textos.")
    brutos = r.get("ssh", [])
    if not isinstance(brutos, list) or not all(isinstance(x, dict) for x in brutos):
        raise ErroConfig("'ssh' de [rotinas] deve ser uma lista de tabelas: [[rotinas.ssh]].")
    ssh, nomes = [], set()
    for s in brutos:
        nome, destino = s.get("nome"), s.get("destino")
        if not isinstance(nome, str) or not nome.strip():
            raise ErroConfig("Cada [[rotinas.ssh]] precisa de 'nome' (texto não vazio).")
        if not isinstance(destino, str) or not destino.strip():
            raise ErroConfig(f"[[rotinas.ssh]] '{nome}': 'destino' deve ser um texto não vazio.")
        if destino.startswith("-"):
            raise ErroConfig(f"[[rotinas.ssh]] '{nome}': 'destino' não pode começar com '-'.")
        if nome in nomes:
            raise ErroConfig(f"Nome repetido em [[rotinas.ssh]]: {nome}.")
        nomes.add(nome)
        ssh.append({"nome": nome, "destino": destino})
    return {"locais": locais, "filtro": filtro, "ssh": ssh}


def _saldos(s, base):
    """`base` é a pasta do config.toml, que resolve o caminho relativo do registro."""
    if not isinstance(s, dict):
        raise ErroConfig("'saldos' deve ser uma tabela: [saldos].")
    alerta = s.get("alerta_dias", 7)
    if not isinstance(alerta, int) or isinstance(alerta, bool) or alerta < 1:
        raise ErroConfig("'alerta_dias' de [saldos] deve ser um número inteiro maior ou igual a 1.")
    registro = s.get("registro")
    if registro is not None:
        if not isinstance(registro, str) or not registro.strip():
            raise ErroConfig("'registro' de [saldos] deve ser um texto com o caminho do arquivo.")
        registro = Path(registro).expanduser()
        if not registro.is_absolute():
            registro = base / registro
    brutos = s.get("api", [])
    if not isinstance(brutos, list) or not all(isinstance(x, dict) for x in brutos):
        raise ErroConfig("'api' de [saldos] deve ser uma lista de tabelas: [[saldos.api]].")
    apis, nomes = [], set()
    for a in brutos:
        prov, nome, var = a.get("provedor"), a.get("nome"), a.get("chave_env")
        if prov not in PROVEDORES_SALDOS:
            raise ErroConfig(f"[[saldos.api]]: 'provedor' deve ser um destes: {', '.join(PROVEDORES_SALDOS)}.")
        if not isinstance(nome, str) or not nome.strip():
            raise ErroConfig("Cada [[saldos.api]] precisa de 'nome' (texto não vazio).")
        if nome in nomes:
            raise ErroConfig(f"Nome repetido em [[saldos.api]]: {nome}.")
        nomes.add(nome)
        if not isinstance(var, str) or not var:
            raise ErroConfig(f"[[saldos.api]] '{nome}': 'chave_env' deve ser o nome de uma variável de ambiente.")
        if var.startswith("sk-") or len(var) > 64:
            raise ErroConfig(
                f"[[saldos.api]] '{nome}': 'chave_env' parece uma chave de API. Ponha a chave numa variável "
                'de ambiente e escreva aqui só o nome dela (ex.: chave_env = "MINHA_CHAVE").'
            )
        if not _NOME_VARIAVEL.match(var):
            raise ErroConfig(
                f"[[saldos.api]] '{nome}': 'chave_env' deve ser um nome de variável de ambiente "
                "(letras, números e _, sem começar por número)."
            )
        apis.append({"provedor": prov, "nome": nome, "chave_env": var})
    return {"alerta_dias": alerta, "registro": registro, "api": apis}


def carregar(arquivo=None):
    """Devolve o dicionário de configuração com os padrões aplicados."""
    arq = caminho(arquivo)
    if not arq.is_file():
        raise ErroConfig(f"Arquivo de configuração não encontrado: {arq}. Crie um com: lampiao exemplo-config > {arq}")
    try:
        bruto = tomllib.loads(arq.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise ErroConfig(f"TOML inválido em {arq}: {e}") from e

    raizes = bruto.get("raizes")
    if raizes is None or raizes == []:
        raise ErroConfig("'raizes' é obrigatória e não pode ser vazia (ex.: raizes = [\"~/projetos\"]).")
    if not isinstance(raizes, list) or not all(isinstance(x, str) for x in raizes):
        raise ErroConfig("'raizes' deve ser uma lista de textos.")

    cfg = {"raizes": [Path(r).expanduser() for r in raizes]}
    for chave in PADROES:
        cfg[chave] = _lista_de_texto(bruto, chave)

    for f in cfg["fontes"]:
        if f not in FONTES:
            raise ErroConfig(f"Fonte desconhecida em 'fontes': {f}. Fontes conhecidas: {', '.join(FONTES)}.")
    if "projetos" not in cfg["fontes"] and ("progresso" in cfg["fontes"] or "worktrees" in cfg["fontes"]):
        raise ErroConfig("A fonte 'projetos' é obrigatória quando 'progresso' ou 'worktrees' estão ligadas.")

    from lampiao.fontes.progresso import LEITORES  # aqui para evitar importação circular

    for nome in cfg["progresso_ordem"]:
        if nome not in LEITORES:
            raise ErroConfig(f"Arquivo desconhecido em 'progresso_ordem': {nome}. Conhecidos: {', '.join(LEITORES)}.")

    projetos = bruto.get("projetos", {})
    if not isinstance(projetos, dict) or not all(isinstance(v, dict) for v in projetos.values()):
        raise ErroConfig("'projetos' deve ser uma tabela de tabelas: [projetos.<id>].")
    for pid, v in projetos.items():
        if not isinstance(v.get("descricao", ""), str):
            raise ErroConfig(f"'descricao' de [projetos.{pid}] deve ser um texto.")
    cfg["projetos"] = projetos
    cfg["rotinas"] = _rotinas(bruto.get("rotinas", {}))
    cfg["saldos"] = _saldos(bruto.get("saldos", {}), arq.parent)
    cfg["ocultos"] = ler_ocultos(arq.parent / ARQ_OCULTOS)
    return cfg

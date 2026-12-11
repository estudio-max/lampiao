"""Leitura e validação do config.toml do usuário."""

import os
import tomllib
from pathlib import Path

FONTES = ("projetos", "progresso", "worktrees", "rotinas")
PADROES = {
    "ignorar": ["node_modules", ".venv", "__pycache__"],
    "fontes": ["projetos", "progresso", "worktrees"],  # rotinas é opt-in
    "progresso_ordem": ["openspec", "STEPS.md", "TODO.md", "TASKS.md"],
    "sufixos_copia": [],
}


class ErroConfig(Exception):
    """Erro de configuração, com mensagem clara em português."""


def _caminho(caminho):
    if caminho is not None:
        return Path(caminho).expanduser()
    if os.environ.get("LAMPIAO_CONFIG"):
        return Path(os.environ["LAMPIAO_CONFIG"]).expanduser()
    return Path.home() / ".config" / "lampiao" / "config.toml"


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


def carregar(caminho=None):
    """Devolve o dicionário de configuração com os padrões aplicados."""
    arq = _caminho(caminho)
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
    return cfg

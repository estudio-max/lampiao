"""Regras que transformam o status em lista de ações (função pura)."""

import os
import re
import unicodedata
from datetime import datetime

ORDEM = {"critica": 0, "aviso": 1, "info": 2}


def slug(t):
    """ASCII [a-z0-9._-]: sem acento, minúsculo, resto vira '-'. Os ':' ficam reservados como separador da chave."""
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9._-]+", "-", t.lower()).strip("-") or "x"


def chave(tipo, *partes):
    return ":".join([tipo] + [slug(x) for x in partes])


def _pl(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def _norm(c):
    return os.path.normcase(os.path.normpath(str(c))) if c else None


def _data(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return str(iso)


def _tit_a(n):
    return _pl(n, "worktree com trabalho não salvo", "worktrees com trabalho não salvo")


def _tit_b(n):
    return _pl(n, "branch só existe nesta máquina", "branches só existem nesta máquina")


def _tit_c(n):
    if n == 1:
        return f"{n} worktree já mesclada e limpa — pode ser removida (comandos na janela)"
    return f"{n} worktrees já mescladas e limpas — podem ser removidas (comandos na janela)"


def derivar(status, cfg=None):
    """Lista de ações do status. `cfg` (opcional) permite conferir os ids de [projetos.*] do config."""
    acoes = []

    def add(grav, titulo, detalhe, projeto_id, origem, como, ch):
        acoes.append(
            {
                "gravidade": grav,
                "titulo": titulo,
                "detalhe": detalhe,
                "projeto_id": projeto_id,
                "origem": origem,
                "como_resolver": como,
                "chave": ch,
            }
        )

    fontes = status.get("fontes")
    for nome, est in (fontes if isinstance(fontes, dict) else {}).items():
        if isinstance(est, dict) and est.get("erro"):
            add(
                "aviso",
                f"Fonte com erro: {nome}",
                est["erro"],
                None,
                "fontes",
                "Rode lampiao coletar de novo; se persistir, confira a configuração (config.toml) e a mensagem acima.",
                chave("fonte-erro", nome),
            )

    rot = status.get("rotinas") if isinstance(status.get("rotinas"), dict) else {}
    for origem, r in rot.items():
        if not isinstance(r, dict):
            continue
        local = origem == "local"
        if r.get("erro"):
            add(
                "aviso",
                f"Rotinas indisponíveis: {origem}",
                r["erro"],
                None,
                "rotinas",
                "Confira se o Agendador de Tarefas (Windows) ou o crontab (Linux/macOS) está acessível."
                if local
                else "Confira se ssh com chave funciona sem senha para esse servidor (BatchMode) "
                "e se o crontab existe.",
                chave("rotinas-erro", origem),
            )
        for i in r.get("itens") or []:
            if not i.get("falhou"):
                continue
            nome = i.get("nome", "")
            res = i.get("resultado", "").removeprefix("falhou (").removesuffix(")")  # "falhou (0x1)" -> "0x1"
            quando = i.get("ultima_execucao")
            add(
                "aviso",
                f"Rotina falhou: {nome}" if local else f"Rotina falhou em {origem}: {nome}",
                f"Última execução em {_data(quando)} terminou com o código {res}."
                if quando
                else f"Terminou com o código {res}.",
                None,
                "rotinas",
                f"Abra o Agendador de Tarefas, veja o Histórico de {nome} e rode o comando à mão para ver o erro."
                if local
                else f"Veja o log da rotina {nome} em {origem} e rode o comando à mão para ver o erro.",
                chave("rotina-falhou", origem, nome),
            )

    projetos = status.get("projetos")
    projetos = projetos if isinstance(projetos, list) else []

    if cfg and isinstance(fontes, dict) and fontes.get("projetos") == "ok":
        ids = {p.get("id") for p in projetos}
        for pid in cfg.get("projetos", {}):
            if pid not in ids:
                add(
                    "aviso",
                    "Configuração cita projeto inexistente",
                    pid,
                    pid,
                    "config",
                    f"Corrija ou remova [projetos.{pid}] no config.toml: nenhuma pasta com esse nome nas raízes.",
                    chave("config-projeto-inexistente", pid),
                )

    wts = status.get("worktrees") if isinstance(status.get("worktrees"), dict) else {}
    membros = set()  # projetos cobertos por uma ação agrupada por repositório
    for repo, w in wts.items():
        if not isinstance(w, dict) or w.get("erro") or not w.get("itens"):
            continue
        caminhos = {_norm(i.get("caminho")) for i in w["itens"]}
        membros |= {
            p.get("id")
            for p in projetos
            if p.get("id") == repo or p.get("worktree_de") == repo or _norm(p.get("pasta")) in caminhos
        }
        for estado, grav, fn in (("A", "aviso", _tit_a), ("B", "aviso", _tit_b), ("C", "info", _tit_c)):
            nomes = [i["pasta"] for i in w["itens"] if i.get("estado") == estado]
            if not nomes:
                continue
            n = len(nomes)
            lista = ", ".join(nomes[:6]) + (f" e mais {n - 6}" if n > 6 else "")
            como = {
                "A": f"Abra o projeto, rode git status em cada pasta listada e faça commit do que for trabalho. "
                f"Detalhes na janela de {repo}.",
                "B": f"Envie ao GitHub: git push -u origin <branch> (comandos na janela de {repo}).",
                "C": f"Remova as pastas já mescladas (comandos na janela de {repo}); a branch continua existindo.",
            }[estado]
            add(grav, f"{repo}: {fn(n)}", lista, repo, "worktrees", como, chave("worktrees-" + estado.lower(), repo))

    for p in projetos:
        sujo = 0 if p.get("id") in membros else (p.get("git") or {}).get("sujo", 0)
        if sujo > 0:
            add(
                "aviso" if sujo > 20 else "info",
                f"Alterações não commitadas: {p['id']}",
                f"{_pl(sujo, 'arquivo alterado', 'arquivos alterados')} no git.",
                p["id"],
                "projetos",
                f'Rode git -C "{p.get("pasta") or p["id"]}" status, faça commit do que for trabalho '
                "(git add <arquivos>; git commit) ou descarte o que não for.",
                chave("git-sujo", p["id"]),
            )
        prog = p.get("progresso") or {}
        bloq = prog.get("bloqueado", 0)
        if bloq > 0:
            fonte = prog.get("fonte", "arquivo de progresso")
            add(
                "aviso",
                f"Passos bloqueados: {p['id']}",
                f"{_pl(bloq, 'linha bloqueada', 'linhas bloqueadas')} no {fonte}.",
                p["id"],
                "progresso",
                f"Abra o {fonte} de {p['id']} e destrave "
                + ("o passo bloqueado." if bloq == 1 else f"os {bloq} passos bloqueados."),
                chave("passos-bloqueados", p["id"]),
            )

        for c in prog.get("changes_ativas", []):
            if c["concluido"] > 0 and c["pendente"] == 0:
                add(
                    "info",
                    f"Change pronta para arquivar: {p['id']}/{c['nome']}",
                    f"{c['concluido']} tarefas concluídas em openspec/changes/{c['nome']}/tasks.md.",
                    p["id"],
                    "progresso",
                    f"Revise e arquive com: openspec archive {c['nome']} (na pasta do projeto).",
                    chave("openspec-arquivar", p["id"], c["nome"]),
                )

    vistas = {}
    for a in acoes:  # colisão de slug (nomes que só diferem em maiúsculas/acentos): sufixo -2, -3...
        n = vistas.get(a["chave"], 0) + 1
        vistas[a["chave"]] = n
        if n > 1:
            a["chave"] += f"-{n}"
    return sorted(acoes, key=lambda a: ORDEM[a["gravidade"]])  # estável

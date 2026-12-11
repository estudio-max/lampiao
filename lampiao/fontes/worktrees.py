"""Auditoria de worktrees por repositório principal. O Lampião só MOSTRA os comandos; nunca os executa."""

import os
import subprocess

from lampiao import sanear
from lampiao.fontes import SEM_JANELA

BASES = ("origin/main", "origin/master")


def runner_git(args, cwd, timeout=45):
    """Devolve (returncode, stdout). stdin fechado: sem console o stdin herdado e invalido (WinError 6)."""
    p = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
        creationflags=SEM_JANELA,
    )
    return p.returncode, p.stdout


def _norm(c):
    return os.path.normcase(os.path.normpath(str(c)))


def parse_porcelain(texto):
    """[{caminho, branch|None}] na ordem do git (o primeiro e a worktree principal)."""
    itens, atual = [], None
    for linha in texto.splitlines():
        if linha.startswith("worktree "):
            atual = {"caminho": linha[9:].strip(), "branch": None}
            itens.append(atual)
        elif atual is not None and linha.startswith("branch "):
            r = linha[7:].strip()
            atual["branch"] = r[11:] if r.startswith("refs/heads/") else r
    return itens


def _refs(texto):
    """branch -> (tem_upstream, a_frente)."""
    r = {}
    for linha in texto.splitlines():
        b, _, resto = linha.partition("|")
        track, _, up = resto.partition("|")
        r[b] = (bool(up.strip()), "ahead" in track)
    return r


def _estado(sujo, branch, refs, mescladas):
    if sujo > 0:
        return "A"
    if branch is None:
        return "B"  # HEAD solta: nada a enviar por nome, so existe aqui
    if branch in mescladas:
        return "C"
    up, frente = refs.get(branch, (False, False))
    return "B" if (not up or frente) else "D"


def _comando(estado, repo, caminho, branch):
    rm = f'git -C "{repo}" worktree remove "{caminho}"'
    if estado == "A":
        return f'git -C "{caminho}" status', "revise; faça commit do que for trabalho"
    if estado == "B":
        if branch is None:
            return f'git -C "{caminho}" switch -c <nome-da-branch>', "HEAD solta: crie uma branch e envie ao GitHub"
        return f'git -C "{caminho}" push -u origin {branch}', "envie ao GitHub para não perder"
    if estado == "C":
        return rm, "já mesclada e limpa: pode remover a pasta (a branch continua existindo)"
    if estado == "D":
        return rm, "enviada e não mesclada: abra um pull request ou abandone (comando para abandonar)"
    return f'git -C "{caminho}" status', "worktree principal"


def auditar_repo(repo_id, pasta, sujos, runner):
    """sujos: {caminho normalizado: n} dos projetos ja coletados."""
    rc, out = runner(["worktree", "list", "--porcelain"], pasta, 20)
    if rc != 0:
        raise RuntimeError("git worktree list falhou")
    wts = parse_porcelain(out)
    if len(wts) <= 1:
        return None
    base, mescladas = None, set()
    for b in BASES:
        rc, out = runner(["branch", "--merged", b], pasta, 20)
        if rc == 0:
            base = b
            mescladas = {x.strip().lstrip("*+").strip() for x in out.splitlines() if x.strip()}
            break
    rc, out = runner(
        ["for-each-ref", "--format=%(refname:short)|%(upstream:track)|%(upstream:short)", "refs/heads"], pasta, 20
    )
    refs = _refs(out) if rc == 0 else {}
    itens = []
    for i, w in enumerate(wts):
        cam = w["caminho"]
        n = sujos.get(_norm(cam))
        if n is None:
            rc, out = runner(["status", "--porcelain"], cam, 20)
            n = len(out.splitlines()) if rc == 0 else 0
        principal = i == 0
        if principal:
            est = "A" if n > 0 else "P"
        else:
            est = _estado(n, w["branch"], refs, mescladas)
        cmd, orient = _comando(est, wts[0]["caminho"], cam, w["branch"])
        itens.append(
            {
                "pasta": os.path.basename(cam.rstrip("/\\")),
                "caminho": cam,
                "branch": w["branch"] or "(HEAD solta)",
                "estado": est,
                "sujo": n,
                "comando": cmd,
                "orientacao": orient,
                "principal": principal,
            }
        )
    return {"base": base, "itens": itens, "erro": None}


def coletar(projs, runner=runner_git):
    """{repo_id: {base, itens, erro}} so para repos (.git pasta) com mais de 1 worktree."""
    sujos = {
        _norm(p["pasta"]): (p.get("git") or {}).get("sujo")
        for p in projs
        if (p.get("git") or {}).get("sujo") is not None
    }
    saida = {}
    for p in projs:
        if not (os.path.isdir(os.path.join(p["pasta"], ".git"))):
            continue
        try:
            r = auditar_repo(p["id"], p["pasta"], sujos, runner)
        except Exception as e:  # falha de um repo nunca derruba os outros
            r = {"base": None, "itens": [], "erro": sanear.sanear(f"{type(e).__name__}: {e}")[:200]}
        if r:
            saida[p["id"]] = r
    return saida

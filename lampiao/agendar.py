"""Monta, só como texto, o comando que agenda `lampiao atualizar`. Nunca cria nem executa nada."""

from lampiao import textos as t

NOME_TAREFA = "Lampião"
MIN, MAX = 5, 1440
# Intervalos que o cron expressa bem: divisores de 60 (a partir de 5), horas inteiras (1 a 23) e 1 dia.
CRON_VALIDOS = sorted({5, 6, 10, 12, 15, 20, 30} | {60 * h for h in range(1, 24)} | {1440})


def comando(python, config, pasta):
    return f'"{python}" -m lampiao atualizar --config "{config}" --pasta "{pasta}"'


def _ps(texto):
    """Literal de PowerShell entre aspas simples: nada é interpretado; a aspa simples é dobrada."""
    return "'" + texto.replace("'", "''") + "'"


def _cron(minutos):
    if minutos == 1440:
        return "0 0 * * *"
    if minutos % 60 == 0:
        return f"0 */{minutos // 60} * * *"
    return f"*/{minutos} * * * *"


def texto(plataforma, python, config, pasta, minutos):
    cmd = comando(python, config, pasta)
    if plataforma == "win32":
        # PowerShell nativo: programa e argumentos vão separados, em literais com aspas simples (sem as regras
        # de escape do cmd, que quebram no PowerShell, nem o limite de 261 caracteres do /TR do schtasks).
        # pythonw.exe (ao lado do python.exe) roda sem abrir janela de console a cada execução.
        exe = python[: -len("python.exe")] + "pythonw.exe" if python.lower().endswith("python.exe") else python
        args = f'-m lampiao atualizar --config "{config}" --pasta "{pasta}"'
        linhas = [
            f"$acao = New-ScheduledTaskAction -Execute {_ps(exe)} -Argument {_ps(args)}",
            "$quando = New-ScheduledTaskTrigger -Once -At (Get-Date) "
            f"-RepetitionInterval (New-TimeSpan -Minutes {minutos})",
            f"Register-ScheduledTask -TaskName {_ps(NOME_TAREFA)} -Action $acao -Trigger $quando",
            "",
            t.AG_COLE_WINDOWS,
            t.AG_REMOVER.format(tarefa=_ps(NOME_TAREFA)),
        ]
    else:
        n = min(CRON_VALIDOS, key=lambda v: (abs(v - minutos), v))
        linhas = []
        if n != minutos:
            linhas.append(t.AG_ARREDONDADO.format(minutos=minutos, n=n))
        linhas += [f"{_cron(n)} {cmd} >/dev/null 2>&1", "", t.AG_COLE_CRON]
    linhas += ["", t.AG_AVISO_ENV]
    return "\n".join(linhas) + "\n"

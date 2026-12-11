"""Monta, só como texto, o comando que agenda `lampiao atualizar`. Nunca cria nem executa nada."""

NOME_TAREFA = "Lampião"
MIN, MAX = 5, 1440
# Intervalos que o cron expressa bem: divisores de 60 (a partir de 5), horas inteiras (1 a 23) e 1 dia.
CRON_VALIDOS = sorted({5, 6, 10, 12, 15, 20, 30} | {60 * h for h in range(1, 24)} | {1440})


def comando(python, config, pasta):
    return f'"{python}" -m lampiao atualizar --config "{config}" --pasta "{pasta}"'


def _cron(minutos):
    if minutos == 1440:
        return "0 0 * * *"
    if minutos % 60 == 0:
        return f"0 */{minutos // 60} * * *"
    return f"*/{minutos} * * * *"


def texto(plataforma, python, config, pasta, minutos):
    cmd = comando(python, config, pasta)
    if plataforma == "win32":
        tr = cmd.replace('"', '\\"')
        # com /SC MINUTE o máximo de /MO é 1439; 1440 vira /SC DAILY
        modo = "/SC DAILY" if minutos == 1440 else f"/SC MINUTE /MO {minutos}"
        linhas = [
            f'schtasks /Create {modo} /TN "{NOME_TAREFA}" /TR "{tr}"',
            "",
            "Cole a linha acima no PowerShell ou no Prompt de Comando (o Lampião não cria nada sozinho).",
            f'Para remover depois: schtasks /Delete /TN "{NOME_TAREFA}"',
            "Nota: com /SC MINUTE o máximo de /MO é 1439; para 1440 minutos (1 dia) o comando usa /SC DAILY.",
        ]
    else:
        n = min(CRON_VALIDOS, key=lambda v: (abs(v - minutos), v))
        linhas = []
        if n != minutos:
            linhas.append(f"# {minutos} min não cabe no cron; arredondado para {n} min")
        linhas += [f"{_cron(n)} {cmd} >/dev/null 2>&1", "", "Rode crontab -e e cole a linha acima."]
    linhas += [
        "",
        "Aviso: as variáveis de ambiente das chaves de saldos (chave_env do config.toml) precisam existir "
        "no ambiente do agendador ou do cron, não só no seu terminal.",
    ]
    return "\n".join(linhas) + "\n"

"""Textos visíveis do painel (português), reunidos num só lugar."""

GRAVIDADE = {"critica": "Crítico", "aviso": "Aviso", "info": "Informação"}
ESTADO_WORKTREE = {
    "P": "principal",
    "A": "trabalho não salvo",
    "B": "só existe nesta máquina",
    "C": "mesclada e limpa",
    "D": "enviada, ainda não mesclada",
}

TITULO_PAGINA = "Lampião — painel"
PULAR = "Pular para o conteúdo"
NAV = "Seções"
SECAO_ACOES = "Precisa de você"
SECAO_PROJETOS = "Projetos"
SECAO_WORKTREES = "Worktrees"
SECAO_ROTINAS = "Rotinas"
SECAO_SALDOS = "Saldos"
SECAO_FONTES = "Fontes"
SECAO_OCULTOS = "Ocultos"
ALERTAS_OCULTOS_UM = "1 alerta oculto."
ALERTAS_OCULTOS_VARIOS = "{n} alertas ocultos."
PARA_OCULTAR = "Para ocultar:"
CMD_OCULTAR = "lampiao ocultar {chave}"
OCULTOS_INTRO = "Itens que você ocultou (ações e projetos). Para voltar a mostrar um deles, rode:"
CMD_REEXIBIR = "lampiao ocultar --desfazer <item>"
VAZIO_ACOES = "Nada precisa de você agora."
COMO_RESOLVER = "Como resolver:"
VER_PROJETO = "Ver projeto"
VAZIO_PROJETOS = "Nenhum projeto encontrado. Confira as raízes no config.toml e rode a coleta de novo."
VAZIO_WORKTREES = "Nenhum repositório com worktrees."
COLUNAS_PROJETOS = ("Projeto", "Descrição", "Branch", "Alterações", "Progresso", "Última atividade")
COLUNAS_WORKTREES = ("Pasta", "Branch", "Estado", "Orientação", "Comando")
VAZIO_ROTINAS = "Nenhuma rotina encontrada."
ORIGEM_LOCAL = "Esta máquina"
COLUNAS_ROTINAS = ("Rotina", "Agenda", "Última execução", "Próxima execução", "Resultado", "Comando")
LEGENDA_ROTINAS = "Rotinas de {nome}"
LEGENDA_ROTINAS_LOCAL = "Rotinas desta máquina"
COLUNAS_SALDOS = ("Conta", "Origem", "Saldo", "Gasto em 30 dias", "Consumo por dia", "Previsão", "Atualizado em")
LEGENDA_SALDOS = "Saldos e consumo por conta"
ORIGEM_API = "API {provedor}"
ORIGEM_MANUAL = "registro manual"
ERRO_SALDO = "Erro: {erro}"
PREVISAO_ACABA = "acaba em cerca de {n}"
PREVISAO_ESGOTADO = "provavelmente esgotado"
AVISO_SALDOS = (
    "Valores informativos, calculados a partir das APIs e do seu registro; confira sempre no site do provedor."
)
SEM_VALOR = "—"
LEGENDA_PROJETOS = "Projetos e seu andamento"
LEGENDA_WORKTREES = "Worktrees de {nome}"
SEM_GIT = "sem git"
LIMPO = "limpo"
SEM_PROGRESSO = "sem arquivo de progresso"
SEM_PASSOS = "nenhum passo"
RODAPE = "O Lampião só lê e sugere comandos; nunca os executa."

# Ícone na bandeja (extra desktop)
BANDEJA_PREFIXO = "Lampião: "
BANDEJA_OK = "nada precisa de você"
BANDEJA_ALERTA_UM = "1 alerta"
BANDEJA_ALERTA_VARIOS = "{n} alertas"
BANDEJA_CRITICO_UM = "1 crítico"
BANDEJA_CRITICO_VARIOS = "{n} críticos"
BANDEJA_ERRO = "erro — {msg}"
BANDEJA_ERRO_GENERICO = "sem status"
BANDEJA_ATUALIZANDO = "atualizando…"
BANDEJA_ABRIR = "Abrir painel"
BANDEJA_ATUALIZAR = "Atualizar agora"
BANDEJA_SAIR = "Sair"
BANDEJA_FALTA_DESKTOP = (
    "lampiao: o ícone na bandeja precisa do extra desktop (pystray e Pillow). Instale com:\n"
    '  pipx install "lampiao[desktop] @ git+https://github.com/estudio-max/lampiao"\n'
    "ou, a partir do repositório:\n"
    '  python -m pip install "lampiao[desktop]"\n'
)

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

# Contexto para agentes (lampiao contexto e servidor MCP)
CTX_TITULO_GERAL = "## Lampião — visão geral"
CTX_TITULO_PROJETO = "## Lampião — {nome}"
CTX_SECAO_ACOES = "### Precisa de você"
CTX_SECAO_WORKTREES = "### Worktrees"
CTX_NADA_PROJETO = "Nada precisa de você neste projeto."
CTX_NADA_GERAL = "Nada precisa de você agora."
CTX_CONTAGEM = "{n} ações: {criticas} críticas, {avisos} avisos, {infos} informações."
CTX_E_MAIS = "… e mais {n}."
CTX_GIT = "git: {partes}"
CTX_BRANCH = "branch {nome}"
CTX_SUJO_UM = "1 arquivo não commitado"
CTX_SUJO_VARIOS = "{n} arquivos não commitados"
CTX_FRENTE_UM = "1 commit à frente"
CTX_FRENTE_VARIOS = "{n} commits à frente"
CTX_PROGRESSO = "progresso: {texto}"
CTX_CONCLUIDOS = "{c} de {total} concluídos ({pct}%), fonte: {fonte}"
CTX_BLOQUEADOS = "{n} bloqueados"
CTX_BLOQUEADO_UM = "1 bloqueado"
CTX_STATUS_DE = "Status de {quando}"
CTX_ANTIGO = " (antigo: rode lampiao atualizar)"
CTX_SEM_STATUS = "Sem status.json em {caminho}: rode lampiao atualizar."
CTX_SEM_PROJETO = "Projeto não encontrado no status: {ref}."
CTX_WORKTREE = "- {pasta}: branch {branch}, {estado}"

# Visual de área de trabalho (Fase 9)
CONTADOR = {"critica": "CRÍTICO", "aviso": "AVISO", "info": "INFO"}
BARRA_NADA = "Nada precisa de você"
FILTRO_LEGENDA = "Mostrar"
FILTRO_TODOS = "Todos"
FILTRO_PROBLEMA = "Com problema"
FILTRO_SUJO = "Git sujo"
FILTRO_INATIVO = "Inativos"
DETALHES = "Detalhes"
TIPO_NOME = {
    "python": "Projeto Python",
    "node": "Projeto Node",
    "php": "Projeto PHP",
    "android": "Projeto Android",
    "site": "Site",
    "docs": "Documentos",
    "pasta": "Pasta sem git",
}
PROGRESSO_ANEL = "{c} de {total} passos concluídos"
LEITOR_ACAO_UMA = {"critica": "1 ação crítica", "aviso": "1 ação de aviso", "info": "1 ação informativa"}
LEITOR_ACAO_VARIAS = {
    "critica": "{n} ações, a mais grave é crítica",
    "aviso": "{n} ações, a mais grave é de aviso",
    "info": "{n} ações, todas informativas",
}
LEITOR_OK = "Nada pendente"
LEITOR_CI = "tem CI"
LEITOR_CALOR = "atividade nas últimas 24 horas"
LEITOR_SEM_ARQUIVO = "sem arquivo de progresso"
ESTADO_ERRO = "ERRO"
ESTADO_PENDENCIA = "PENDÊNCIA"
ESTADO_SUJO = "GIT SUJO {n}"
ESTADO_INATIVO = "INATIVO"
ESTADO_SEM_GIT = "SEM GIT"
ESTADO_OK = "OK"
SELO_FRENTE = "{n} À FRENTE"
SELO_WORKTREE = "WORKTREE DE {nome}"
SELO_BLOQUEADO_UM = "1 BLOQUEADO"
SELO_BLOQUEADOS = "{n} BLOQUEADOS"
FITA_COPIA = "CÓPIA"
DICA_O_QUE_E = "O que é:"
DICA_SEM_DESCRICAO = "Sem descrição no README"
DICA_ESTADO = "Estado:"
DICA_GIT = "Git:"
DICA_PROGRESSO = "Progresso:"
DICA_ACAO = "Ação:"
DICA_EXPLICA = {
    "critica": "Há uma ação crítica pendente.",
    "aviso": "Há uma ação de aviso pendente.",
    "info": "Há uma informação a ver.",
    "ok": "Nada precisa de você neste projeto.",
}
DICA_INATIVO = "Sem atividade há mais de 30 dias."
DICA_GIT_SUJO = "{n} não commitadas"
DICA_GIT_FRENTE = "{n} à frente"
SALDO_CAMPOS = ("Origem", "Saldo", "Gasto em 30 dias", "Consumo por dia", "Previsão", "Atualizado em")
SELO_ERRO_ROTINA = "ERRO"

# Camada opcional de JavaScript (Fase 10): chega ao script como JSON no próprio HTML
JS = {
    "cmd_ocultar": CMD_OCULTAR,
    "fechar": "Fechar",
    "minimizar": "Minimizar",
    "maximizar": "Maximizar",
    "restaurar": "Restaurar",
    "janela_restaurar": "Restaurar a janela {nome}",
    "acoes_do_projeto": "Ações deste projeto ({n})",
    "esconder": "Esconder",
    "esconder_aria": "Esconder {nome} neste navegador",
    "mostrar": "Mostrar",
    "mostrar_aria": "Mostrar {nome}",
    "mostrar_todos": "Mostrar todos",
    "todos_mostrados": "Todos os itens voltaram a aparecer.",
    "escondidos_um": "1 escondido",
    "escondidos_n": "{n} escondidos",
    "escondido_anuncio": "{nome} escondido neste navegador.",
    "mostrado_anuncio": "{nome} voltou a aparecer.",
    "ocultos_titulo": "Escondidos neste navegador",
    "ocultos_aviso": "Escondidos só neste navegador: o arquivo do painel não muda.",
    "ocultar_de_vez": "Para ocultar de vez, rode no terminal:",
    "marca_escondida_uma": "(1 escondida)",
    "marca_escondidas_n": "({n} escondidas)",
    "tudo_escondido": "Tudo escondido neste navegador",
    "restaurar_ordem": "Restaurar ordem",
    "ordem_restaurada": "Ordem dos projetos restaurada.",
    "movido": "{nome} movido para a posição {posicao} de {total}",
    "ja_primeiro": "{nome} já é o primeiro",
    "ja_ultimo": "{nome} já é o último",
    "busca_botao": "Buscar",
    "busca_title": "Buscar (Ctrl+K ou /)",
    "busca_atalho_leitor": " — atalho: Ctrl+K ou barra",
    "busca_titulo": "Busca rápida",
    "busca_rotulo": "Buscar projeto ou seção",
    "busca_fechar": "Fechar busca",
    "busca_projeto": "projeto",
    "busca_secao": "seção",
    "busca_nenhum": "Nenhum resultado",
    "busca_um": "1 resultado",
    "busca_n": "{n} resultados",
    "idade_agora": "há menos de 1 min",
    "idade_min": "há {n} min",
    "idade_horas": "há {n} h",
    "idade_dia": "há 1 dia",
    "idade_dias": "há {n} dias",
    "dados_antigos": "DADOS ANTIGOS — rode lampiao atualizar",
    "auto_ligada": "Atualização automática: ligada",
    "auto_pausada": "Atualização automática: pausada",
    "auto_title": "Recarrega o painel a cada 5 minutos quando você não está usando; clique para pausar ou ligar",
}

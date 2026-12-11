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

# ---------------------------------------------------------------------------------------------------------------------
# Idioma, formatos e textos de todos os módulos (Fase 11). O português é a fonte; textos_en.py tem as mesmas chaves.
LANG_HTML = "pt-BR"
FORMATO_DATA = "%d/%m/%Y"
FORMATO_DATA_HORA = "%d/%m/%Y %H:%M"
SEP_DECIMAL = ","
SEP_MILHAR = "."
ARQ_EXEMPLO = "config.exemplo.toml"
ERRO_IDIOMA = "idioma inválido: {valor!r} (use pt-BR ou en) / invalid language: {valor!r} (use pt-BR or en)."

# Painel
TOPO_GERADO = "Gerado em {quando} · versão {versao} · coleta em {duracao} s"
PROG_CONCLUIDOS = "{c} de {total} concluídos ({pct}%)"
PROG_FONTE = "{texto} — fonte: {fonte}"
PROG_CHANGE = "{nome}: {c} de {total}"
PROG_ARQUIVADAS = "{n} changes arquivadas"
PROG_SPECS = "{n} specs"
FONTE_OK = "{nome}: ok"
FONTE_ERRO = "{nome}: erro — {erro}"
DIA_UM = "dia"
DIA_VARIOS = "dias"

# Ações (acoes.py)
A_FONTE_ERRO_TIT = "Fonte com erro: {nome}"
A_FONTE_ERRO_COMO = (
    "Rode lampiao coletar de novo; se persistir, confira a configuração (config.toml) e a mensagem acima."
)
A_ROT_INDISP_TIT = "Rotinas indisponíveis: {origem}"
A_ROT_INDISP_COMO_LOCAL = "Confira se o Agendador de Tarefas (Windows) ou o crontab (Linux/macOS) está acessível."
A_ROT_INDISP_COMO_REMOTA = (
    "Confira se ssh com chave funciona sem senha para esse servidor (BatchMode) e se o crontab existe."
)
A_ROT_FALHOU_LOCAL = "Rotina falhou: {nome}"
A_ROT_FALHOU_REMOTA = "Rotina falhou em {origem}: {nome}"
A_ROT_DET_COM_DATA = "Última execução em {quando} terminou com o código {res}."
A_ROT_DET_SEM_DATA = "Terminou com o código {res}."
A_ROT_COMO_LOCAL = "Abra o Agendador de Tarefas, veja o Histórico de {nome} e rode o comando à mão para ver o erro."
A_ROT_COMO_REMOTA = "Veja o log da rotina {nome} em {origem} e rode o comando à mão para ver o erro."
A_SALDO_INDISP_TIT = "Saldo indisponível: {nome}"
A_SALDO_ESGOTADO_TIT = "Saldo provavelmente esgotado: {nome}"
A_SALDO_ACABA_TIT = "Saldo acaba em cerca de {prazo}: {nome}"
A_SALDO_AVISO_TIT = "Atenção ao saldo: {nome}"
A_SALDO_AVISO_COMO = "Confira o saldo no site do provedor."
A_RECARREGAR_MANUAL = "Recarregue se for preciso e anote o novo saldo no arquivo de registro."
A_RECARREGAR_API = "Confira o saldo no site do provedor e recarregue se for preciso."
A_SALDO_DE = "saldo de {valor}"
A_CONSUMO_DE = "consumo de {valor} por dia"
A_SEM_DADOS_SALDO = "sem dados de saldo"
A_EM_DATA = " (em {data})"
A_MARCA_VAR_NAO_DEFINIDA = "não definida"
A_ERRO_VAR = (
    "Defina a variável de ambiente com a chave de API no ambiente em que o lampiao coletar roda "
    "(no agendador ou no cron, não só neste terminal)."
)
A_ERRO_CHAVE_RECUSADA = (
    "A chave foi recusada pelo provedor: confira se está correta, ativa e com a permissão necessária."
)
A_ERRO_CHAVE_ADMIN = " Para a Anthropic e a OpenAI é preciso uma chave de ADMINISTRADOR da organização."
A_ERRO_GENERICO = "Tente de novo mais tarde e confira se o provedor está no ar e se o formato da resposta não mudou."
A_CONFIG_PROJ_TIT = "Configuração cita projeto inexistente"
A_CONFIG_PROJ_COMO = "Corrija ou remova [projetos.{pid}] no config.toml: nenhuma pasta com esse nome nas raízes."
A_WT_A_UM = "worktree com trabalho não salvo"
A_WT_A_VARIOS = "worktrees com trabalho não salvo"
A_WT_B_UM = "branch só existe nesta máquina"
A_WT_B_VARIOS = "branches só existem nesta máquina"
A_WT_C_UM = "{n} worktree já mesclada e limpa — pode ser removida (comandos na janela)"
A_WT_C_VARIOS = "{n} worktrees já mescladas e limpas — podem ser removidas (comandos na janela)"
A_E_MAIS = " e mais {n}"
A_WT_A_COMO = (
    "Abra o projeto, rode git status em cada pasta listada e faça commit do que for trabalho. "
    "Detalhes na janela de {repo}."
)
A_WT_B_COMO = "Envie ao GitHub: git push -u origin <branch> (comandos na janela de {repo})."
A_WT_C_COMO = "Remova as pastas já mescladas (comandos na janela de {repo}); a branch continua existindo."
A_ARQUIVO_ALTERADO = "arquivo alterado"
A_ARQUIVOS_ALTERADOS = "arquivos alterados"
A_SUJO_TIT = "Alterações não commitadas: {id}"
A_SUJO_DET = "{arquivos} no git."
A_SUJO_COMO = (
    'Rode git -C "{pasta}" status, faça commit do que for trabalho (git add <arquivos>; git commit) '
    "ou descarte o que não for."
)
A_ARQ_PROGRESSO = "arquivo de progresso"
A_LINHA_BLOQUEADA = "linha bloqueada"
A_LINHAS_BLOQUEADAS = "linhas bloqueadas"
A_BLOQ_TIT = "Passos bloqueados: {id}"
A_BLOQ_DET = "{linhas} no {fonte}."
A_BLOQ_COMO = "Abra o {fonte} de {id} e destrave {passos}"
A_BLOQ_PASSO_UM = "o passo bloqueado."
A_BLOQ_PASSOS = "os {n} passos bloqueados."
A_OPENSPEC_TIT = "Change pronta para arquivar: {id}/{nome}"
A_OPENSPEC_DET = "{n} tarefas concluídas em openspec/changes/{nome}/tasks.md."
A_OPENSPEC_COMO = "Revise e arquive com: openspec archive {nome} (na pasta do projeto)."

# Worktrees (fontes/worktrees.py)
WT_ORIENT_A = "revise; faça commit do que for trabalho"
WT_ORIENT_B_SOLTA = "HEAD solta: crie uma branch e envie ao GitHub"
WT_ORIENT_B = "envie ao GitHub para não perder"
WT_ORIENT_C = "já mesclada e limpa: pode remover a pasta (a branch continua existindo)"
WT_ORIENT_D = "enviada e não mesclada: abra um pull request ou abandone (comando para abandonar)"
WT_ORIENT_P = "worktree principal"
WT_ERRO_LISTAR = "git worktree list falhou"
WT_HEAD_SOLTA = "(HEAD solta)"

# Rotinas (fontes/rotinas.py)
ROT_OK = "ok"
ROT_EM_EXECUCAO = "em execução"
ROT_NUNCA = "nunca rodou"
ROT_DESATIVADA = "desativada"
ROT_FALHOU = "falhou ({codigo})"
ROT_SEM_REGISTRO = "sem registro"
ROT_ERRO_CRONTAB = "crontab -l falhou (código {rc}): {erro}"
ROT_ERRO_POWERSHELL = "PowerShell falhou (código {rc}): {erro}"
ROT_ERRO_SAIDA = "saída do Agendador de Tarefas inválida"
ROT_NAO_ENCONTRADO = "comando não encontrado: {comando}"
ROT_TEMPO_ESGOTADO = "tempo esgotado ao rodar {comando}"

# Progresso (fontes/progresso.py)
PG_RAIZ = "tasks.json inesperado: a raiz deve ser um objeto"
PG_ETIQUETA = "tasks.json inesperado: etiqueta sem lista 'tasks'"
PG_LISTA = "tasks.json inesperado: 'tasks' deve ser uma lista"
PG_TAREFA = "tasks.json inesperado: tarefa que não é objeto"
PG_ILEGIVEL = "tasks.json ilegível ou inválido ({tipo})"
PG_DESCONHECIDO = "Arquivo desconhecido em 'progresso_ordem': {nome}."

# Saldos (fontes/saldos.py)
SAL_ARQ_NAO_ENCONTRADO = "arquivo de registro não encontrado: {nome}"
SAL_ARQ_ILEGIVEL = "não consegui ler o arquivo de registro: {nome}"
SAL_TOML_INVALIDO = "TOML inválido no registro: {erro}"
SAL_REGISTRO_LISTA = "'registro' deve ser uma lista de tabelas: [[registro]]."
SAL_ONDE = "[[registro]] nº {n}"
SAL_NOME = "{onde}: 'nome' deve ser um texto não vazio."
SAL_DATA = "{onde}: 'data' deve ser uma data TOML, sem aspas (ex.: data = 2026-12-01)."
SAL_SALDO = "{onde}: 'saldo' deve ser um número."
SAL_MOEDA = "{onde}: 'moeda' deve ser um texto não vazio (ex.: \"USD\")."
SAL_RECARGA = "{onde}: 'recarga' deve ser um número maior ou igual a zero."
SAL_SEM_SALDO = "conta sem saldo disponível para uso"
SAL_GASTO_PARCIAL = "gasto parcial: mais de {n} páginas de resposta"
SAL_RESP_SEM_SALDO = "resposta sem saldo"
SAL_VAR_NAO_DEFINIDA = "variável de ambiente {var} não definida"
SAL_RESP_INESPERADA = "resposta inesperada de {provedor}"
SAL_REGISTRO_MANUAL = "Registro manual"

# Configuração (config.py)
CFG_NAO_ENCONTRADO = "Arquivo de configuração não encontrado: {arq}. Crie um com: lampiao exemplo-config > {arq}"
CFG_TOML_INVALIDO = "TOML inválido em {arq}: {erro}"
CFG_RAIZES_OBRIGATORIA = "'raizes' é obrigatória e não pode ser vazia (ex.: raizes = [\"~/projetos\"])."
CFG_RAIZES_LISTA = "'raizes' deve ser uma lista de textos."
CFG_LISTA_TEXTOS = "'{chave}' deve ser uma lista de textos."
CFG_FONTE_DESCONHECIDA = "Fonte desconhecida em 'fontes': {fonte}. Fontes conhecidas: {conhecidas}."
CFG_PROJETOS_OBRIGATORIA = "A fonte 'projetos' é obrigatória quando 'progresso' ou 'worktrees' estão ligadas."
CFG_PROGRESSO_DESCONHECIDO = "Arquivo desconhecido em 'progresso_ordem': {nome}. Conhecidos: {conhecidos}."
CFG_PROJETOS_TABELA = "'projetos' deve ser uma tabela de tabelas: [projetos.<id>]."
CFG_DESCRICAO_TEXTO = "'descricao' de [projetos.{pid}] deve ser um texto."
CFG_ROTINAS_TABELA = "'rotinas' deve ser uma tabela: [rotinas]."
CFG_LOCAIS_BOOL = "'locais' de [rotinas] deve ser verdadeiro ou falso (true/false)."
CFG_FILTRO_LISTA = "'filtro' de [rotinas] deve ser uma lista de textos."
CFG_SSH_LISTA = "'ssh' de [rotinas] deve ser uma lista de tabelas: [[rotinas.ssh]]."
CFG_SSH_NOME = "Cada [[rotinas.ssh]] precisa de 'nome' (texto não vazio)."
CFG_SSH_DESTINO = "[[rotinas.ssh]] '{nome}': 'destino' deve ser um texto não vazio."
CFG_SSH_DESTINO_HIFEN = "[[rotinas.ssh]] '{nome}': 'destino' não pode começar com '-'."
CFG_SSH_REPETIDO = "Nome repetido em [[rotinas.ssh]]: {nome}."
CFG_SALDOS_TABELA = "'saldos' deve ser uma tabela: [saldos]."
CFG_ALERTA_DIAS = "'alerta_dias' de [saldos] deve ser um número inteiro maior ou igual a 1."
CFG_REGISTRO_TEXTO = "'registro' de [saldos] deve ser um texto com o caminho do arquivo."
CFG_API_LISTA = "'api' de [saldos] deve ser uma lista de tabelas: [[saldos.api]]."
CFG_API_PROVEDOR = "[[saldos.api]]: 'provedor' deve ser um destes: {provedores}."
CFG_API_NOME = "Cada [[saldos.api]] precisa de 'nome' (texto não vazio)."
CFG_API_REPETIDO = "Nome repetido em [[saldos.api]]: {nome}."
CFG_API_CHAVE_ENV = "[[saldos.api]] '{nome}': 'chave_env' deve ser o nome de uma variável de ambiente."
CFG_API_CHAVE_PARECE = (
    "[[saldos.api]] '{nome}': 'chave_env' parece uma chave de API. Ponha a chave numa variável "
    'de ambiente e escreva aqui só o nome dela (ex.: chave_env = "MINHA_CHAVE").'
)
CFG_API_CHAVE_NOME = (
    "[[saldos.api]] '{nome}': 'chave_env' deve ser um nome de variável de ambiente "
    "(letras, números e _, sem começar por número)."
)
CFG_OCULTOS_ILEGIVEL = "Não consegui ler {arq}: {erro}"
CFG_IDIOMA = '\'idioma\' deve ser "pt-BR" ou "en" (recebido: {valor!r}).'

# Linha de comando (__main__.py)
CLI_DESCRICAO = "Painel do que precisa de você nos seus projetos."
CLI_H_IDIOMA = "idioma da saída: pt-BR ou en (padrão: LAMPIAO_IDIOMA, depois o config.toml, depois pt-BR)"
CLI_H_CONFIG = "caminho do config.toml"
CLI_H_COLETAR = "coleta o estado dos projetos e grava o status.json"
CLI_H_SAIDA_STATUS = "arquivo de saída (padrão: status.json)"
CLI_H_GERAR = "gera o painel HTML estático a partir do status.json"
CLI_H_STATUS_ENTRADA = "status.json de entrada (padrão: status.json)"
CLI_H_SAIDA_PAINEL = "arquivo de saída (padrão: painel.html)"
CLI_H_ATUALIZAR = "coleta e gera o painel numa só chamada (é o que se agenda)"
CLI_H_PASTA = "pasta de saída de status.json e painel.html (padrão: a pasta do config.toml)"
CLI_H_AGENDAR = "imprime o comando para agendar o atualizar (não cria nada)"
CLI_H_PASTA_AGENDAR = "pasta de saída (padrão: a pasta do config.toml)"
CLI_H_MINUTOS = "intervalo em minutos, de {min} a {max} (padrão: 60)"
CLI_H_OCULTAR = "oculta (ou volta a mostrar) ações e projetos, sem apagar nada"
CLI_H_ITENS = "chave de uma ação ou id de um projeto"
CLI_H_DESFAZER = "volta a mostrar os itens"
CLI_H_LISTAR = "lista os itens ocultos"
CLI_H_BANDEJA = "ícone na bandeja do sistema que atualiza e avisa (extra desktop)"
CLI_H_CONTEXTO = "resumo curto do último status, para agentes (não coleta)"
CLI_H_PROJETO = "id ou nome do projeto (padrão: o da pasta atual; senão, visão geral)"
CLI_H_STATUS_LER = "status.json a ler (padrão: o da pasta do config.toml)"
CLI_H_MAX = "máximo de ações listadas (padrão: 8)"
CLI_H_MCP = "servidor MCP só leitura via stdio (dados do último atualizar)"
CLI_H_EXEMPLO = "imprime um config.toml de exemplo comentado"
CLI_SEGREDOS = "verificação de segredos falhou, nada foi gravado ({erro})"
CLI_COLETA_OK = "{projetos} projetos, {acoes} ações ({criticas} críticas) em {duracao} s -> {saida}"
CLI_STATUS_MALFORMADO = "o status está incompleto ou malformado ({tipo}: {erro})"
CLI_PAINEL_OK = "painel gerado -> {saida}"
CLI_MINUTOS_ERRO = "--minutos deve ser um inteiro entre {min} e {max}."
CLI_OCULTAR_SEM_ITEM = "informe ao menos um item (a chave de uma ação ou o id de um projeto)."
CLI_OCULTAR_ITEM_INVALIDO = "um item não pode ter espaços nem '#'."
CLI_OCULTAR_REMOVIDOS = "removidos de"
CLI_OCULTAR_ACRESCENTADOS = "acrescentados a"
CLI_STATUS_ILEGIVEL = "não consegui ler o status ({status}): {erro}"
CLI_STATUS_SEM_V2 = "o status não está no contrato v2 (versao deve ser 2)"

# Bandeja (complementos), contexto e MCP
BANDEJA_CODIGO = "código {rc}"
BANDEJA_DESCRICAO = "Ícone do Lampião na bandeja do sistema."
BANDEJA_H_MINUTOS = "intervalo entre atualizações, de {min} a {max} (padrão: 60)"
MCP_INSTRUCOES = (
    "Servidor só leitura do Lampião: os dados são os do último lampiao atualizar; nada é executado nem gravado."
)
MCP_RESUMO_TITULO = "Resumo do que precisa de você"
MCP_RESUMO_DESC = "Visão geral: contagem de ações por gravidade e as mais importantes, de todos os projetos."
MCP_ACOES_TITULO = "Ações que precisam de você"
MCP_ACOES_DESC = "Lista até {max} ações, da mais grave à menos, com filtro opcional por gravidade e projeto."
MCP_GRAVIDADE_DESC = "critica, aviso ou info"
MCP_PROJETO_DESC = "id do projeto"
MCP_PROJETO_TITULO = "Situação de um projeto"
MCP_PROJETO_FERR_DESC = "Progresso, git, ações e worktrees de um projeto, pelo id."
MCP_ARGS_OBJETO = "Os argumentos devem ser um objeto."
MCP_ARG_DESCONHECIDO = "Argumento desconhecido: {nome}."
MCP_ARG_OBRIGATORIO = "O argumento '{nome}' é obrigatório e deve ser um texto."
MCP_ARG_TEXTO = "O argumento '{nome}' deve ser um texto."
MCP_GRAVIDADE_INVALIDA = "'gravidade' deve ser um destes: {valores}."
MCP_NENHUMA_ACAO = "Nenhuma ação encontrada."
MCP_FERRAMENTA_DESCONHECIDA = "Ferramenta desconhecida: {nome}"
MCP_REQUISICAO_INVALIDA = "Requisição inválida"
MCP_FALTA_METODO = "Requisição inválida: falta 'method'"
MCP_ERRO_INTERNO = "lampiao mcp: erro interno ({tipo}: {erro})"

# Agendamento (agendar.py)
AG_COLE_WINDOWS = "Cole as três linhas acima no PowerShell (o Lampião não cria nada sozinho)."
AG_REMOVER = "Para remover depois: Unregister-ScheduledTask -TaskName {tarefa} -Confirm:$false"
AG_ARREDONDADO = "# {minutos} min não cabe no cron; arredondado para {n} min"
AG_COLE_CRON = "Rode crontab -e e cole a linha acima."
AG_AVISO_ENV = (
    "Aviso: as variáveis de ambiente das chaves de saldos (chave_env do config.toml) precisam existir "
    "no ambiente do agendador ou do cron, não só no seu terminal."
)


# ---------------------------------------------------------------------------------------------------------------------
# Troca de idioma. Tudo em maiúsculas acima é o texto público; os módulos leem `t.X` na hora da chamada.
_PT = {k: v for k, v in list(globals().items()) if k.isupper()}
IDIOMAS = ("pt-BR", "en")
IDIOMA = "pt-BR"


def normalizar(valor):
    """'pt-BR' (ou 'pt') e 'en' (sem distinguir maiúsculas); qualquer outro valor devolve None."""
    v = str(valor).strip().lower()
    return {"pt-br": "pt-BR", "pt": "pt-BR", "en": "en"}.get(v)


def chaves_publicas():
    """Nomes de todos os textos (as chaves que textos_en.TEXTOS precisa ter)."""
    return set(_PT)


def usar(idioma):
    """Troca os valores deste módulo pelos do idioma. Idioma desconhecido levanta ValueError."""
    nome = normalizar(idioma)
    if nome is None:
        raise ValueError(idioma)
    if nome == "en":
        from lampiao.textos_en import TEXTOS as dados
    else:
        dados = _PT
    globals().update(dados)
    globals()["IDIOMA"] = nome

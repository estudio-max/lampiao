# Lampião

English: [README.en.md](README.en.md)

Painel local que mostra **o que precisa de você** nos seus projetos trabalhados com agentes de IA: trabalho não salvo, progresso, rotinas que falharam e consumo de créditos. Funciona com qualquer método (`STEPS.md`, OpenSpec, Spec Kit, Taskmaster, lista de tarefas). Gera um arquivo HTML único e **nunca executa nada**: só lê e sugere.

## Como fica

Painel gerado a partir de projetos fictícios (`python docs/demo/gerar_demo.py --fotos` refaz as imagens):

![Painel do Lampião como área de trabalho escura: projetos como ícones com selos de estado, janela "Precisa de você" à direita e barra de tarefas com os contadores embaixo](docs/img/capa.png)

<details>
<summary>Mais imagens: projetos, saldos e rotinas, sem CSS</summary>

![A mesa de ícones dos projetos (tipo, progresso, estado em texto e forma) e a tabela de detalhes](docs/img/projetos.png)

![Janelas de rotinas e de saldos por conta, com medidor de quantos dias restam](docs/img/saldos.png)

![Janela de um projeto aberta sobre a mesa, com a dica, os detalhes e as ações dele](docs/img/janela.png)

![O painel com o CSS desligado: todo o conteúdo continua legível e na ordem certa](docs/img/sem-css.png)

</details>

### Com JavaScript (opcional)

Abrindo o `painel.html` no navegador com JavaScript ligado, o painel ganha:

- clicar no nome de um projeto abre uma janela flutuante (arrastar, redimensionar, minimizar para a barra, maximizar; `Esc` fecha);
- a ordem dos ícones pode ser mudada arrastando ou com `Alt+←/→` (fica salva no navegador; "Restaurar ordem" desfaz);
- busca rápida com `Ctrl+K` ou `/`;
- "Esconder" em cada ação e projeto, só neste navegador, com o comando permanente `lampiao ocultar …` à vista;
- "há 3 min" ao lado de "Gerado em", selo "DADOS ANTIGOS" depois de 2 h e recarga automática a cada 5 minutos (pausável) quando você não está usando o painel.

O script é um único trecho dentro do próprio arquivo, sem rede (a política de segurança do arquivo proíbe requisições) e sem executar nada. **Sem JavaScript tudo continua legível**: o painel é o mesmo, só sem esses extras.

## Idioma

O padrão é português. Para o painel, as ações, a bandeja, o `contexto`, o servidor MCP e as mensagens da linha de comando saírem em inglês, use `idioma = "en"` no topo do `config.toml`, a variável de ambiente `LAMPIAO_IDIOMA=en` ou a opção `--idioma en` (vale em todos os comandos). A ordem é: opção, variável, config, `pt-BR`; o sistema não é consultado. Valores aceitos: `pt-BR` (ou `pt`) e `en`; outro valor é erro (código 2). O `status.json` guarda o `idioma` com que foi coletado (as ações já saem nele), e `lampiao gerar` usa esse idioma, a menos que venha `--idioma`: nesse caso só o resto do painel muda e as ações continuam como foram coletadas. As chaves das ações (`lampiao ocultar ...`) não mudam de um idioma para o outro. Em inglês, datas saem como `2026-12-11 09:30` e números com ponto decimal (`6.40 USD`). O `lampiao exemplo-config --idioma en` imprime o exemplo em inglês.

## Instalação

Requer Python 3.11 ou mais recente.

```
pipx install git+https://github.com/estudio-max/lampiao
```

Alternativa, sem o pipx:

```
python -m pip install git+https://github.com/estudio-max/lampiao
```

## Primeiros passos

```
mkdir -p ~/.config/lampiao
lampiao exemplo-config > ~/.config/lampiao/config.toml   # edite: raizes = ["~/projetos"]
lampiao atualizar                                        # coleta e gera o painel
```

1. `exemplo-config` imprime um `config.toml` comentado. O único campo obrigatório é `raizes`: as pastas que contêm seus projetos (cada subpasta é um projeto).
2. `lampiao atualizar` grava `status.json` e `painel.html` na pasta do `config.toml` (use `--pasta` para outra). `--config` escolhe outro arquivo de configuração; a variável `LAMPIAO_CONFIG` também vale.
3. Abra o `painel.html` no navegador.

O progresso vem, em ordem, de `openspec/` (changes ativas, arquivadas e specs), do Spec Kit (`.specify/` com `specs/*/tasks.md`, uma linha por feature), do Taskmaster (`.taskmaster/tasks/tasks.json`), `STEPS.md`, `TODO.md` ou `TASKS.md`: vale a primeira fonte que existir na pasta do projeto, e a ordem se muda em `progresso_ordem`. Uma change do OpenSpec com todas as tarefas feitas vira a ação "Change pronta para arquivar", que só mostra o comando `openspec archive`.

Os passos também existem separados: `lampiao coletar [--saida status.json]` e `lampiao gerar [--status status.json] [--saida painel.html]`.

## Agendar

```
lampiao agendar [--minutos 60]
```

Imprime o comando de agendamento para o seu sistema (no Windows, três linhas de PowerShell com `Register-ScheduledTask`, rodando pelo `pythonw.exe` para não abrir janela; nos demais, uma linha de `crontab`) e **não cria nada**: você cola e roda. `--minutos` vai de 5 a 1440 (padrão 60); no cron, valores que não cabem são arredondados e a saída avisa. As variáveis de ambiente das chaves de saldos precisam existir no ambiente do agendador ou do cron, não só no seu terminal.

## Ocultar

Para parar de ver um alerta ou um projeto sem apagar nada:

```
lampiao ocultar git-sujo:meu-projeto     # chave de uma ação (aparece em cada ação do painel)
lampiao ocultar meu-projeto              # id de um projeto: some da tabela e seus alertas também
lampiao ocultar --listar
lampiao ocultar --desfazer meu-projeto
```

Os itens ficam em `ocultos.txt`, na pasta do `config.toml` (um por linha; `#` comenta). O painel avisa quantos alertas estão ocultos e lista os itens na seção "Ocultos", com o comando para reexibir.

## Ícone na bandeja (opcional)

Para ter o Lampião sempre à vista, instale o extra `desktop` (traz `pystray` e `Pillow`; o núcleo continua sem dependências):

```
pipx install "lampiao[desktop] @ git+https://github.com/estudio-max/lampiao"
# ou, a partir do repositório:  python -m pip install "lampiao[desktop]"
lampiao-bandeja [--config config.toml] [--pasta pasta] [--minutos 60]     # o mesmo que: lampiao bandeja
```

O ícone é um círculo na cor da maior gravidade (vermelho, amarelo, azul, verde se nada precisa de você, cinza se a atualização falhou) com o número de ações; a dica mostra o resumo e a hora. Clique duplo (ou "Abrir painel") abre o `painel.html`; "Atualizar agora" roda a atualização na hora; "Sair" fecha. Ele atualiza ao abrir e a cada `--minutos` (5 a 1440, padrão 60), faz o mesmo que `lampiao atualizar` e avisa com uma notificação quando surge uma ação crítica nova (não avisa tudo ao abrir). Nunca executa os comandos sugeridos.

![Ícones da bandeja em cada situação (crítico, aviso, informação, nada pendente, erro) com a dica de cada um, e o menu com Abrir painel, Atualizar agora e Sair](docs/img/bandeja.png)

O ícone **substitui o agendamento**: use um ou outro, não os dois.

Para iniciar com o Windows, crie um atalho para `lampiao-bandeja.exe` (sem console) em `shell:startup`. Nos demais sistemas, use o autostart da área de trabalho. No Linux, o ícone depende do suporte do ambiente gráfico (AppIndicator ou XEmbed). Sem o extra instalado, o comando sai com código 5 e mostra como instalar.

## Para agentes (MCP e contexto)

Dois jeitos de o seu agente saber o que precisa de atenção. Os dois **só leem** o último `lampiao atualizar` (não coletam, não executam nada, não gravam); mantenha o `atualizar` agendado (ou a bandeja aberta) para os dados não envelhecerem.

**Servidor MCP (só leitura, via stdio).** No Claude Code:

```
claude mcp add lampiao -- lampiao mcp
```

Em outros clientes, a configuração é, em geral, `{"command": "lampiao", "args": ["mcp"]}`. Use `--config` ou `--status` em `args` se o `config.toml` ou o `status.json` não estiverem no lugar padrão. As ferramentas são `resumo` (visão geral), `acoes` (filtro opcional por `gravidade` e `projeto`) e `projeto` (progresso, git, ações e worktrees de um projeto, pelo `id`).

**Contexto no início da sessão.** `lampiao contexto [projeto] [--max 8]` imprime um Markdown curto (até cerca de 2000 caracteres): sem `projeto`, usa o projeto da pasta atual; fora de qualquer projeto, mostra a visão geral. Com status ausente ou inválido, escreve um aviso no stderr e sai com código 0, para nunca travar uma sessão. No Claude Code, como hook em `settings.json`:

```
"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "lampiao contexto"}]}]}
```

Para outros agentes, uma linha no `AGENTS.md`: "Ao começar, rode `lampiao contexto` e leve em conta o que precisa de atenção."

## Fontes opcionais

### Rotinas

A fonte `rotinas` não vem ligada: acrescente-a a `fontes` no config (`fontes = ["projetos", "progresso", "worktrees", "rotinas"]`). No Windows lê o Agendador de Tarefas (fora de `\Microsoft\`); no Linux e no macOS lê `crontab -l`. O cron não registra resultado, então só o Windows aponta falha. Para servidores remotos, descreva cada um (um único `crontab -l` por servidor e por coleta, com `BatchMode=yes`: precisa de chave SSH já configurada e nunca pede senha). O painel mostra só o `nome`, nunca o `destino`:

```
[rotinas]
locais = true          # rotinas desta máquina
filtro = ["backup"]    # opcional: só rotinas cujo nome ou comando contenha um destes textos

[[rotinas.ssh]]
nome = "servidor-a"
destino = "usuario@servidor-a.exemplo"
```

### Saldos

A fonte `saldos` também é opt-in. Junta APIs de provedores e um registro manual, calcula o consumo por dia e prevê em quantos dias o saldo acaba (`alerta_dias`, padrão 7, define quando isso vira aviso; saldo esgotado é crítico). A Anthropic e a OpenAI exigem chave de **administrador** da organização e informam só o **gasto** dos últimos 30 dias, não o saldo; OpenRouter (só se a chave tiver limite) e DeepSeek informam o saldo. Assinaturas (Claude Pro/Max, ChatGPT Plus) e outros provedores entram pelo registro manual. Os valores são informativos: confira no site do provedor.

```
[saldos]
alerta_dias = 7
registro = "~/.config/lampiao/saldos.toml"   # relativo = a partir da pasta do config.toml

[[saldos.api]]
provedor = "deepseek"        # anthropic, openai, openrouter ou deepseek
nome = "DeepSeek"
chave_env = "DEEPSEEK_API_KEY"
```

O registro manual é um arquivo seu, com uma anotação por bloco (exemplo comentado em `lampiao exemplo-config`):

```
[[registro]]
nome = "DeepSeek pessoal"
data = 2026-12-01
saldo = 50.00
moeda = "USD"
recarga = 20.00   # opcional: recarregado nessa data, antes de anotar o saldo
```

## Segurança e privacidade

- O Lampião **nunca executa** os comandos que sugere; só os exibe. `lampiao agendar` também só imprime.
- As chaves de API ficam **só em variável de ambiente**. O config guarda apenas o **nome** da variável (`chave_env`; um valor que pareça uma chave é recusado). A chave é lida na hora, vai só no cabeçalho da requisição e nunca aparece no config, no `status.json`, no painel nem em log ou erro.
- Um filtro de segredos (URLs, `token=`, prefixos de chave) limpa as mensagens e barra a gravação se algo suspeito sobrar.
- O painel é um arquivo HTML único e sem recursos externos; o JavaScript é opcional (um script inline com política de segurança por hash, sem rede). O `status.json` e o painel não trazem o nome da máquina nem o destino do SSH.

## Códigos de saída

| Código | Significado |
|---|---|
| 0 | ok |
| 2 | erro de configuração ou de uso (config ausente ou inválido, argumento inválido) |
| 3 | a verificação de segredos barrou a gravação |
| 4 | status ausente, inválido, fora do contrato v2 ou malformado (`gerar`) |

`lampiao contexto` e `lampiao mcp` não seguem esta tabela: leem o status sem nunca falhar (código 0, avisos no stderr), para não travar a sessão do agente.

## Contrato do `status.json`

O `status.json` segue o contrato v2, descrito em JSON Schema em [`lampiao/schema/status-v2.json`](lampiao/schema/status-v2.json). Outras ferramentas podem ler o arquivo sem depender do painel.

## Desenvolvimento

```
python -m pip install -e . pytest ruff jsonschema
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
```

Documentação: `REQUIREMENTS.md` (o que faz), `ARCHITECTURE.md` (como é feito), `STEPS.md` (em que ponto está), `CHANGELOG.md`.

## Licença

MIT.

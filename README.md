# Segundo cérebro

Uma pasta com a sua memória. Você abre o **Claude** ou o **Codex** aqui dentro e conversa normalmente. Ele já sabe quem você é e onde vocês pararam.

Ainda não instalou nesta máquina? Vá para [Instalar](#instalar-primeira-vez-de-todas).

## Como usar
1. Abra o terminal nesta pasta e digite `claude` ou `codex`.
2. Converse. Não precisa de comando nem escolher pasta: ele guarda cada coisa no lugar certo.
3. Quando parar, diga **"salva"**.

Prefira uma conversa por assunto. Mudou de assunto? Abra outra.

## O que dizer
| Você quer | Diga |
|---|---|
| Saber o que está em andamento | "o que está quente?" |
| Voltar a algo | "vamos continuar o estudo de inglês", "onde a gente parou?" |
| Guardar uma coisa | "anota isso" |
| Achar uma coisa | "o que eu já tenho sobre...?" |
| Pesquisar com fontes | "pesquisa sobre..." |
| Estudar | "quero estudar..." |
| Começar um projeto | "começa um projeto de..." |
| Trocar de IA no meio, porque o limite acabou | abra a outra aqui e diga "continua de onde o outro parou" |
| Arrumar a bagunça | "organiza a entrada" |

## O que é cada pasta
| Pasta | O que tem | Exemplo |
|---|---|---|
| `Minhas` | O que só você escreve. A IA lê, mas não mexe | um texto seu |
| `00 - Entrada` | Anotação rápida, sem lugar ainda | uma ideia solta |
| `10 - Projetos` | O que tem começo e fim | o TCC, um programa |
| `20 - Áreas` | O que não tem fim | seus estudos |
| `30 - Recursos` | Pesquisas e assuntos, com fonte | "café e sono" |
| `40 - Arquivo` | O que terminou | o TCC entregue |
| `90 - Modelos` | O formato das notas novas | |
| `Conversas` | O resumo de cada conversa. Em `completas`, ela inteira | |
| `sistema` | Os scripts que fazem tudo funcionar | |

**Posso escrever aqui na mão?** Pode, no computador ou pelo site do GitHub. Só não edite `MAPA.md`, `Conversas/completas` e `sistema`.

## Quando ele envia para o GitHub
Sozinho, em três momentos: ao abrir, quando você diz "salva" e às 23h, se você ligar. É assim que a memória chega na sua outra máquina.

## Antes de aceitar, saiba
Ao confiar nesta pasta, você deixa os scripts de `sistema/` rodarem sozinhos. Eles são curtos e dá para ler, ou pedir a uma IA para explicar. O que fazem:
- **Ao abrir:** guardam e enviam as suas notas, trazem as novidades e mostram à IA onde vocês pararam.
- **A cada pedido:** barram senha, arquivo proibido e mudança nos próprios scripts sem o seu ok.
- **Às 23h, se você ligar:** enviam o que mudou.

**A conversa inteira vai para o seu GitHub**, com o que os programas mostraram na tela. Assunto que não pode sair do seu computador, como dado de cliente ou de saúde, não converse aqui.

## Instalar: primeira vez de todas
Recebeu o modelo limpo de alguém? Crie o seu cérebro a partir dele. Ele nasce vazio e só seu.
1. Entre no GitHub e abra a página do modelo. Clique em **Use this template** e em **Create a new repository**.
2. Nome: `segundo-cerebro`. Marque **Private**. Clique em **Create repository**.
3. Siga a parte de baixo, com o endereço do **seu** repositório.

Já tem o seu e a máquina é nova? Pule direto para a parte de baixo.

## Instalar: em cada máquina
Você precisa de três coisas: **Git**, **Python 3.12 ou mais novo** e **Claude Code ou Codex**, já com o seu login.

1. **Git e Python.** No Windows: git-scm.com e python.org. No instalador do Python, marque **Add python.exe to PATH**. Depois, **reinicie o computador**, senão o Codex pode não achar o Python. No Linux costumam já vir.
2. **Baixe a pasta.** Abra o terminal onde ela vai ficar e rode, com o endereço do seu repositório:
   `git clone https://github.com/SEU-USUARIO/segundo-cerebro.git`
   O navegador abre para você entrar no GitHub.
3. **Abra a IA dentro da pasta** e aceite quando ela perguntar se confia nela. No Codex, digite também `/hooks` e aprove os quatro scripts.
4. **Diga:** "instala o segundo cérebro nesta máquina". Ela confere, dá um nome à máquina e liga o envio das 23h.
5. **Abra uma conversa nova** e pergunte "o que está quente?".

### Servidor sem tela
Sem navegador, use uma chave que só abre este repositório:
1. `ssh-keygen -t ed25519 -N "" -f ~/.ssh/segundo-cerebro`
2. `cat ~/.ssh/segundo-cerebro.pub` e copie a linha. Ela é pública, pode copiar.
3. No GitHub: repositório, Settings, Deploy keys, Add deploy key. Cole e marque **Allow write access**.
4. `GIT_SSH_COMMAND="ssh -i ~/.ssh/segundo-cerebro" git clone git@github.com:SEU-USUARIO/segundo-cerebro.git`
   Na primeira vez ele pergunta se confia no `github.com`. Digite `yes`.
5. Dentro da pasta: `git config core.sshCommand "ssh -i ~/.ssh/segundo-cerebro -o BatchMode=yes"`

## Bom saber
- O repositório precisa ser **privado**. Se estiver público, ou se não der para confirmar, o script não envia.
- **Os scripts e as regras ficam trancados.** Para a IA mudar algo neles, ela pede o seu ok. É uma proteção contra engano e texto malicioso, não uma garantia total. No Codex, ela só liga depois que você confia na pasta e aprova os quatro scripts em `/hooks`.
- Vai continuar em **outra máquina**? Diga "salva" antes. Na mesma máquina não precisa.
- **Não escreva senha na conversa.** O filtro barra as conhecidas, mas não pega tudo.
- Os commits saem no seu nome do GitHub, sem mostrar o seu e-mail de verdade.
- A mesma nota mudou em duas máquinas? Ficam as duas versões, e a IA pergunta qual vale.
- **Codex: prefira o do terminal.** No aplicativo, há relatos de que os scripts automáticos podem não rodar. Para conferir, pergunte "o que está quente?" numa conversa nova: ele tem que saber sem procurar.
- **Codex em servidor Ubuntu:** ele pode pedir ok para quase todo comando, porque o Ubuntu bloqueia o cercado dele. Funciona assim mesmo. Para resolver, veja *sandboxing* na documentação do Codex.
- Apagou sem querer? O GitHub guarda as versões antigas. Peça à IA para trazer de volta.
- A versão dos scripts está em `sistema/VERSAO`. O modelo limpo tem licença MIT: pode usar, mudar e passar adiante, mantendo o arquivo `LICENSE`. As suas notas continuam só suas.

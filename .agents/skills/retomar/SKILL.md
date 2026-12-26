---
name: retomar
description: Mostra as conversas paradas e continua uma delas, desta IA ou da outra. Use quando o dono disser "acabou o limite do Claude" ou "do Codex", "continua de onde o outro parou", "onde a gente parou", "quais conversas estão paradas", "o que eu estava fazendo na VPS" ou "vamos continuar aquilo".
---

**Parou no meio, sem salvar** (acabou o limite, caiu a luz):
1. Rode `cerebro continuar`, com o que o aviso da abertura mostrou. Sem aviso, `cerebro continuar` sozinho pega a mais recente. Ele traz o último resumo, os arquivos gravados e o fim da conversa.
   Mais de uma parada e ele não disse qual? Vale a da IA que ele citou e que parou por último. Continua em dúvida, pergunte.
2. Leia o `## Andamento` da nota do projeto e confira nos arquivos o que está pronto. O último passo pode ter ficado pela metade.
3. Conte em até quatro linhas: o que era, o que está pronto, o que falta. Ele já pediu para continuar? Siga sem perguntar de novo. O que precisava do ok dele continua precisando.
4. Ponha seu nome no Andamento e trabalhe com os seus próprios ajudantes.

**Ver as paradas:**
1. **Listar:** `cerebro conversas`. Mostre assunto, máquina, há quanto tempo parou e o que falta. Sem resumo ainda? Diga isso e ofereça resumir.
2. A lista de outra máquina vale até o último envio dela. Se ele esperava ver algo que não aparece, diga isso.
3. **Continuar uma:** leia o resumo dela e a nota do projeto ligado. Conte em até quatro linhas onde parou e a próxima ação, e siga daí. Não precisa abrir a conversa inteira.
4. Se a conversa é desta máquina, a lista mostra o comando para reabrir o mesmo chat. Em outra máquina, continue aqui mesmo, pelo resumo.
5. **Acabou o assunto?** Troque `situacao` para `encerrada` no resumo dela.

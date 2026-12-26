---
name: aprender
description: Transforma uma correção do dono em regra que vale daqui para a frente. Use quando ele corrigir o jeito de trabalhar, disser "sempre", "nunca", "não gostei disso" ou "aprende isso".
---

1. Escreva a lição em uma frase, com o porquê.
2. Decida onde ela vale:
   - sobre o dono: `SOBRE-MIM.md`;
   - sobre um assunto ou projeto: a nota dele;
   - sobre um fluxo ou ajudante: `sistema/fluxos/` ou `sistema/papeis/`;
   - vale sempre: `AGENTS.md`.
3. Procure regra parecida ou contrária no mesmo arquivo. Troque em vez de somar.
4. Mostre a frase e o lugar, e espere o ok.
5. Aplique. `sistema/` e `AGENTS.md` ficam trancados: se a trava barrar, rode `cerebro liberar`, sozinho, que pede o ok dele. Mudou `sistema/`? Rode `cerebro gerar`. Depois, `cerebro salvar "<lição>"`. Vale nas próximas conversas, em todas as máquinas.

`AGENTS.md` e `SOBRE-MIM.md` não passam de uma página cada: são lidos sempre, e cada linha gasta.

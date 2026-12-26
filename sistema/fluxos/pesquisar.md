---
name: pesquisar
description: Pesquisa com fontes conferidas. Use quando o dono pedir pesquisa, base científica, comparação, "o que dizem os estudos" ou algo recente que exige ler várias fontes. Não use para pergunta simples.
---

1. **Notas.** `cerebro buscar <termos>`. Se já houver nota, parta dela e pesquise só o que falta ou envelheceu.
2. **Pergunta fechada.** Defina o que responder, que tipo de fonte vale e quando parar. Só pergunte ao dono se a resposta mudar a pesquisa.
3. **Pesquisador.** Mande a pergunta, os limites e o que já se sabe, sem dado pessoal. Uma pesquisa por pergunta. Assunto com partes independentes: no máximo três ao mesmo tempo.
4. **Conferir.** Grave o relatório em `sistema/.estado/tmp/<assunto>.md` exatamente como veio e rode `cerebro fontes "<arquivo>"`. Falta fonte ou link morto: corrija, se a fonte estiver no relatório; se não, o ponto sai do texto. Só chame outro pesquisador se a resposta principal depender disso, e uma vez só.
5. **Responder.** Resposta curta, o que é consenso, o que é incerto e os links. Saúde, dinheiro ou lei: diga que é informação, e não orientação profissional.
6. **Guardar.** Pesquisa que respondeu algo dele vira nota em `30 - Recursos/`: siga `guardar`.

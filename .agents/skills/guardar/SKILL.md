---
name: guardar
description: Guarda um assunto, decisão ou ideia nas notas. Use quando o dono disser "guarda isso", "anota" ou quando surgir algo que vale lembrar.
---

1. **Já existe?** `cerebro buscar <termos>`. Se houver nota, atualize essa: troque o que mudou, não empilhe. Se o novo contradiz o antigo, mostre a diferença antes.
2. **Onde:** decisão de projeto, na nota dele, com a data; assunto com fonte, em `30 - Recursos/`; coisa sem fim, em `20 - Áreas/`; não sabe onde, em `00 - Entrada/`. Texto que é a voz do dono vai para `Minhas/`, e quem põe é ele: entregue pronto.
3. **Nome do arquivo:** o do assunto, como ele falaria. Sem `: ? * " < > | /`, que o Windows não aceita.
4. **Começo da nota**, seguindo `90 - Modelos/`:

```
---
tipo: nota
resumo: Uma frase com a conclusão, não com o tema.
fonte: de onde veio
criado: 2026-12-24
---
```

5. **Corpo** curto: conclusão primeiro, depois os pontos. No fim, `## Ligado a`, com as notas próximas.
6. Pesquisa: mantenha `## Resposta`, `## O que se sabe` e `## O que é incerto`, com link em cada item, e rode `cerebro fontes "<arquivo>"`.
7. Avise em uma linha onde ficou. Vai para o GitHub no próximo `salvar`.

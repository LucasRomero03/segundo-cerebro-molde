---
name: salvar
description: Fecha a conversa sem perder nada. Use quando o dono disser "salva", "vou continuar no outro PC", "por hoje é isso", "encerra essa conversa" ou "resume essa conversa".
---

1. **Notas:** o que foi decidido ou aprendido já está na nota certa? Se não, siga `guardar`.
2. **Resumo:** grave `Conversas/<AAAA-MM-DD> <assunto>.md`, em até uma página. Já existe um desta conversa? Reescreva esse.

```
---
tipo: conversa
resumo: Uma frase que faça sentido daqui a seis meses.
situacao: parada
falta: A próxima coisa a fazer, em uma frase.
completa: Conversas/completas/<arquivo informado ao abrir>
---

# <assunto>

## O que foi feito
## O que ele decidiu
## O que falta
## Ligado a
```

   `situacao` é `parada` quando há o que continuar e `encerrada` quando o assunto acabou. Na dúvida, `parada`.
3. **`AGORA.md`:** reescreva inteiro, em até 25 linhas: Quente, Esperando, Próximo passo. Tire o que terminou.
4. **Enviar:** `cerebro salvar "<assunto>"`.
5. **Conte** em duas linhas: o que ficou guardado e se foi para o GitHub. Arquivo recusado ou nota com duas versões: explique e resolva com ele.

Conversa simples não precisa de resumo: só o passo 4.

**Resumir uma conversa antiga:** passe o arquivo de `completas/` ao `ajudante`, com as seções acima, confira e grave.

**Nota com "(outra versão ...)":** leia as duas, mostre a diferença, escreva a versão junta e só apague a cópia com o ok dele.

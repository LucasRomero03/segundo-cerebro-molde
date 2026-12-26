---
name: instalar
description: Deixa uma máquina nova pronta para o segundo cérebro. Use quando o dono disser "instala o segundo cérebro", "configura esta máquina" ou quando o começo automático avisar que falta algo.
---

Faça um passo por vez, explicando em uma frase o que é. Nada se instala sem o ok dele, e quem digita login é sempre ele.

1. **O que falta:** rode `git --version` e `python --version` (no Linux, `python3 --version`). Precisa do Git e do Python 3.12 ou mais novo.
2. **Instalar o que faltar:** diga o que é, para que serve, o tamanho e onde fica, e espere o ok. Windows: Git em git-scm.com e Python em python.org, marcando "Add python.exe to PATH". Linux: pelo programa de pacotes da máquina. No Windows, peça para reiniciar o computador depois: o Codex deixa um processo ligado no fundo que não enxerga o que foi instalado. No Linux, basta fechar e abrir a IA.
3. **Preparar:** `cerebro preparar --nome "<como ele chama esta máquina>" --noite`. Isso não pede senha. Liga o envio das 23h. Servidor costuma ter o relógio em outro fuso: se a hora que ele mostrar não for a do dono, ponha a hora certa depois de `--noite` (relógio em UTC e dono no Brasil: `--noite 2`). Mostre a ele a linha "Assina os commits": tem que ser o GitHub **dele**. O script descobre pelo endereço do repositório. Saiu outro? `cerebro preparar --github <usuário dele>`. Não invente nome nem e-mail.
4. **GitHub:** se aparecer que não respondeu ou recusou, falta o login. No Windows, peça para ele rodar `git fetch` no terminal desta pasta: abre o navegador. Em servidor, siga a parte "Servidor sem tela" do `README.md`.
5. **Provar:** `cerebro salvar "máquina nova"` precisa dizer "Salvo e enviado ao GitHub".
6. **Conhecer o dono:** o `SOBRE-MIM.md` ainda está vazio? Pergunte, uma coisa por vez, o nome, como gosta da resposta, como gosta de trabalhar e para que quer o cérebro. Mostre o texto e grave com o ok dele. Depois, `cerebro salvar "primeiro uso"`.
7. **Abrir de novo** nesta pasta e aceitar a confiança que a IA pede: é isso que liga as travas. No Codex, também `/hooks`, para aprovar os quatro scripts.
8. Pergunte "o que está quente?" na conversa nova. Se responder com o `AGORA.md`, está pronto.

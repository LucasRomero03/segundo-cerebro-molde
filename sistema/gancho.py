#!/usr/bin/env python3
"""O que roda sozinho durante a conversa, no Claude e no Codex.

  abrir      puxa do GitHub e conta à IA quem é o dono, o que está quente e onde está cada coisa
  mensagem   avisa se outra conversa mudou alguma nota
  antes      a trava: barra o que as regras proíbem
  depois     anota quais notas foram desta conversa

A trava é uma rede contra engano, não uma parede.
"""
import ipaddress
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

from comum import ARQUIVO_SECRETO, ESTADO, PROTEGIDO, RAIZ, comando, gravar, ler, ler_json, maquina, notas, rel

GRANDE = 60_000  # letras: daqui para cima, quem lê é o ajudante
LIMITES = {"WebSearch": 5, "WebFetch": 8}
LIBERADO = ESTADO / "liberado.txt"
CODEX = "--codex" in sys.argv


def cortar(texto, maximo, onde):
    return texto if len(texto) <= maximo else texto[:maximo].rsplit("\n", 1)[0] + f"\n(continua em `{onde}`)"


# ---- abrir ----

def python_no_terminal():
    """No Windows, "python" pode ser só o atalho da loja, ou faltar num programa que já estava aberto."""
    achado = shutil.which("python") or ""
    if sys.platform != "win32" or achado and "WindowsApps" not in achado:
        return True
    return bool(achado) and subprocess.run([achado, "-c", ""], capture_output=True).returncode == 0


def abrir(e):
    import conversas
    import sincronia
    d = conversas.registrar(e, "Codex" if CODEX else "Claude")
    try:
        avisos = sincronia.contar(sincronia.sincronizar("ao abrir", rede=12))
    except sincronia.Falha as erro:
        avisos = [f"Não sincronizei: {erro}."]
    if not python_no_terminal():
        avisos.append("Este programa foi aberto antes de o Python ser instalado: os scripts automáticos rodam, mas os comandos do cérebro não vão funcionar aqui. "
                      + ("Peça ao dono para fechar o Codex, abrir um terminal novo e rodar `codex app-server daemon restart`." if CODEX else "Peça ao dono para fechar tudo e abrir de novo.")
                      + " Se continuar, reiniciar o computador resolve.")
    noite = ESTADO / "noite.txt"
    if noite.exists():
        avisos += [l for l in ler(noite).splitlines() if l and l not in avisos]
        noite.unlink()
    paradas = conversas.sem_salvar(d["arquivo"])
    parou = paradas.pop(0) if paradas and e.get("source") not in ("resume", "compact", "clear") else None
    avisos += [f"Conversa sem salvar: `{f['arquivo']}` (\"{f['assunto']}\"). Ofereça resumir." for f in paradas[:3]]
    entrada = sum(1 for p in notas(["00 - Entrada"]) if p.stem != "Entrada")
    if entrada > 9:
        avisos.append(f"Há {entrada} notas na Entrada. Ofereça organizar.")
    print(f"Máquina: {maquina()}. Comando do cérebro aqui: `{comando()}`.")
    print(f"Conversa inteira desta sessão, gravada por script: `Conversas/completas/{d['arquivo']}`.")
    if avisos:
        print("\n## Avisos, conte ao dono o que importa\n" + "\n".join(f"- {a}" for a in avisos))
    if parou:
        print(f"\n## Parou sem salvar\n{parou['ia']}, máquina {parou['maquina']}, última atividade {conversas.ha_quanto(parou['ultima'])}. Assunto: \"{parou['assunto']}\". Último pedido do dono: \"{parou['pedido']}\"\n"
              + ("O limite dela acabou no meio. " if parou["limite"] else "O limite dela pode ter acabado, ou ela ainda está aberta em outra janela. ") + "O dono quer continuar isso? Antes de qualquer outra coisa, rode:\n"
              f"`{comando()} continuar \"{parou['arquivo'].split('/')[-1]}\" \"{d['arquivo']}\"`\n"
              "Ele veio com outro assunto? Conte em uma linha que isso ficou parado e siga com o que ele pediu.")
    for arquivo, maximo in (("SOBRE-MIM.md", 1800), ("AGORA.md", 2600), ("MAPA.md", 2600 if parou else 3600)):
        p = RAIZ / arquivo
        if p.exists():
            print(f"\n<{arquivo}>\n{cortar(ler(p).strip(), maximo, arquivo)}\n</{arquivo}>")
    d = ler_json(conversas.sessao(e["session_id"]), d)
    d["desde"] = time.time()
    gravar(conversas.sessao(e["session_id"]), json.dumps(d, ensure_ascii=False))


# ---- mensagem e depois ----

def mudancas():
    for p in [*notas(), RAIZ / "AGORA.md", RAIZ / "SOBRE-MIM.md"]:
        if p.exists():
            yield rel(p), p.stat().st_mtime


def mensagem(e):
    import conversas
    s = conversas.sessao(e["session_id"])
    d = ler_json(s, {}) or conversas.registrar(e, "Codex" if CODEX else "Claude")
    mudou = sorted(((m, r) for r, m in mudancas() if m > d.get("desde", 0) and d["meus"].get(r) != m), reverse=True)
    if mudou:
        print("Mudou nas notas desde a última mensagem, por outra conversa ou pelo dono. Leia só se tiver a ver:")
        print("\n".join(f"- {r}" for _, r in mudou[:8]) + (f"\n- e mais {len(mudou) - 8}" if len(mudou) > 8 else ""))
    d["desde"] = d["falou"] = time.time()
    d["transcricao"] = e.get("transcript_path") or d.get("transcricao")
    gravar(s, json.dumps(d, ensure_ascii=False))


def depois(e):
    import conversas
    s = conversas.sessao(e["session_id"])
    d = ler_json(s, {})
    if not d:
        return
    for c in alvos(e):
        p = caminho(c, e)
        if RAIZ in p.parents and p.exists():
            d["meus"][rel(p)] = p.stat().st_mtime
    gravar(s, json.dumps(d, ensure_ascii=False))


# ---- a trava ----

def barrar(motivo):
    print(f"Bloqueado: {motivo}.", file=sys.stderr)
    sys.exit(2)


def caminho(c, e):
    c = re.sub(r"^/([a-zA-Z])/", r"\1:/", c) if sys.platform == "win32" else c  # /c/pasta do Git Bash
    p = Path(c).expanduser()
    return (p if p.is_absolute() else Path(e.get("cwd") or RAIZ) / p).resolve()


PATCH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+?)\s*$", re.M)


def alvos(e):
    """Arquivos que a ferramenta vai gravar."""
    d = e.get("tool_input") or {}
    if e.get("tool_name") == "apply_patch":
        texto = d.get("command") or d.get("input") or ""
        texto = texto if isinstance(texto, str) else "\n".join(map(str, texto))
        return PATCH.findall(texto)
    c = d.get("file_path") or d.get("notebook_path")
    return [c] if c and e.get("tool_name") in ("Write", "Edit", "NotebookEdit") else []


def trancado():
    """O dono abre por 15 minutos, com `cerebro liberar`."""
    if not LIBERADO.exists() or time.time() - LIBERADO.stat().st_mtime > 900:
        barrar(f"os scripts e as regras do cérebro só mudam com o ok do dono. Explique a ele o que quer mudar e por quê, e rode sozinho `{comando()} liberar`, que pede esse ok e vale por 15 minutos")


def conferir_gravacao(p, tranca=CODEX):
    if ARQUIVO_SECRETO.search(p.as_posix()):
        barrar("arquivo de senha ou chave é só do dono")
    if RAIZ not in p.parents:
        return
    r = rel(p)
    if r.split("/")[0].lower() == "minhas":
        barrar("a pasta Minhas é escrita só pelo dono; entregue o texto pronto a ele")
    if r in ("MAPA.md",) or r.startswith(("Conversas/completas/", ".claude/agents/", ".claude/skills/", ".agents/", ".codex/agents/", "sistema/.estado/")) and not r.startswith("sistema/.estado/tmp/"):
        barrar("esse arquivo é feito por script; mude a origem dele, em sistema/, ou a nota")
    if tranca and not r.startswith("sistema/.estado/") and r.split("/")[0].lower() in map(str.lower, PROTEGIDO):  # no Claude, a ferramenta de edição já pede o ok
        trancado()


CREDENCIAL = re.compile(r"\.credentials\.json|[\\/]auth\.json|hosts\.yml|\bgh\s+auth\s+token|\.ssh[\\/](?!config\b|known_hosts)|credential\s+fill|(^|[\s\\/'\"=])\.env(?!\.(example|sample|exemplo|template))\b")
MINHAS = re.compile(r"(\b(rm|mv|tee|truncate|shred|dd|Remove-Item|Move-Item|Set-Content|Add-Content|Out-File|Clear-Content|del|ren)\b|\bsed\b[^|;&]*\s-i|>)[^|;&]*(^|[\s'\"\\/])Minhas([\\/'\"\s]|$)", re.I)

AQUI = r"[\s=]['\"]?(?:\.[\\/]|[^'\"|;&]*?[\\/]" + re.escape(RAIZ.name) + r"[\\/])?(?:sistema[\\/](?!\.estado)|\.(?:claude|codex|agents)[\\/]|(?:AGENTS|CLAUDE)\.md)"
SISTEMA = re.compile(rf"\b(?:rm|mv|tee|truncate|shred|dd|Remove-Item|Move-Item|Set-Content|Add-Content|Out-File|Clear-Content|del|ren)\b[^|;&]*{AQUI}|\b(?:sed|perl)\b[^|;&]*\s-\w*i[^|;&]*{AQUI}"
                     rf"|\b(?:cp|copy|Copy-Item|install|ln)\b[^|;&]*{AQUI}[^\s|;&]*\s*(?:$|[|;&\n])|>{AQUI.replace('[', '[>', 1).replace(']', ']*', 1)}", re.I)
PEDE_LIBERAR = re.compile(r"cerebro\.py['\"]?\s+liberar|liberado\.txt")
SO_LIBERAR = re.compile(r"(?:\S*bash -lc )?['\"]?python3? sistema/cerebro\.py liberar['\"]?")


def endereco_publico(url):
    casa = (urlsplit(url).hostname or "").rstrip(".")
    try:
        return ipaddress.ip_address(casa).is_global
    except ValueError:
        return "." in casa and not casa.endswith((".ts.net", ".local", ".internal", ".localhost"))


def contar(ajudante, ferramenta):
    """Um byte por uso, no fim do arquivo: aguenta usos ao mesmo tempo."""
    pasta = ESTADO / "uso"
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / f"{re.sub(r'[^\w-]', '', ajudante)}-{ferramenta}", "ab") as f:
        f.write(b".")
        f.flush()
        usos = f.tell()
    if usos > LIMITES[ferramenta]:
        barrar(f"limite de {LIMITES[ferramenta]} usos de {ferramenta} por pesquisa; escreva agora o relatório com o que já leu e diga em Limites o que faltou")


def antes(e):
    nome, d = e.get("tool_name", ""), e.get("tool_input") or {}
    ajudante = e.get("agent_id") or ""
    if nome in ("Read", "Grep") and ARQUIVO_SECRETO.search(str(d.get("file_path") or d.get("path") or "").replace("\\", "/")):
        barrar("arquivo de senha ou chave não se abre")
    if nome == "WebFetch":
        if e.get("agent_type") != "pesquisador" or not ajudante:
            barrar("só o pesquisador abre site, porque ele não vê os arquivos; passe a tarefa a ele")
        if not endereco_publico(d.get("url", "")):
            barrar("endereço da rede interna")
    if nome in LIMITES and ajudante:
        contar(ajudante, nome)
    if nome == "Read" and not ajudante and not d.get("limit"):
        p = caminho(d.get("file_path") or ".", e)
        if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf") and p.is_file() and p.stat().st_size > GRANDE:
            barrar("arquivo grande; passe ao ajudante, dizendo o que procurar, ou leia só um trecho com limit")
    for c in alvos(e):
        conferir_gravacao(caminho(c, e))
    if nome in ("Bash", "PowerShell"):
        cmd = d.get("command") or ""
        cmd = cmd if isinstance(cmd, str) else " ".join(map(str, cmd))
        if CREDENCIAL.search(cmd):
            barrar("senhas, chaves e logins são só do dono")
        if MINHAS.search(cmd):
            barrar("a pasta Minhas é escrita só pelo dono")
        if PEDE_LIBERAR.search(cmd) and not SO_LIBERAR.fullmatch(cmd.strip()):
            barrar(f"rode só `{comando()} liberar`, sem mais nada junto, para o dono ver o pedido de ok")
        if SISTEMA.search(" " + cmd):
            trancado()
        for c in PATCH.findall(cmd):
            conferir_gravacao(caminho(c, e), True)


def main():
    acao = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        e = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
        if acao == "antes":
            antes(e)
        elif e.get("session_id"):
            {"abrir": abrir, "mensagem": mensagem, "depois": depois}[acao](e)
    except Exception as erro:  # a trava, na dúvida, barra; o resto nunca atrapalha a conversa
        if acao == "antes":
            barrar(f"a trava não entendeu o pedido ({type(erro).__name__}: {erro})")
        if acao == "abrir":
            print(f"O começo automático falhou ({type(erro).__name__}: {erro}). Conte ao dono e leia AGORA.md e MAPA.md.")


if __name__ == "__main__":
    main()

"""Leva e traz as notas entre esta máquina e o GitHub, sem perder nenhuma versão."""
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import mapa
from comum import ARQUIVO_SECRETO, ESTADO, PROTEGIDO, RAIZ, gravar, ler_json, maquina, tem_senha
from conversas import exportar

MAXIMO = 20_000_000
NOME_RUIM = re.compile(r'[<>:"|?*\\\x00-\x1f]|[ .]$|^(con|prn|aux|nul|com\d|lpt\d)(\.|$)', re.I)
RAMO = "main"


def achar_git():
    """No Windows, programa aberto antes de instalar o Git não o vê no PATH, mas ele está no lugar de sempre."""
    padrao = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git/cmd/git.exe"
    return shutil.which("git") or (str(padrao) if padrao.exists() else "git")


GIT = achar_git()


class Falha(Exception):
    pass


def git(*a, ok=True, limite=60, bruto=False):
    amb = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "LC_ALL": "C"}
    try:
        r = subprocess.run([GIT, "-c", "core.quotepath=false", "-C", str(RAIZ), *a], env=amb, timeout=limite, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))  # às 23h, sem janela piscando
    except FileNotFoundError:
        raise Falha("o Git não está instalado nesta máquina") from None
    except subprocess.TimeoutExpired:
        raise Falha("o GitHub não respondeu a tempo") from None
    if ok and r.returncode:
        raise Falha(f"git {a[0]}: " + (r.stderr.decode(errors='replace').strip().splitlines() or ["erro"])[-1][:200])
    if not ok:
        return r
    return r.stdout if bruto else r.stdout.decode("utf-8", errors="replace").strip()


def lista(*a):
    return [x for x in git(*a).split("\0") if x]


@contextmanager
def vez():
    """Uma sincronia por vez nesta máquina. Trava esquecida vale por 3 minutos."""
    ESTADO.mkdir(parents=True, exist_ok=True)
    t, fim = ESTADO / "sincronia.trava", time.time() + 20
    while True:
        try:
            os.close(os.open(t, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - t.stat().st_mtime > 180:
                    t.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.time() > fim:
                raise Falha("outra conversa está salvando agora; tente de novo em um minuto") from None
            time.sleep(0.3)
    try:
        yield
    finally:
        t.unlink(missing_ok=True)


def recusar(caminho):
    """Motivo para um arquivo não subir, ou vazio."""
    p = RAIZ / caminho
    if any(NOME_RUIM.search(parte) for parte in Path(caminho).parts):
        return "o nome tem sinal que o Windows não aceita"
    if ARQUIVO_SECRETO.search(caminho):
        return "é arquivo de senha ou chave"
    if (p / ".git").exists():
        return "é uma pasta com Git próprio dentro, e não sobe assim. Se é projeto simples, tire a pasta .git dela, com o ok do dono; se tem repositório próprio, deixe aqui só a nota"
    if not p.is_file():
        return ""
    if p.stat().st_size > MAXIMO:
        return "passa de 20 MB; guarde em outro lugar e deixe uma nota dizendo onde"
    if caminho.startswith("sistema/provas/"):
        return ""  # as provas têm senhas inventadas de propósito
    dados = p.read_bytes()
    if b"\0" not in dados[:8000] and tem_senha(dados.decode("utf-8", errors="replace"), nota=p.suffix.lower() in (".md", ".txt")):
        return "parece ter senha ou chave dentro"
    return ""


def conta_github(usuario):
    """O que o GitHub mostra para qualquer um sobre esse usuário. Não usa login."""
    pedido = urllib.request.Request(f"https://api.github.com/users/{usuario}", headers={"User-Agent": "segundo-cerebro"})
    try:
        with urllib.request.urlopen(pedido, timeout=8) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise Falha(f"o GitHub não achou o usuário {usuario}" if e.code == 404 else f"o GitHub não respondeu quem é {usuario}") from None
    except (OSError, ValueError):
        raise Falha("sem internet para conferir no GitHub quem assina os commits") from None


def assinar(nome, email):
    """Vale só nesta pasta."""
    git("config", "user.name", nome)
    git("config", "user.email", email)
    return f"{nome} <{email}>"


def autor(usuario=""):
    """Quem assina os commits: sempre o dono de verdade, com o e-mail de privacidade do GitHub dele. Nunca um nome inventado."""
    email = git("config", "--local", "user.email", ok=False).stdout.decode(errors="replace").strip()
    if email and not email.endswith("@localhost") and not usuario:
        return f"{git('config', 'user.name')} <{email}>"
    if not usuario and git("remote"):
        m = re.search(r"github\.com[:/]([\w-]+)/", git("remote", "get-url", "origin"))
        usuario = m[1] if m else ""
    conta = conta_github(usuario) if usuario else {}
    if conta.get("type") == "User":
        return assinar(conta.get("name") or conta["login"], f"{conta['id']}+{conta['login']}@users.noreply.github.com")
    geral = [git("config", "--global", c, ok=False).stdout.decode(errors="replace").strip() for c in ("user.name", "user.email")]
    if all(geral):
        return assinar(*geral)
    raise Falha("falta saber quem assina os commits; rode `preparar --github <seu usuário do GitHub>`")


def registrar(motivo):
    """Guarda uma versão. Arquivo suspeito fica só nesta máquina. Devolve os recusados."""
    git("add", "-A")
    recusados = [(c, m) for c in lista("diff", "--cached", "--name-only", "--diff-filter=d", "-z") if (m := recusar(c))]
    if recusados:
        tem_versao = git("rev-parse", "-q", "--verify", "HEAD", ok=False).returncode == 0
        for c, _ in recusados:
            git(*(("reset", "-q", "--", c) if tem_versao else ("rm", "-q", "-r", "-f", "--cached", "--", c)))
    if git("diff", "--cached", "--quiet", ok=False).returncode:
        autor()
        git("commit", "-q", "-m", f"{maquina()}: {motivo}")
    return recusados


def juntar(outro):
    """Junta com o que veio do GitHub. Nota mudada dos dois lados: ficam as duas versões."""
    if not git("merge", "--no-edit", "-q", outro, ok=False).returncode:
        return []
    disputa, duplas = lista("diff", "--name-only", "--diff-filter=U", "-z"), []
    guardar = [*disputa, "MAPA.md"]  # só isto entra: "add -A" aqui levaria junto o que foi recusado por senha
    if not disputa:
        raise Falha("não consegui juntar agora; nada foi perdido, tente salvar de novo")
    for c in disputa:
        p = RAIZ / c
        nossa, deles = (git("show", f":{n}:{c}", ok=False) for n in (2, 3))
        if nossa.returncode or deles.returncode:  # um lado apagou: fica a versão que ainda existe
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((deles if nossa.returncode else nossa).stdout)
            duplas.append((c, "uma máquina apagou e a outra mudou; mantive"))
            continue
        p.write_bytes(nossa.stdout)
        if c != "MAPA.md":
            copia = p.with_name(f"{p.stem} (outra versão {datetime.now():%Y-%m-%d %Hh%Mm%S}){p.suffix}")
            copia.write_bytes(deles.stdout)
            duplas.append((c, copia.relative_to(RAIZ).as_posix()))
            guardar.append(duplas[-1][1])
    mapa.refazer()
    git("add", "--", *guardar)
    git("commit", "-q", "--no-edit")
    return duplas


def conferir_privado():
    """Só envia com a certeza de que é privado: a página do repositório não existe para quem não tem login. Na dúvida, não envia."""
    guarda = ESTADO / "privado.json"
    url = git("remote", "get-url", "origin")
    if "://" not in url and not re.match(r"[\w.-]+@[\w.-]+:", url):
        return  # pasta deste computador
    m = re.search(r"github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", url)
    if not m:
        if git("config", "cerebro.privado", ok=False).stdout.strip() == b"sim":
            return
        raise Falha("só sei conferir se o repositório é privado no GitHub, e este fica em outro lugar. Se for privado, o dono confirma com `git config cerebro.privado sim`")
    if ler_json(guarda, {}).get(url, 0) > time.time() - 3600:
        return
    try:
        with urllib.request.urlopen(urllib.request.Request(f"https://github.com/{m[1]}", headers={"User-Agent": "Mozilla/5.0"}, method="HEAD"), timeout=8):
            raise Falha("o repositório está PÚBLICO no GitHub. Não enviei nada. Deixe-o privado em Settings, no fim da página")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return gravar(guarda, f'{{"{url}": {time.time()}}}')
    except OSError:
        pass
    raise Falha("não consegui confirmar no GitHub que o repositório é privado, então não enviei")


def sincronizar(motivo="notas atualizadas", rede=20):
    """Guarda, puxa, junta e envia. Devolve o que o dono precisa saber."""
    r = {"recusados": [], "duplas": [], "enviado": False, "aviso": "", "sistema": [], "perdidas": []}
    with vez():
        if (RAIZ / ".git/MERGE_HEAD").exists():
            r["duplas"] += concluir()
        r["perdidas"] = exportar()
        mapa.refazer()
        ligado = bool(git("remote"))
        try:
            r["recusados"] = registrar(motivo)
        except Falha:
            if ligado:
                raise
        if not ligado:
            r["aviso"] = "ainda não há GitHub ligado; guardei só nesta máquina"
            return r
        try:
            conferir_privado()
            for _ in range(4):
                git("fetch", "-q", "origin", limite=rede)
                if not git("rev-parse", "-q", "--verify", f"origin/{RAMO}", ok=False).returncode:
                    veio = git("diff", "--name-only", "-z", f"HEAD...origin/{RAMO}", "--", *PROTEGIDO, ok=False).stdout.decode("utf-8", errors="replace")
                    r["sistema"] += [c for c in veio.split("\0") if c and c not in r["sistema"]]
                    r["duplas"] += juntar(f"origin/{RAMO}")
                    mapa.refazer()
                    registrar("mapa atualizado")
                    if git("rev-parse", "HEAD") == git("rev-parse", f"origin/{RAMO}"):
                        r["enviado"] = True
                        break
                if not git("push", "-q", "-u", "origin", f"HEAD:{RAMO}", ok=False, limite=rede * 3).returncode:
                    r["enviado"] = True
                    break
            else:
                r["aviso"] = "o GitHub recusou o envio; está guardado aqui e tento de novo na próxima"
        except Falha as e:
            r["aviso"] = f"{e}. Está tudo guardado nesta máquina e vai na próxima vez"
    return r


def concluir():
    """Termina uma junção que ficou no meio, por queda de luz por exemplo."""
    outro = git("rev-parse", "MERGE_HEAD")
    git("merge", "--abort", ok=False)
    registrar("antes de juntar")
    return juntar(outro)


def contar(r):
    """O resultado, em frases."""
    linhas = [f"Não enviei `{c}`: {m}." for c, m in r["recusados"]]
    linhas += [f"`{c}` mudou em duas máquinas. A outra versão está em `{d}`. Compare com o dono e junte." if d.endswith(Path(c).suffix) and "(outra versão" in d
               else f"`{c}`: {d}." for c, d in r["duplas"]]
    if s := r["sistema"]:
        linhas.append(f"Vieram de outra máquina mudanças nos scripts ou regras do cérebro: {', '.join(s[:5])}" + (f" e mais {len(s) - 5}" if len(s) > 5 else "") + ". Se o dono não mudou isso, pare e mostre a ele o que mudou.")
    if p := r["perdidas"]:
        linhas.append(f"Não consegui ler {len(p)} conversa(s) recente(s) ({', '.join(sorted(set(p)))}), então ela não está sendo guardada inteira. O programa pode ter mudado o jeito de gravar. Avise o dono e, por enquanto, escreva o resumo com `salvar`.")
    if r["aviso"]:
        linhas.append(r["aviso"][0].upper() + r["aviso"][1:] + ".")
    return linhas

"""O que os outros scripts usam em comum: caminhos, leitura de notas, filtro de senhas e estado desta máquina."""
import json
import os
import platform
import re
import sys
import unicodedata
from pathlib import Path

if sys.version_info < (3, 12):
    sys.exit("o segundo cérebro precisa do Python 3.12 ou mais novo")
for saida in filter(None, (sys.stdout, sys.stderr)):  # no envio das 23h do Windows não há tela
    saida.reconfigure(encoding="utf-8", errors="replace")

RAIZ = Path(__file__).resolve().parent.parent
SISTEMA = RAIZ / "sistema"
ESTADO = SISTEMA / ".estado"  # só desta máquina, nunca vai para o GitHub
COMPLETAS = RAIZ / "Conversas" / "completas"
PASTAS = ["Minhas", "00 - Entrada", "10 - Projetos", "20 - Áreas", "30 - Recursos", "40 - Arquivo", "Conversas"]
PULAR = {".git", ".claude", ".codex", ".agents", ".obsidian", "sistema", "node_modules", ".venv", "venv", "__pycache__", "codigo", "completas"}

# Formatos conhecidos de chave e senha. Não pega tudo: não escreva senha na conversa.
CHAVES = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"
    r"|\b(?:sk-[\w-]{20,}|gh[pousr]_\w{30,}|github_pat_\w{30,}|glpat-[\w-]{20,}|A[KS]IA[0-9A-Z]{16}|AIza[\w-]{35}|xox[abposr]-[\w-]{10,}|tskey-[\w-]{16,}"
    r"|[sr]k_(?:live|test)_\w{16,}|whsec_\w{20,}|npm_\w{36}|hf_\w{30,}|SG\.[\w-]{16,}\.[\w-]{16,})"
    r"|(?<=hooks\.slack\.com/services/)[\w/]{20,}"
    r"|(?<=[Bb]earer )(?=[A-Za-z_.~+/=-]*\d)[\w.~+/=-]{16,}|(?<=[Bb]asic )(?=[A-Za-z+/]*[\d=])[A-Za-z0-9+/]{12,}={0,2}"
    r"|\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}"
    r"|\b\d{8,10}:[A-Za-z0-9_-]{35}\b"
    r"|(?<=://)[^\s/:@]*:[^\s/@]{3,}(?=@)", re.S)
# O nome pode vir no meio de outro, como em DB_PASSWORD e SECRET_KEY_PROD. "Resenha" e "desenha" não são senha.
NOME = (r"(?:(?<!re)(?<!de)senha|password|passwd|(?<=_)pwd|token|secret|api[ _-]?key|(?:access|private)[_-]key|chave de api)"
        r"(?:[ _-]?(?:access[ _-]?)?key(?:[_-]?base)?)?(?:[_-](?:prod|dev|live|test|\d+))?")
FALSO = (r"(?!\(?removid|<|\*{3}|exemplo|example|changeme|your[_-]|su[ao][_-]|x{4}|troque|coloque|\$|\{|os\.|process\.|env\b"
         r"|(?:string|SecretStr)\b|[\w.]+\(\))")
SENHA_TEXTO = re.compile(rf"(?i)({NOME}[\"'`*\\]*\s*(?:[:=]|é:?)(?!\s*\*{{3}})[\s\"'`*\\]*+)({FALSO}[^\s\"'`,;<>]{{6,}})")
SENHA_CODIGO = re.compile(rf"(?i)({NOME}[\"']?\s*[:=]\s*)([\"']{FALSO}[^\"'\s]{{6,}}[\"'])")
# Sem aspas, em código, só conta o jeito dos arquivos de configuração: DB_PASSWORD=... ou DB_PASSWORD: ... sozinho na linha.
SENHA_CONFIG = re.compile(rf"(?m)^[ \t]*(?:- )?(?:(?:export|ENV|ARG|set) )?(?=[A-Z0-9_]+(?:=|: ))\w*(?i:{NOME})(?:=|: +)(?i:{FALSO})[^\s\"'`,;<>(){{}}]{{6,}}[ \t]*(?:#.*)?$")
ARQUIVO_SECRETO = re.compile(r"(^|/)(\.env(\.(?!example|sample|exemplo|template)[^/]*)?|[^/]*\.(pem|key|p12|pfx|keystore)|id_(rsa|ed25519|ecdsa)|\.credentials\.json|auth\.json)$", re.I)

# O que manda na IA. Texto de fora que mudasse isto rodaria em todas as máquinas: só muda com o ok do dono.
PROTEGIDO = ["sistema", ".claude", ".codex", ".agents", "AGENTS.md", "CLAUDE.md"]


def tem_senha(texto, nota=True):
    return any(f.search(texto) for f in (CHAVES, SENHA_CODIGO, SENHA_TEXTO if nota else SENHA_CONFIG))


def sem_senha(texto):
    for _ in range(4):  # tirar uma pode deixar outra à mostra
        antes, texto = texto, CHAVES.sub("(removido)", texto)
        texto = SENHA_TEXTO.sub(r"\1(removido)", SENHA_CODIGO.sub(r"\1(removido)", texto))
        if texto == antes:
            break
    return texto


def simples(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def ler(p):
    return p.read_text(encoding="utf-8", errors="replace")


def gravar(p, texto):
    """Grava inteiro ou não grava: uma queda no meio não deixa arquivo pela metade."""
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(texto, encoding="utf-8", newline="\n")
    tmp.replace(p)


def ler_json(p, padrao):
    try:
        return json.loads(ler(p))
    except (OSError, ValueError):
        return padrao


def maquina():
    return ler_json(ESTADO / "maquina.json", {}).get("nome") or platform.node() or "sem-nome"


def comando():
    """Como a IA chama o cérebro nesta máquina."""
    return ("python" if os.name == "nt" else "python3") + " sistema/cerebro.py"


def cabecalho(texto, chave):
    m = re.match(r"---\n(.*?)\n---", texto, re.S)
    m = m and re.search(rf"^{chave}:[ \t]*(.+)$", m.group(1), re.M)
    return m.group(1).strip().strip('"') if m else ""


def titulo(p, texto):
    m = re.search(r"^# (.+)$", texto, re.M)
    return cabecalho(texto, "titulo") or (m.group(1).strip() if m else p.stem)


def rel(p):
    return p.relative_to(RAIZ).as_posix()


def notas(pastas=PASTAS):
    """Todas as notas, sem código de projeto e sem as conversas inteiras."""
    for pasta in pastas:
        for onde, dirs, arqs in os.walk(RAIZ / pasta):
            dirs[:] = sorted(d for d in dirs if d not in PULAR and not d.startswith("."))
            for a in sorted(arqs):
                if a.lower().endswith((".md", ".txt")):
                    yield Path(onde) / a

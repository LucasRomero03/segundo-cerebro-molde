"""Confere uma pesquisa: cada afirmacao tem link, e os links abrem.

Uso: cerebro.py fontes <arquivo.md> [--sem-rede]
Nao diz se a fonte sustenta a frase: isso quem confere e o cerebro ou voce.
"""
import ipaddress
import re
import socket
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

SECOES = ("o que se sabe", "o que é incerto")
LINK = re.compile(r"\]\((https?://(?:[^()\s]|\([^()\s]*\))+)\)")


def sem_fonte(texto):
    """Vale o link do item ou o da linha que abre o grupo dele."""
    secao, grupo, itens = "", "", []
    for linha in texto.splitlines():
        if linha.startswith("## "):
            secao, grupo = linha[3:].strip().lower(), ""
        elif secao in SECOES and re.match(r"[-*] ", linha):
            itens.append([linha, grupo])
        elif secao in SECOES and itens and linha.startswith("  "):
            itens[-1][0] += " " + linha.strip()
        elif linha.strip() and not linha.startswith("|"):
            grupo = linha
    return len(itens), [i for i, g in itens if not LINK.search(i + g)]


def publico(url):
    """So deixa sair para a internet: um link nunca alcanca a rede interna."""
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return False
    return all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(u.hostname, u.port or 443))


class Desvio(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, novo):
        if not publico(novo):
            raise urllib.error.URLError("desvio para rede interna")
        return super().redirect_request(req, fp, code, msg, headers, novo)


def abrir(url):
    try:
        if not publico(url):
            return "ruim", "endereço não permitido"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; conferir-fontes)"})
        with urllib.request.build_opener(Desvio).open(req, timeout=12) as r:
            return "ok", str(r.status)
    except urllib.error.HTTPError as e:
        return ("ruim" if e.code in (404, 410) else "duvida"), f"código {e.code}"
    except socket.gaierror:
        return "ruim", "site não existe"
    except (OSError, ValueError) as e:
        return "duvida", str(getattr(e, "reason", e))[:60]


def main(pedido):
    args = [a for a in pedido if a != "--sem-rede"]
    if len(args) != 1:
        sys.exit(__doc__.strip())
    texto = Path(args[0]).expanduser().read_text(encoding="utf-8")
    total, faltam = sem_fonte(texto)
    if not total:
        sys.exit("não achei itens em '## O que se sabe' nem em '## O que é incerto'")
    links = list(dict.fromkeys(LINK.findall(texto)))
    problemas = [f"sem fonte: {i[:120]}" for i in faltam]
    duvidas = []
    if "--sem-rede" not in pedido:
        with ThreadPoolExecutor(6) as fila:
            for url, (estado, motivo) in zip(links, fila.map(abrir, links)):
                if estado == "ruim":
                    problemas.append(f"link morto ({motivo}): {url}")
                elif estado == "duvida":
                    duvidas.append(f"não deu para abrir por script ({motivo}): {url}")
    print(f"{total} afirmações, {len(links)} links")
    print("\n".join(problemas + duvidas) or "todas têm fonte e todos os links abrem")
    sys.exit(1 if problemas else 0)

"""Perguntas de revisao dos estudos, em "20 - Áreas/Estudos/<assunto>.json". Cada acerto espaca a proxima vez.

  estudo hoje [assunto]                                o que revisar hoje
  estudo pergunta <assunto> "<pergunta>" "<resposta>"  guarda uma pergunta
  estudo nota <assunto> <numero> certo|errado          registra e marca a proxima data
"""
import json
import re
import sys
from datetime import date, timedelta

from comum import RAIZ, gravar as gravar_texto

PASTA = RAIZ / "20 - Áreas/Estudos"
DIAS = [1, 3, 7, 16, 35, 90]


def arquivo(assunto):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", assunto):
        sys.exit("assunto so com letras minusculas, numeros e hifen, ex.: sql")
    return PASTA / f"{assunto}.json"


def ler(assunto):
    a = arquivo(assunto)
    return json.loads(a.read_text(encoding="utf-8")) if a.exists() else []


def gravar(assunto, lista):
    gravar_texto(arquivo(assunto), json.dumps(lista, indent=1, ensure_ascii=False) + "\n")


def hoje(assunto=None):
    total, depois = 0, []
    for nome in [assunto] if assunto else sorted(a.stem for a in PASTA.glob("*.json")):
        for i, p in enumerate(ler(nome), 1):
            if p["quando"] <= date.today().isoformat():
                total += 1
                print(f"{nome} {i}: {p['pergunta']}\n   resposta: {p['resposta']}")
            else:
                depois.append(p["quando"])
    if not total:
        print("nada para revisar hoje" + (f"; a proxima e em {min(depois)}" if depois else ""))


def pergunta(assunto, texto, resposta):
    lista = ler(assunto)
    if any(p["pergunta"].strip().lower() == texto.strip().lower() for p in lista):
        sys.exit("essa pergunta ja existe")
    lista.append({"pergunta": texto, "resposta": resposta, "acertos": 0, "quando": (date.today() + timedelta(1)).isoformat()})
    gravar(assunto, lista)
    print(f"{assunto} {len(lista)}: guardada para amanha")


def nota(assunto, numero, resultado):
    lista = ler(assunto)
    if not numero.isdigit() or not 1 <= int(numero) <= len(lista) or resultado not in ("certo", "errado"):
        sys.exit(__doc__)
    p = lista[int(numero) - 1]
    p["acertos"] = p["acertos"] + 1 if resultado == "certo" else 0
    p["quando"] = (date.today() + timedelta(DIAS[min(p["acertos"], len(DIAS) - 1)])).isoformat()
    gravar(assunto, lista)
    print(f"{assunto} {numero}: volta em {p['quando']}")


def main(a):
    if a[:1] == ["hoje"] and len(a) <= 2:
        hoje(*a[1:])
    elif a[:1] == ["pergunta"] and len(a) == 4:
        pergunta(*a[1:])
    elif a[:1] == ["nota"] and len(a) == 4:
        nota(*a[1:])
    else:
        sys.exit(__doc__)

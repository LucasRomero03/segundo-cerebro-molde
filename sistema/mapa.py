"""Faz o MAPA.md: uma linha por nota, para a IA achar sem abrir tudo."""
from comum import RAIZ, cabecalho, gravar, ler, notas, rel, titulo

CONVERSAS = 15  # as mais novas que aparecem


def linha(p):
    texto = ler(p)
    resumo = cabecalho(texto, "resumo")
    situacao = cabecalho(texto, "status")
    fim = ". ".join(x for x in (situacao, resumo) if x)
    return f"- [{titulo(p, texto)}](<{rel(p)}>)" + (f": {fim}" if fim else "")


def montar():
    partes = ["# Mapa", "Feito por script a cada vez que salva. Não edite."]
    for pasta, nome in (("10 - Projetos", "Projetos"), ("20 - Áreas", "Áreas"), ("30 - Recursos", "Recursos"),
                        ("00 - Entrada", "Entrada, esperando lugar"), ("Minhas", "Minhas, escritas pelo dono")):
        achadas = [p for p in notas([pasta]) if p.stem != pasta.split(" - ")[-1]]
        if pasta == "10 - Projetos":  # de cada projeto, só a nota dele
            achadas = [p for p in achadas if len(p.relative_to(RAIZ / pasta).parts) == 1 or p.stem == p.parent.name]
        partes.append(f"## {nome}\n\n" + ("\n".join(map(linha, achadas)) or "Nada ainda."))
    conversas = sorted((RAIZ / "Conversas").glob("*.md"), key=lambda p: p.name, reverse=True)
    resto = f"\n- e mais {len(conversas) - CONVERSAS} em `Conversas/`" if len(conversas) > CONVERSAS else ""
    partes.append("## Conversas\n\n" + ("\n".join(map(linha, conversas[:CONVERSAS])) + resto if conversas else "Nada ainda."))
    guardadas = sum(1 for p in notas(["40 - Arquivo"]) if p.stem != "Arquivo")
    partes.append(f"## Arquivo\n\n{guardadas} nota(s) terminada(s). Use `buscar`.")
    return "\n\n".join(partes) + "\n"


def refazer():
    novo, p = montar(), RAIZ / "MAPA.md"
    if not p.exists() or ler(p) != novo:
        gravar(p, novo)

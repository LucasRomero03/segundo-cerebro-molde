"""Transforma a conversa que o Claude Code ou o Codex gravam no disco em um texto que qualquer um lê.

Vai tudo, também o que os programas mostraram. Senha conhecida vira (removido). Imagem vira só um aviso.
"""
import json
import re
import time
from datetime import datetime
from pathlib import Path

from comum import COMPLETAS, ESTADO, RAIZ, cabecalho, gravar, ler, ler_json, maquina, rel, sem_senha, titulo

SESSOES = ESTADO / "sessoes"
PARTE = 8_000_000  # letras por arquivo
LIMITE = re.compile(r"(?i)\b(hit|reached) your .{0,30}limit\b")
COM_FUSO = "%Y-%m-%d %H:%M:%S %z"  # as máquinas podem ter relógios em fusos diferentes
AVISOS = re.compile(r"<(system-reminder|environment_context|user_instructions|INSTRUCTIONS|local-command-caveat)\b.*?</\1>", re.S)


def sessao(id_):
    return SESSOES / (re.sub(r"[^\w-]", "", id_)[:80] + ".json")


def hora(t):
    try:
        return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone()
    except (ValueError, AttributeError, TypeError):
        return None


def bloco(texto):
    """Cerca o texto com mais crases do que as que ele tem dentro."""
    cerca = "`" * max(3, 1 + max((len(x) for x in re.findall(r"`+", texto)), default=0))
    return f"{cerca}\n{texto.rstrip()}\n{cerca}"


def em_texto(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "\n".join(filter(None, (em_texto(x) for x in c)))
    if isinstance(c, dict):
        if "image" in str(c.get("type", "")):
            return "(imagem)"
        for k in ("text", "content", "output"):
            if k in c:
                return em_texto(c[k])
        return json.dumps(c, ensure_ascii=False)
    return "" if c is None else str(c)


def pedido(entrada):
    """O que a IA mandou o programa fazer, sem o embrulho."""
    if isinstance(entrada, str):
        try:
            entrada = json.loads(entrada)
        except ValueError:
            return entrada
    if isinstance(entrada, dict):
        return "\n".join(f"{k}: {v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}" for k, v in entrada.items())
    return em_texto(entrada)


def do_claude(d):
    if d.get("type") not in ("user", "assistant") or d.get("isMeta") or d.get("isSidechain"):
        return
    c = (d.get("message") or {}).get("content")
    for b in [{"type": "text", "text": c}] if isinstance(c, str) else c or []:
        tipo = b.get("type")
        if tipo == "text":
            yield ("dono" if d["type"] == "user" else "ia"), b.get("text", "")
        elif tipo == "tool_use":
            yield "usou", (b.get("name", "?"), pedido(b.get("input")))
        elif tipo == "tool_result":
            yield "mostrou", em_texto(b.get("content"))
        elif tipo == "image":
            yield "dono", "(imagem)"


def do_codex(d):
    p = d.get("payload")
    if d.get("type") != "response_item" or not isinstance(p, dict):
        return
    tipo = p.get("type", "")
    if tipo == "message" and p.get("role") in ("user", "assistant"):
        texto = em_texto(p.get("content"))
        if not texto.startswith("# AGENTS.md"):
            yield ("dono" if p["role"] == "user" else "ia"), texto
    elif tipo.endswith("_call"):
        yield "usou", (p.get("name") or tipo.removesuffix("_call"), pedido(p.get("arguments") or p.get("input") or p.get("action")))
    elif tipo.endswith("_output"):
        yield "mostrou", em_texto(p.get("output"))


def converter(arquivo, ia, resumida=0):
    """Devolve (texto, ficha). `resumida` é quando o resumo foi gravado: conta o que o dono disse depois dele."""
    pedacos, comeco, fim, ultimo = [], None, None, None
    d_ = {"mensagens": 0, "passos": 0, "depois": 0, "salva": False, "limite": False, "primeira": "", "pedido": ""}
    ler_linha = do_codex if ia == "Codex" else do_claude
    with open(arquivo, encoding="utf-8", errors="replace") as f:
        for linha in f:
            try:
                d = json.loads(linha)
            except ValueError:
                continue  # última linha ainda sendo gravada
            if not isinstance(d, dict):
                continue
            quando = hora(d.get("timestamp"))
            for tipo, conteudo in ler_linha(d):
                comeco, fim = comeco or quando, quando or fim
                if tipo == "usou":
                    d_["passos"] += 1
                    d_["salva"] |= "cerebro.py salvar" in conteudo[1]
                    pedacos.append(f"**Usou {conteudo[0]}**\n\n{bloco(conteudo[1])}")
                    continue
                conteudo = AVISOS.sub("", conteudo).strip()
                if not conteudo:
                    continue
                if tipo == "mostrou":
                    pedacos.append(f"**Resultado**\n\n{bloco(conteudo)}")
                    continue
                d_["limite"] = tipo == "ia" and len(conteudo) < 300 and bool(LIMITE.search(conteudo))
                if tipo == "dono":
                    d_["mensagens"] += 1
                    fala = " ".join(sem_senha(conteudo).split())[:300]  # limpa antes de cortar: chave pela metade o filtro não reconhece
                    if not fala.startswith(("<", "[Request")):  # /exit e afins não são pedido
                        d_["pedido"], d_["primeira"] = fala, d_["primeira"] or fala[:90]
                        d_["salva"] &= len(fala) <= 25
                        # "valeu, até mais" depois de salvar não reabre a conversa
                        d_["depois"] += bool(resumida and len(fala) > 25 and quando and quando.timestamp() > resumida)
                if tipo != ultimo or tipo == "dono":
                    pedacos.append(f"## {'Você' if tipo == 'dono' else ia}" + (f", {quando:%H:%M}" if quando else ""))
                pedacos.append(conteudo)
                ultimo = tipo
    agora = datetime.now().astimezone()
    d_["inicio"], d_["ultima"] = (f"{x or agora:{COM_FUSO}}" for x in (comeco, fim))
    return "\n\n".join(pedacos), d_


def registrar(e, ia):
    """Anota onde a conversa está gravada, para exportar depois."""
    s = sessao(e["session_id"])
    d = ler_json(s, {}) or {"ia": ia, "desde": time.time(), "meus": {}}
    d["transcricao"] = e.get("transcript_path") or d.get("transcricao")
    d.setdefault("arquivo", f"{datetime.now():%Y-%m-%d} {s.stem[-8:]}.md")
    gravar(s, json.dumps(d, ensure_ascii=False))
    return d


def exportar():
    """Exporta toda conversa que andou desde a última vez. Devolve as que o dono teve e o script não conseguiu ler."""
    perdidas, resumos = [], resumos_por_conversa()
    for s in SESSOES.glob("*.json"):
        d = ler_json(s, {})
        origem = Path(d.get("transcricao") or "")
        # houve pedido há mais de 2 minutos (antes disso o programa pode não ter gravado) e há menos de 3 dias
        falou = 120 < time.time() - d.get("falou", 0) < 3 * 86400
        if not d.get("arquivo") or not origem.is_file():
            if falou and not d.get("exportada"):
                perdidas.append(d.get("ia", "?"))
            continue
        resumida = resumos[d["arquivo"]][0].stat().st_mtime if d["arquivo"] in resumos else 0
        marca = max(origem.stat().st_mtime, resumida)
        if marca <= d.get("exportada", 0):
            continue
        texto, f = converter(origem, d.get("ia", "Claude"), resumida)
        if falou and (not f["mensagens"] or f["mensagens"] >= 3 and not f["passos"] and f"## {d.get('ia')}" not in texto):
            perdidas.append(d.get("ia", "?"))  # nenhum pedido, ou só pedidos sem nenhuma resposta: o formato mudou
        if not f["mensagens"]:
            continue
        texto = sem_senha(texto)
        f |= {"primeira": sem_senha(f["primeira"]), "pedido": sem_senha(f["pedido"]), "mexeu": list(d.get("meus", {}))[-15:]}
        f |= {k: d[k] for k in ("continua", "assumida") if d.get(k)}
        ficha = "".join(f"{k}: {v if k in ('inicio', 'ultima', 'assumida') else json.dumps(v, ensure_ascii=False)}\n" for k, v in f.items())
        partes = [texto[i:i + PARTE] for i in range(0, len(texto), PARTE)]
        base = COMPLETAS / d["arquivo"]
        for n, parte in enumerate(partes, 1):
            alvo = base if n == 1 else base.with_name(f"{base.stem} parte {n}.md")
            gravar(alvo, f"---\ntipo: conversa inteira\nia: {d.get('ia')}\nmaquina: {maquina()}\n"
                         f"sessao: {s.stem}\n{ficha}---\n\n{parte}\n")
        atual = ler_json(s, d)  # outra trava pode ter mexido enquanto isto rodava
        atual["exportada"] = marca
        gravar(s, json.dumps(atual, ensure_ascii=False))
    return perdidas


def resumos_por_conversa():
    resumos = {}
    for p in (RAIZ / "Conversas").glob("*.md"):
        t = ler(p)
        resumos[cabecalho(t, "completa").split("/")[-1] or p.name] = (p, t)
    return resumos


def aqui(quando):
    """A hora gravada em qualquer máquina, no relógio desta."""
    try:
        return f"{datetime.strptime(quando, COM_FUSO).astimezone():%Y-%m-%d %H:%M:%S}"
    except ValueError:
        return quando[:19]


def valor(topo, chave, padrao=""):
    """Campo que o script gravou em JSON."""
    m = re.search(rf"^{chave}: (.+)$", topo, re.M)
    try:
        return json.loads(m.group(1)) if m else padrao
    except ValueError:
        return padrao


def listar():
    """Uma ficha por conversa, a mais recente antes. É daqui que o painel vai ler."""
    resumos, fichas, seguiu = resumos_por_conversa(), [], {}
    for p in COMPLETAS.glob("*.md"):
        if " parte " in p.name:
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            topo = f.read(6000).split("\n---\n", 1)[0]
        if continua := valor(topo, "continua"):
            seguiu[continua] = max(seguiu.get(continua, ""), aqui(cabecalho(topo + "\n---", "assumida")))
        r, t = resumos.pop(p.name, (None, ""))
        fichas.append({"arquivo": rel(p), "resumo": rel(r) if r else "", "assunto": titulo(r, t) if r else valor(topo, "primeira"),
                       "situacao": (cabecalho(t, "situacao") or "parada") if r else "sem resumo", "falta": cabecalho(t, "falta"),
                       **{k: cabecalho(topo + "\n---", k) for k in ("ia", "maquina", "sessao")}, "ultima": aqui(cabecalho(topo + "\n---", "ultima")),
                       **{k: valor(topo, k, 0) for k in ("mensagens", "passos", "depois", "salva", "limite")}, "pedido": valor(topo, "pedido"),
                       "continua": continua, "mexeu": valor(topo, "mexeu", [])})
    fichas.sort(key=lambda f: f["ultima"], reverse=True)
    for f in fichas:  # outra conversa assumiu o trabalho, e esta não andou mais
        if f["situacao"] != "encerrada" and f["ultima"] <= seguiu.get(f["arquivo"].split("/")[-1], ""):
            f["situacao"] = "continuada"
    por_nome = {f["arquivo"].split("/")[-1]: f for f in fichas}
    for f in reversed(fichas):  # "continua de onde parou" não diz nada: vale o assunto da primeira
        if not f["resumo"] and f["continua"] in por_nome:
            f["assunto"] = por_nome[f["continua"]]["assunto"]
    return fichas


def trabalho(f):
    """Saudação solta não conta. Um pedido só, com vários passos, conta."""
    return bool(f["resumo"]) or f["mensagens"] >= 3 or f["passos"] >= 3


def sem_salvar(menos=""):
    """Conversas dos últimos 7 dias que pararam sem resumo, ou que andaram depois dele. A mais recente antes."""
    corte = f"{datetime.fromtimestamp(time.time() - 7 * 86400):%Y-%m-%d}"
    return [f for f in listar() if f["ultima"] >= corte and f["arquivo"].split("/")[-1] != menos and trabalho(f)
            and (f["situacao"] == "sem resumo" and not f["salva"] or f["situacao"] == "parada" and f["depois"])]


def sem_resumo(menos=""):
    return [(RAIZ / f["arquivo"], f["assunto"]) for f in sem_salvar(menos) if not f["resumo"]]


def ha_quanto(quando):
    try:
        d = datetime.now() - datetime.strptime(quando, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return "sem data"
    minutos = max(0, int(d.total_seconds() // 60))
    return f"há {minutos} min" if minutos < 60 else f"há {minutos // 60} h" if minutos < 1440 else "há 1 dia" if minutos < 2880 else f"há {minutos // 1440} dias"


RESULTADO = re.compile(r"\*\*Resultado\*\*\n\n(`{3,})\n(.*?)\n\1(?!`)", re.S)
USO = re.compile(r"\*\*Usou (.+?)\*\*\n\n(`{3,})\n(.*?)\n\2(?!`)", re.S)


def final(arquivo, maximo=6000):
    """O fim da conversa, enxuto: falas inteiras, cada passo em uma linha, e o que o último programa mostrou."""
    p = RAIZ / arquivo
    partes = sorted(p.parent.glob(f"{p.stem} parte *.md"), key=lambda x: int(x.stem.rsplit(" ", 1)[1]))
    texto = "\n\n" + ler(partes[-1] if partes else p).split("\n---\n", 1)[-1].strip()
    if len(texto) > 600_000:
        texto = texto[texto.find("\n\n## ", len(texto) - 600_000):]
    fim = len(texto)
    texto = RESULTADO.sub(lambda m: f"(o último programa mostrou) {m.group(2)[-500:]}" if m.end() == fim else "", texto)
    texto = USO.sub(lambda m: f"- usou {m.group(1)}: {' '.join(m.group(3).split())[:200]}", texto)
    texto = re.sub(r"\n{2,}(?=- usou )", "\n", re.sub(r"\n{3,}", "\n\n", texto))
    if len(texto) <= maximo:
        return texto.strip()
    corte = len(texto) - maximo
    falas = [m.start() for m in re.finditer(r"\n\n## Você", texto) if m.start() < corte]
    pedidos = [texto[i:i + 1500].split("\n\n## ", 2)[1] for i in dict.fromkeys(falas[:1] + falas[-1:])]  # o primeiro pedido e o que estava valendo
    return "\n\n".join([*(f"## {x[:1200].strip()}" for x in pedidos), "(...)", texto[corte:].split("\n", 1)[-1].strip()])


def assumir(antiga, nova):
    """Anota que a conversa `nova` continua a `antiga`."""
    for s in SESSOES.glob("*.json"):
        d = ler_json(s, {})
        if d.get("arquivo") == nova and nova != antiga:
            d["continua"], d["assumida"] = antiga, f"{datetime.now().astimezone():{COM_FUSO}}"
            d["exportada"] = 0  # exporta de novo, para as outras máquinas saberem
            gravar(s, json.dumps(d, ensure_ascii=False))
            return True
    return False

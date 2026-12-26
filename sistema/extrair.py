"""Tira o texto de PDF, Word ou Excel, com o número da página ou da linha. O original não muda.

  cerebro.py extrair <arquivo.pdf|.docx|.xlsx>

Word e Excel são lidos só com o Python. PDF usa o pdftotext, que vem junto com o Git no Windows, ou o pypdf, se houver.
"""
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from comum import ESTADO, gravar

MAXIMO = 300_000_000  # tamanho aberto: barra arquivo feito para travar a máquina
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"


def abrir(z, nome):
    dados = z.read(nome)
    if b"<!DOCTYPE" in dados[:2000] or b"<!ENTITY" in dados:
        sys.exit("não abri: o arquivo tem uma construção que documento normal não usa")
    return ElementTree.fromstring(dados)


def word(z):
    def texto(no):
        return "".join(t.text or "" if t.tag == W + "t" else "\t" if t.tag == W + "tab" else "\n" if t.tag == W + "br" else "" for t in no.iter())

    print_ = ["=== documento ==="]
    for no in abrir(z, "word/document.xml").find(W + "body"):
        if no.tag == W + "p" and (t := texto(no).strip()):
            estilo = no.find(f"{W}pPr/{W}pStyle")
            print_.append(("## " if estilo is not None and re.match(r"(?i)(heading|title|t.tulo)", estilo.get(W + "val", "")) else "") + t)
        elif no.tag == W + "tbl":
            print_ += [" | ".join(texto(c).strip().replace("\n", " ") for c in linha.findall(W + "tc")) for linha in no.iter(W + "tr")]
    return "\n".join(print_)


def excel(z):
    nomes = set(z.namelist())
    frases = ["".join(t.text or "" for t in si.iter(S + "t")) for si in abrir(z, "xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in nomes else []
    destino = {r.get("Id"): r.get("Target") for r in abrir(z, "xl/_rels/workbook.xml.rels")}
    saida = []
    for aba in abrir(z, "xl/workbook.xml").iter(S + "sheet"):
        alvo = destino[aba.get(REL)].lstrip("/")
        alvo = alvo if alvo.startswith("xl/") else "xl/" + alvo
        saida.append(f"=== aba {aba.get('name')} ===")
        if alvo not in nomes:
            continue
        for linha in abrir(z, alvo).iter(S + "row"):
            celulas = []
            for c in linha.findall(S + "c"):
                v = c.find(S + "v")
                t = "".join(x.text or "" for x in c.iter(S + "t")) if c.get("t") == "inlineStr" else "" if v is None else v.text or ""
                if c.get("t") == "s" and t:
                    t = frases[int(t)]
                if t:
                    celulas.append(f"{c.get('r')}={t}")
            if celulas:
                saida.append(" | ".join(celulas))
    return "\n".join(saida) + "\n(datas do Excel aparecem como número de dias desde 1899-12-30)"


def pdf(a):
    programa = shutil.which("pdftotext")
    if not programa and (git := shutil.which("git")):
        achado = Path(git).resolve().parent.parent / "mingw64/bin/pdftotext.exe"
        programa = str(achado) if achado.exists() else None
    if programa:
        r = subprocess.run([programa, "-layout", "-enc", "UTF-8", str(a), "-"], capture_output=True, timeout=120)
        if r.returncode:
            sys.exit("não consegui abrir o PDF: " + r.stderr.decode(errors="replace").strip()[:200])
        paginas = r.stdout.decode("utf-8", errors="replace").split("\f")
        paginas = paginas[:-1] if len(paginas) > 1 and not paginas[-1].strip() else paginas
    else:
        try:
            from pypdf import PdfReader
        except ImportError:
            sys.exit("esta máquina não tem leitor de PDF em texto; use a sua própria leitura de PDF, se tiver")
        paginas = [p.extract_text() or "" for p in PdfReader(a).pages]
    return "\n".join(f"=== página {i} ===\n{t.strip() or '(página sem texto)'}\n" for i, t in enumerate(paginas, 1))


def main(args):
    if len(args) != 1:
        sys.exit(__doc__.strip())
    a = Path(args[0]).expanduser().resolve()
    if not a.is_file():
        sys.exit(f"não achei {a}")
    tipo = a.suffix.lower()
    if tipo == ".pdf":
        texto = pdf(a)
    elif tipo in (".docx", ".xlsx"):
        try:
            with zipfile.ZipFile(a) as z:
                if sum(i.file_size for i in z.infolist()) > MAXIMO:
                    sys.exit("não abri: o arquivo é grande demais por dentro")
                texto = word(z) if tipo == ".docx" else excel(z)
        except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as e:
            sys.exit(f"não consegui abrir: o arquivo parece estragado ou ter senha ({type(e).__name__})")
    else:
        sys.exit("só sei abrir .pdf, .docx e .xlsx; formato antigo (.doc, .xls): salve de novo no formato novo")
    destino = ESTADO / "tmp" / (re.sub(r"[^\w.-]+", "-", a.name) + ".txt")
    gravar(destino, texto)
    print(f"{os.path.relpath(destino)}: {len(texto.split())} palavras, {texto.count('=== ') // 1} parte(s)")
    if vazias := texto.count("(página sem texto"):
        print(f"atenção: {vazias} página(s) sem texto; parecem imagem ou papel escaneado, e isso eu não leio")

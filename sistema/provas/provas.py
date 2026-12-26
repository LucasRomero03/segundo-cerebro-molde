#!/usr/bin/env python3
"""Provas do segundo cérebro. Tudo acontece em pastas temporárias, com um GitHub de mentira: nada daqui é tocado.

  python3 sistema/provas/provas.py          todas
  python3 sistema/provas/provas.py Sincronia   só um grupo
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

ORIGEM = Path(__file__).resolve().parents[2]
DONA = "Zul" + "mira"  # partido, para a busca pelo nome não achar este arquivo
CHAVE = "ghp_" + "a1B2c3D4e5" * 4


def rodar(*a, cwd, entrada=None, certo=True):
    r = subprocess.run([str(x) for x in a], cwd=cwd, input=entrada, capture_output=True, text=True, encoding="utf-8", timeout=90)
    if certo and r.returncode:
        raise AssertionError(f"{a}: {r.stdout}{r.stderr}")
    return r


class Base(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix="prova-cerebro-"))
        self.github = self.t / "github.git"
        rodar("git", "init", "-q", "--bare", "-b", "main", self.github, cwd=self.t)
        self.pc = self.t / "pc" / "segundo-cerebro"
        # só o sistema é copiado: as notas do dono não entram nas provas
        self.pc.mkdir(parents=True)
        for c in ("sistema", ".claude", ".codex", ".agents"):
            shutil.copytree(ORIGEM / c, self.pc / c, ignore=shutil.ignore_patterns(".estado", "__pycache__", "settings.local.json"))
        for c in ("AGENTS.md", "CLAUDE.md", ".gitignore", ".gitattributes"):
            shutil.copy(ORIGEM / c, self.pc / c)
        for c, texto in (("SOBRE-MIM.md", "# Sobre mim\n\nPessoa inventada.\n"), ("AGORA.md", "# Agora\n\nNada.\n"), ("00 - Entrada/Entrada.md", "# Entrada\n"),
                         ("30 - Recursos/Recursos.md", "# Recursos\n"), ("Minhas/.gitkeep", ""), ("Conversas/completas/.gitkeep", "")):
            self.nota(self.pc, c, texto)
        self.cerebro(self.pc, "preparar", "--nome", "pc", "--autor", "Prova", "prova@exemplo.com")
        rodar("git", "remote", "add", "origin", self.github, cwd=self.pc)

    def tearDown(self):
        def solta(f, p, _):
            os.chmod(p, 0o700)
            f(p)
        shutil.rmtree(self.t, onexc=solta)

    def cerebro(self, onde, *a, certo=True):
        return rodar(sys.executable, onde / "sistema/cerebro.py", *a, cwd=onde, certo=certo)

    def gancho(self, onde, acao, dados, certo=True, codex=False):
        e = {"session_id": "sessao-0001", "cwd": str(onde), **dados}
        return rodar(sys.executable, onde / "sistema/gancho.py", acao, *(["--codex"] if codex else []), cwd=onde, entrada=json.dumps(e), certo=certo)

    def outra(self, nome="vps"):
        p = self.t / nome / "segundo-cerebro"
        p.parent.mkdir()
        rodar("git", "clone", "-q", self.github, p, cwd=self.t)
        self.cerebro(p, "preparar", "--nome", nome, "--autor", "Prova", "prova@exemplo.com")
        return p

    def nota(self, onde, caminho, texto):
        p = onde / caminho
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8", newline="\n")
        return p

    def no_github(self):
        return rodar("git", "-c", "core.quotepath=false", "ls-tree", "-r", "--name-only", "main", cwd=self.github).stdout.splitlines()


class Sincronia(Base):
    def test_vai_e_volta(self):
        self.nota(self.pc, "30 - Recursos/Café.md", "# Café\n\nMoer na hora.\n")
        self.assertIn("enviado ao GitHub", self.cerebro(self.pc, "salvar", "café").stdout)
        vps = self.outra()
        self.assertIn("Moer na hora", (vps / "30 - Recursos/Café.md").read_text(encoding="utf-8"))
        self.nota(vps, "30 - Recursos/Chá.md", "# Chá\n")
        self.cerebro(vps, "salvar", "chá")
        self.cerebro(self.pc, "salvar")
        self.assertTrue((self.pc / "30 - Recursos/Chá.md").exists())
        self.assertIn("Chá", (self.pc / "MAPA.md").read_text(encoding="utf-8"))

    def test_mesma_nota_nos_dois_lados(self):
        n = "30 - Recursos/Disputa.md"
        self.nota(self.pc, n, "# Disputa\n\noriginal\n")
        self.cerebro(self.pc, "salvar")
        vps = self.outra()
        self.nota(self.pc, n, "# Disputa\n\nversão do pc\n")
        self.nota(vps, n, "# Disputa\n\nversão da vps\n")
        self.cerebro(vps, "salvar")
        saida = self.cerebro(self.pc, "salvar").stdout
        self.assertIn("mudou em duas máquinas", saida)
        juntas = "".join(p.read_text(encoding="utf-8") for p in (self.pc / "30 - Recursos").glob("Disputa*"))
        self.assertIn("versão do pc", juntas)
        self.assertIn("versão da vps", juntas)
        self.assertNotIn("<<<<", juntas)
        self.cerebro(vps, "salvar")
        self.assertEqual(len(list((vps / "30 - Recursos").glob("Disputa*"))), 2)
        self.assertIn("Duas versões", self.cerebro(vps, "situacao").stdout)

    def test_uma_apaga_e_a_outra_muda(self):
        n = "30 - Recursos/Some.md"
        self.nota(self.pc, n, "# Some\n\num\n")
        self.cerebro(self.pc, "salvar")
        vps = self.outra()
        (self.pc / n).unlink()
        self.nota(vps, n, "# Some\n\nmudou na vps\n")
        self.cerebro(vps, "salvar")
        self.cerebro(self.pc, "salvar")
        self.assertIn("mudou na vps", (self.pc / n).read_text(encoding="utf-8"))

    def test_senha_nao_sobe(self):
        self.nota(self.pc, "30 - Recursos/Boa.md", "# Boa\n")
        self.nota(self.pc, "30 - Recursos/Ruim.md", f"# Ruim\n\nchave {CHAVE}\n")
        self.nota(self.pc, "30 - Recursos/Wifi.md", "a senha: abacaxi77\n")
        self.nota(self.pc, "10 - Projetos/x/codigo/a.py", 'import os\ntoken = os.environ["TOKEN"]\n')
        self.nota(self.pc, "10 - Projetos/x/codigo/.env", "A=1\n")
        r = self.cerebro(self.pc, "salvar", certo=False)
        self.assertEqual(r.returncode, 1)
        la = self.no_github()
        self.assertIn("30 - Recursos/Boa.md", la)
        self.assertIn("10 - Projetos/x/codigo/a.py", la)
        for x in ("30 - Recursos/Ruim.md", "30 - Recursos/Wifi.md", "10 - Projetos/x/codigo/.env"):
            self.assertNotIn(x, la)
        self.assertTrue((self.pc / "30 - Recursos/Ruim.md").exists())

    def test_senha_em_nota_que_ja_subiu(self):
        n = "30 - Recursos/Antes.md"
        self.nota(self.pc, n, "# Antes\n")
        self.cerebro(self.pc, "salvar")
        self.nota(self.pc, n, f"# Antes\n{CHAVE}\n")
        self.cerebro(self.pc, "salvar", certo=False)
        self.assertNotIn(CHAVE, rodar("git", "log", "-p", "-m", "--all", cwd=self.github).stdout)

    def test_senha_nao_sobe_nem_quando_ha_disputa(self):
        n = "30 - Recursos/Disputa.md"
        self.nota(self.pc, n, "# Disputa\n\noriginal\n")
        self.cerebro(self.pc, "salvar")
        vps = self.outra()
        self.nota(vps, n, "# Disputa\n\nda vps\n")
        self.cerebro(vps, "salvar")
        self.nota(self.pc, n, "# Disputa\n\ndo pc\n")
        self.nota(self.pc, "30 - Recursos/Ruim.md", f"chave {CHAVE}\n")
        self.assertIn("mudou em duas máquinas", self.cerebro(self.pc, "salvar", certo=False).stdout)
        self.assertNotIn(CHAVE, rodar("git", "log", "-p", "-m", "--all", cwd=self.github).stdout)

    def test_projeto_com_git_proprio(self):
        self.nota(self.pc, "10 - Projetos/y/codigo/a.txt", "a\n")
        rodar("git", "init", "-q", cwd=self.pc / "10 - Projetos/y/codigo")
        for c in (["add", "-A"], ["-c", "user.name=x", "-c", "user.email=x@x", "commit", "-qm", "x"]):
            rodar("git", *c, cwd=self.pc / "10 - Projetos/y/codigo")
        self.assertIn("Git próprio", self.cerebro(self.pc, "salvar", certo=False).stdout)

    def test_grande_e_nome_ruim(self):
        with open(self.pc / "30 - Recursos/filme.bin", "wb") as f:
            f.truncate(21_000_000)
        if os.name != "nt":
            self.nota(self.pc, "30 - Recursos/o que é?.md", "# x\n")
        r = self.cerebro(self.pc, "salvar", certo=False)
        self.assertIn("20 MB", r.stdout)
        la = self.no_github()
        self.assertNotIn("30 - Recursos/filme.bin", la)
        self.assertFalse([x for x in la if "?" in x])

    def test_sem_internet(self):
        self.cerebro(self.pc, "salvar")
        self.github.rename(self.t / "longe")
        self.nota(self.pc, "30 - Recursos/Depois.md", "# Depois\n")
        self.assertIn("Guardado nesta máquina", self.cerebro(self.pc, "salvar").stdout)
        (self.t / "longe").rename(self.github)
        self.cerebro(self.pc, "salvar")
        self.assertIn("30 - Recursos/Depois.md", self.no_github())

    def test_script_mudado_em_outra_maquina_avisa(self):
        self.cerebro(self.pc, "salvar")
        vps = self.outra()
        self.nota(vps, "sistema/fluxos/novo.md", "x\n")
        self.nota(vps, "30 - Recursos/N.md", "# N\n")
        self.assertNotIn("Vieram de outra", self.cerebro(vps, "salvar").stdout)
        saida = self.gancho(self.pc, "abrir", {}).stdout
        self.assertIn("mudanças nos scripts ou regras do cérebro: sistema/fluxos/novo.md. Se o dono", saida)
        self.assertNotIn("Vieram de outra", self.gancho(self.pc, "abrir", {}).stdout)

    def test_na_duvida_se_e_privado_nao_envia(self):
        def confere(resposta, url="https://github.com/fulana/x.git"):
            rodar("git", "remote", "set-url", "origin", url, cwd=self.pc)
            codigo = ("import sys, urllib.error as u; sys.path.insert(0, 'sistema'); import sincronia as s, contextlib\n"
                      f"def abre(*a, **k):\n    r = {resposta}\n    if isinstance(r, Exception): raise r\n    return contextlib.nullcontext()\n"
                      "s.urllib.request.urlopen = abre\ntry: s.conferir_privado(); print('ENVIA')\nexcept s.Falha as e: print('NAO', e)")
            return subprocess.run([sys.executable, "-B", "-c", codigo], cwd=self.pc, env={**os.environ, "PYTHONUTF8": "1"}, capture_output=True, text=True, encoding="utf-8").stdout
        erro = "u.HTTPError('x', {}, 'x', None, None)"
        self.assertIn("PÚBLICO", confere("None"))
        for ruim in (erro.format(429), erro.format(500), "u.URLError('sem rede')", "TimeoutError()"):
            self.assertIn("NAO não consegui confirmar", confere(ruim), ruim)
        self.assertIn("ENVIA", confere(erro.format(404)))
        self.assertIn("ENVIA", confere("TimeoutError()"))  # conferido há menos de uma hora
        self.assertIn("NAO só sei conferir", confere("None", "git@outro.com:fulana/x.git"))
        rodar("git", "config", "cerebro.privado", "sim", cwd=self.pc)
        self.assertIn("ENVIA", confere("None", "git@outro.com:fulana/x.git"))

    def test_duas_conversas_salvando_juntas(self):
        self.cerebro(self.pc, "salvar")
        for i in range(4):
            self.nota(self.pc, f"30 - Recursos/N{i}.md", f"# N{i}\n")
        ps = [subprocess.Popen([sys.executable, self.pc / "sistema/cerebro.py", "salvar", str(i)], cwd=self.pc, stdout=subprocess.DEVNULL) for i in range(4)]
        self.assertEqual([p.wait(60) for p in ps], [0] * 4)
        self.assertEqual(sum(x.startswith("30 - Recursos/N") for x in self.no_github()), 4)


class Autor(Base):
    """O commit sai no GitHub do dono. Aqui o GitHub é de mentira."""
    CONTA = {"type": "User", "login": "fulana", "id": 42, "name": "Fulana de Tal"}

    def descobrir(self, endereco, conta, usuario=""):
        for c in ("user.name", "user.email"):
            rodar("git", "config", "--unset", c, cwd=self.pc, certo=False)
        rodar("git", "remote", "set-url", "origin", endereco, cwd=self.pc)
        codigo = ("import sys; sys.path.insert(0, 'sistema'); import sincronia as s\n"
                  f"s.conta_github = lambda u: {{**{conta!r}, 'pedido': u}}\n"
                  f"try: print(s.autor({usuario!r}))\nexcept s.Falha as e: print('FALHA', e)")
        limpo = {**os.environ, "GIT_CONFIG_GLOBAL": str(self.t / "nada"), "PYTHONUTF8": "1"}
        return subprocess.run([sys.executable, "-B", "-c", codigo], cwd=self.pc, env=limpo, capture_output=True, text=True, encoding="utf-8").stdout.strip()

    def test_descobre_pelo_repositorio(self):
        esperado = "Fulana de Tal <42+fulana@users.noreply.github.com>"
        for endereco in ("https://github.com/fulana/segundo-cerebro.git", "git@github.com:fulana/segundo-cerebro.git"):
            self.assertEqual(self.descobrir(endereco, self.CONTA), esperado)
        self.assertIn("<42+fulana@", self.descobrir("https://outro.com/x.git", self.CONTA, "fulana"))
        self.assertTrue(self.descobrir("https://github.com/fulana/x", {**self.CONTA, "name": None}).startswith("fulana <"))

    def test_nunca_inventa(self):
        self.assertIn("FALHA", self.descobrir("https://github.com/empresa/x", {"type": "Organization", "login": "empresa", "id": 1}))
        self.assertIn("FALHA", self.descobrir("https://outro.com/x.git", {}))

    def test_autor_antigo_inventado_e_trocado(self):
        rodar("git", "config", "user.email", "segundo-cerebro@localhost", cwd=self.pc)
        self.cerebro(self.pc, "preparar", "--autor", "Fulana", "f@exemplo.com")
        self.cerebro(self.pc, "salvar")
        self.assertEqual(set(rodar("git", "log", "--format=%an <%ae>", "main", cwd=self.github).stdout.split("\n")) - {""}, {"Fulana <f@exemplo.com>"})


class Conversas(Base):
    CLAUDE = [
        {"type": "user", "timestamp": "2026-12-24T12:00:00Z", "message": {"role": "user", "content": "<system-reminder>x</system-reminder>quero um controle da TV"}},
        {"type": "assistant", "timestamp": "2026-12-24T12:00:05Z", "message": {"role": "assistant", "content": [
            {"type": "thinking", "thinking": "segredo do pensamento"}, {"type": "text", "text": "Vamos nessa."},
            {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}]}},
        {"type": "user", "timestamp": "2026-12-24T12:00:06Z", "message": {"role": "user", "content": [{"type": "tool_result", "content": f"achei {CHAVE} e ``` no texto"}]}},
        {"type": "user", "timestamp": "2026-12-24T12:01:00Z", "message": {"role": "user", "content": "segunda"}},
        {"type": "user", "timestamp": "2026-12-24T12:02:00Z", "message": {"role": "user", "content": "terceira"}},
    ]
    CODEX = [
        {"type": "response_item", "timestamp": "2026-12-24T13:00:00Z", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "oi codex"}]}},
        {"type": "response_item", "timestamp": "2026-12-24T13:00:02Z", "payload": {"type": "function_call", "name": "shell", "arguments": "{\"command\": \"ls\"}"}},
        {"type": "response_item", "timestamp": "2026-12-24T13:00:03Z", "payload": {"type": "function_call_output", "output": "arquivo.txt"}},
        {"type": "response_item", "timestamp": "2026-12-24T13:00:04Z", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "pronto"}]}},
    ]

    def conversa(self, linhas, nome, **k):
        f = self.t / f"{nome}.jsonl"
        f.write_text("\n".join(map(json.dumps, linhas)) + "\n{cortada", encoding="utf-8")
        return self.gancho(self.pc, "abrir", {"session_id": nome, "transcript_path": str(f)}, **k).stdout

    def test_guarda_inteira_sem_senha(self):
        self.conversa(self.CLAUDE, "claude-aaaa1111")
        self.conversa(self.CODEX, "codex-bbbb2222", codex=True)
        self.cerebro(self.pc, "salvar")
        textos = [p.read_text(encoding="utf-8") for p in (self.pc / "Conversas/completas").glob("*.md")]
        self.assertEqual(len(textos), 2)
        tudo = "\n".join(textos)
        for x in ("quero um controle da TV", "Vamos nessa.", "**Usou Bash**", "(removido)", "oi codex", "arquivo.txt", "pronto"):
            self.assertIn(x, tudo)
        for x in (CHAVE, "segredo do pensamento", "system-reminder"):
            self.assertNotIn(x, tudo)
        self.assertEqual(sum("completas/" in x and x.endswith(".md") for x in self.no_github()), 2)

    def test_formato_desconhecido_avisa(self):
        novo = [{"tipo_novo": "fala", "quem": "pessoa", "texto": "oi"}]
        self.conversa(novo, "claude-aaaa1111")
        self.assertNotIn("Não consegui ler", self.cerebro(self.pc, "salvar").stdout)  # só abriu, ninguém falou
        self.gancho(self.pc, "mensagem", {"session_id": "claude-aaaa1111"})
        self.assertNotIn("Não consegui ler", self.cerebro(self.pc, "salvar").stdout)  # acabou de falar: pode não ter gravado ainda
        s = self.pc / "sistema/.estado/sessoes/claude-aaaa1111.json"

        def ha(segundos, **k):
            d = {**json.loads(s.read_text(encoding="utf-8")), "falou": time.time() - segundos, "exportada": 0, **k}
            s.write_text(json.dumps(d), encoding="utf-8")
            return self.cerebro(self.pc, "salvar").stdout
        self.assertIn("Não consegui ler 1 conversa(s) recente(s) (Claude)", ha(600))
        self.assertNotIn("Não consegui ler", ha(5 * 86400))
        self.assertIn("Não consegui ler", ha(600, transcricao=str(self.t / "sumiu.jsonl")))
        self.conversa([self.CLAUDE[0], *self.CLAUDE[3:]], "claude-aaaa1111")  # os pedidos ele entende, as respostas não
        self.assertIn("Não consegui ler", ha(600))
        self.conversa(self.CLAUDE + self.CLAUDE, "claude-aaaa1111")
        self.assertNotIn("Não consegui ler", ha(600))

    def test_lista_de_paradas(self):
        self.conversa(self.CLAUDE, "claude-aaaa1111")
        self.cerebro(self.pc, "salvar")
        saida = self.cerebro(self.pc, "conversas").stdout
        self.assertIn("quero um controle da TV", saida)
        self.assertIn("sem resumo", saida)
        self.assertIn("claude --resume claude-aaaa1111", saida)
        self.assertIn("Parou sem salvar", self.gancho(self.pc, "abrir", {"session_id": "nova"}).stdout)
        self.assertIn("Conversa sem resumo", self.cerebro(self.pc, "situacao").stdout)
        inteira = next((self.pc / "Conversas/completas").glob("*.md")).name
        resumo = "---\ntipo: conversa\nresumo: r\nsituacao: {}\nfalta: testar o volume\ncompleta: Conversas/completas/" + inteira + "\n---\n\n# Controle da TV\n"
        self.nota(self.pc, "Conversas/2026-12-24 controle.md", resumo.format("parada"))
        self.cerebro(self.pc, "salvar")
        na_vps = self.cerebro(self.outra(), "conversas").stdout
        for x in ("Controle da TV", "parada", "falta: testar o volume", ", pc, Claude"):
            self.assertIn(x, na_vps)
        self.assertNotIn("--resume", na_vps)
        self.nota(self.pc, "Conversas/2026-12-24 controle.md", resumo.format("encerrada"))
        self.assertNotIn("Controle da TV", self.cerebro(self.pc, "conversas").stdout)
        self.assertIn("Controle da TV", self.cerebro(self.pc, "conversas", "--todas").stdout)


class Troca(Conversas):
    """O limite de uma IA acaba no meio, e a outra continua."""
    test_guarda_inteira_sem_senha = test_lista_de_paradas = test_formato_desconhecido_avisa = None
    PC2 = {"session_id": "claude-cccc3333"}

    def uso(self, i, segundo):
        return [{"type": "response_item", "timestamp": f"2026-12-24T13:00:{segundo:02}Z", "payload": x} for x in (
            {"type": "function_call", "name": "shell", "arguments": json.dumps({"command": f"passo {i}"})},
            {"type": "function_call_output", "output": f"saiu {i} " + "z" * 900})]

    def agora(self, linhas):
        t = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        return [{**l, "timestamp": t} for l in linhas]

    def cortada(self):
        """Um pedido só, comprido, com vários passos, e o corte antes da resposta."""
        pedido = {"type": "message", "role": "user", "content": [{"type": "input_text", "text": f"monta a lista de compras em três partes {CHAVE}"}]}
        linhas = self.agora([{"type": "response_item", "payload": pedido}, *(x for i in range(40) for x in self.uso(i, i))])
        self.conversa(linhas, "codex-bbbb2222", codex=True)
        self.nota(self.pc, "30 - Recursos/Lista.md", "# Lista\n")
        self.gancho(self.pc, "depois", {"session_id": "codex-bbbb2222", "tool_name": "apply_patch",
                                        "tool_input": {"command": "*** Begin Patch\n*** Add File: 30 - Recursos/Lista.md\n+# Lista\n*** End Patch"}}, codex=True)
        depois = time.time() + 1  # o programa grava a conversa de novo depois de cada passo
        os.utime(self.t / "codex-bbbb2222.jsonl", (depois, depois))

    def test_outra_ia_assume(self):
        self.cortada()
        f = self.t / "nova.jsonl"
        f.write_text("\n".join(map(json.dumps, self.agora(self.CLAUDE))), encoding="utf-8")
        saida = self.gancho(self.pc, "abrir", {**self.PC2, "transcript_path": str(f)}).stdout
        for x in ("## Parou sem salvar", "Codex, máquina pc, última atividade há", "lista de compras"):
            self.assertIn(x, saida)
        self.assertLess(len(saida), 9500)
        comando = next(l for l in saida.splitlines() if l.startswith("`python"))
        r = self.cerebro(self.pc, *shlex.split(comando.strip("`"))[2:]).stdout
        for x in ("monta a lista de compras", "- usou shell: command: passo 39", "o último programa mostrou", "30 - Recursos/Lista.md", "esta conversa continua aquela"):
            self.assertIn(x, r)
        for x in (CHAVE, "saiu 10"):
            self.assertNotIn(x, r)
        self.assertLess(len(r), 12_000)
        lista = self.cerebro(self.pc, "conversas").stdout
        self.assertNotIn("bbbb2222", lista)
        self.assertIn("lista de compras", lista)  # a nova herda o assunto
        self.assertNotIn("bbbb2222", self.gancho(self.pc, "abrir", {"session_id": "outra"}).stdout)
        self.assertIn("continuada", self.cerebro(self.pc, "conversas", "--todas").stdout)

    def test_andou_depois_do_resumo(self):
        fala = lambda x: {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": x}]}}
        self.conversa(self.agora([fala("quero organizar a horta do quintal")]), "codex-bbbb2222", codex=True)
        self.cerebro(self.pc, "salvar")
        inteira = next((self.pc / "Conversas/completas").glob("*.md")).name
        self.nota(self.pc, "Conversas/horta.md", f"---\nsituacao: parada\ncompleta: Conversas/completas/{inteira}\n---\n\n# Horta\n\nPlantar alface.\n")
        time.sleep(1.1)
        trilha = self.t / "codex-bbbb2222.jsonl"
        for texto, avisa in (("valeu, até mais", False), ("agora troca a alface por tomate, por favor", True)):
            with open(trilha, "a", encoding="utf-8") as f:
                f.write("\n" + json.dumps(self.agora([fala(texto)])[0]))
            time.sleep(0.05)
            self.assertEqual("## Parou sem salvar" in self.gancho(self.pc, "abrir", self.PC2).stdout, avisa, texto)
        r = self.cerebro(self.pc, "continuar").stdout
        for x in ("antigo: a conversa andou depois", "Plantar alface", "tomate"):
            self.assertIn(x, r)

    def test_duas_paradas_no_mesmo_minuto(self):
        def fala(quem, texto, s):
            corpo = [{"type": "tool_use", "name": "Bash", "input": {"command": "ls"}}] * 3 * (quem == "assistant") + [{"type": "text", "text": texto}]
            return {"type": quem, "timestamp": f"{hoje}T00:00:{s:02}Z", "message": {"role": quem, "content": corpo}}
        hoje = time.strftime("%Y-%m-%d", time.gmtime())
        for nome, s, fim in (("claude-zzzz1111", 10, "pronto"), ("claude-aaaa2222", 40, "You've hit your 5-hour limit"), ("claude-mmmm3333", 20, "pronto")):
            self.conversa([fala("user", f"trabalho {nome}", s), fala("assistant", fim, s + 1)], nome)
        saida = self.gancho(self.pc, "abrir", self.PC2).stdout
        self.assertIn("Assunto: \"trabalho claude-aaaa2222\"", saida)
        self.assertIn("O limite dela acabou no meio", saida)
        r = self.cerebro(self.pc, "continuar").stdout
        for x in ("Assunto: trabalho claude-aaaa2222", "Outras que pararam", "zzzz1111.md", "mmmm3333.md"):
            self.assertIn(x, r)

    def test_salvou_sem_resumo_nao_cobra(self):
        salvar = {"type": "response_item", "payload": {"type": "function_call", "name": "shell", "arguments": "{\"command\": \"python3 sistema/cerebro.py salvar planta\"}"}}
        fala = {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "guarda como regar a suculenta"}]}}
        linhas = self.agora([fala, salvar, salvar, salvar])
        self.conversa(linhas, "codex-bbbb2222", codex=True)
        self.assertNotIn("sem salvar", self.gancho(self.pc, "abrir", self.PC2).stdout)
        self.conversa([*linhas, *self.agora([fala])], "codex-bbbb2222", codex=True)
        self.assertIn("## Parou sem salvar", self.gancho(self.pc, "abrir", self.PC2).stdout)

    def test_nao_incomoda(self):
        self.conversa(self.agora(self.CODEX[:1]), "codex-bbbb2222", codex=True)  # só um oi
        self.assertNotIn("Parou sem salvar", self.gancho(self.pc, "abrir", self.PC2).stdout)
        self.cortada()
        for vindo in ("resume", "compact", "clear"):
            self.assertNotIn("## Parou sem salvar", self.gancho(self.pc, "abrir", {**self.PC2, "source": vindo}).stdout)

    def test_continua_em_outra_maquina(self):
        self.cortada()
        self.cerebro(self.pc, "salvar")
        self.assertIn("passo 39", self.cerebro(self.outra(), "continuar").stdout)


class Abertura(Base):
    def test_abrir_puxa_e_conta(self):
        self.cerebro(self.pc, "salvar")
        vps = self.outra()
        self.nota(vps, "AGORA.md", "# Agora\n\n- Regar a planta\n")
        self.cerebro(vps, "salvar")
        saida = self.gancho(self.pc, "abrir", {"source": "startup"}).stdout
        for x in ("Regar a planta", "Sobre mim", "# Mapa", "Máquina: pc", "Comando do cérebro"):
            self.assertIn(x, saida)
        self.assertLess(len(saida), 9500)

    def test_mapa_cheio_continua_curto(self):
        for i in range(400):
            self.nota(self.pc, f"30 - Recursos/Assunto {i}.md", f"---\nresumo: frase comprida sobre o assunto numero {i}\n---\n\n# Assunto {i}\n")
        t = time.time()
        saida = self.gancho(self.pc, "abrir", {}).stdout
        self.assertLess(time.time() - t, 12)
        self.assertLess(len(saida), 9500)
        self.assertIn("continua em `MAPA.md`", saida)

    def test_avisa_mudanca_de_outra_conversa(self):
        self.gancho(self.pc, "abrir", {})
        self.assertEqual(self.gancho(self.pc, "mensagem", {}).stdout, "")
        time.sleep(0.05)
        minha = self.nota(self.pc, "30 - Recursos/Minha.md", "# m\n")
        self.gancho(self.pc, "depois", {"tool_name": "Write", "tool_input": {"file_path": str(minha)}})
        self.nota(self.pc, "30 - Recursos/Alheia.md", "# a\n")
        saida = self.gancho(self.pc, "mensagem", {}).stdout
        self.assertIn("Alheia.md", saida)
        self.assertNotIn("Minha.md", saida)

    def test_busca(self):
        self.nota(self.pc, "30 - Recursos/Reunião.md", "---\nresumo: pauta da reunião de sexta\n---\n\n# Reunião\n")
        self.assertIn("Reunião.md", self.cerebro(self.pc, "buscar", "reuniões").stdout)
        self.assertIn("nada nas notas", self.cerebro(self.pc, "buscar", "xilofone").stdout)
        self.nota(self.pc, "20 - Áreas/Horta.md", "# Horta\n\nO manjericão quer sol.\n")
        self.assertIn("Horta.md", self.cerebro(self.pc, "buscar", "manjericão").stdout)
        fora = self.t / "fora.md"
        fora.write_text("fora", encoding="utf-8")
        self.assertNotEqual(self.cerebro(self.pc, "ler", str(fora), certo=False).returncode, 0)

    def test_arquivos_das_ias_em_dia(self):
        antes = {p: p.read_bytes() for c in (".claude", ".codex", ".agents") for p in (self.pc / c).rglob("*") if p.is_file()}
        self.cerebro(self.pc, "gerar")
        depois = {p: p.read_bytes() for c in (".claude", ".codex", ".agents") for p in (self.pc / c).rglob("*") if p.is_file()}
        self.assertEqual(antes, depois, "rode: cerebro gerar")
        self.assertLess(len((self.pc / "AGENTS.md").read_text(encoding="utf-8")), 5200)


@unittest.skipUnless(os.name == "nt", "só no Windows")
class Janela(Base):
    """O Codex aberto antes de instalar o Python e o Git: nenhum dos dois está no PATH."""
    def test_envio_da_noite_sem_janela(self):
        self.nota(self.pc, "30 - Recursos/Tarde.md", "# Tarde\n")
        r = subprocess.run([str(Path(sys.executable).with_name("pythonw.exe")), str(self.pc / "sistema/cerebro.py"), "noite"], cwd=self.t, creationflags=subprocess.DETACHED_PROCESS, timeout=60)
        self.assertEqual(r.returncode, 0)
        self.assertIn("30 - Recursos/Tarde.md", self.no_github())

    def test_sem_python_no_path(self):
        raiz = os.environ["SystemRoot"]
        env = {**os.environ, "PATH": f"{raiz}\\System32;{raiz}", "TEMP": str(self.t)}
        ganchos = json.loads((self.pc / ".codex/hooks.json").read_text(encoding="utf-8"))["hooks"]

        def roda(evento, dados):
            comando = ganchos[evento][0]["hooks"][0]["commandWindows"]
            return subprocess.run(f"cmd /d /c {comando}", cwd=self.pc, env=env, input=json.dumps({"session_id": "s1", "cwd": str(self.pc), **dados}),
                                  capture_output=True, text=True, encoding="utf-8")
        r = roda("SessionStart", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        for x in ("Sobre mim", "daemon restart"):
            self.assertIn(x, r.stdout)
        self.assertNotIn("Não sincronizei", r.stdout)
        minhas = {"tool_name": "Write", "tool_input": {"file_path": "Minhas/a.md"}}
        self.assertEqual(roda("PreToolUse", minhas).returncode, 2)
        self.assertEqual(roda("UserPromptSubmit", {}).returncode, 0)
        self.assertEqual(roda("PostToolUse", minhas).returncode, 0)


class Trava(Base):
    def ve(self, ferramenta, entrada, barra, codex=False, **k):
        r = self.gancho(self.pc, "antes", {"tool_name": ferramenta, "tool_input": entrada, **k}, certo=False, codex=codex)
        self.assertEqual(r.returncode, 2 if barra else 0, f"{ferramenta} {entrada}: {r.stderr}")

    def test_arquivos(self):
        R = self.pc
        for c, barra in ((R / "Minhas/ideia.md", 1), (R / "MAPA.md", 1), (R / "Conversas/completas/x.md", 1), (R / ".env", 1), (R / ".claude/agents/ajudante.md", 1),
                         (R / "30 - Recursos/ok.md", 0), (R / "Conversas/2026 x.md", 0), (R / ".env.example", 0)):
            self.ve("Write", {"file_path": str(c)}, barra)
        self.ve("Write", {"file_path": "Minhas/a.md"}, 1)
        self.ve("apply_patch", {"command": "*** Begin Patch\n*** Update File: AGORA.md\n@@\n*** Add File: Minhas/x.md\n+a\n*** End Patch"}, 1)
        self.ve("apply_patch", {"command": "*** Begin Patch\n*** Update File: AGORA.md\n@@\n*** End Patch"}, 0)
        self.ve("Read", {"file_path": "/x/.env"}, 1)
        self.ve("Read", {"file_path": "C:\\Users\\x\\.ssh\\id_ed25519"}, 1)

    def test_comandos(self):
        for cmd, barra in (("cat ~/.claude/.credentials.json", 1), ("cat .env", 1), ("type C:\\x\\.env", 1), ("gh auth token", 1), ("cat ~/.ssh/id_ed25519", 1),
                           ("rm -rf Minhas/", 1), ("echo x > Minhas/a.md", 1), ("Set-Content 'Minhas\\a.md' x", 1),
                           ("cat Minhas/a.md", 0), ("python3 sistema/cerebro.py buscar env", 0), ("ls", 0), ("cat .env.example", 0), ("ls Minhas/ > /tmp/x", 0)):
            for f in ("Bash", "PowerShell"):
                self.ve(f, {"command": cmd}, barra)

    def test_scripts_trancados(self):
        remendo = lambda c: {"command": f"*** Begin Patch\n*** Update File: {c}\n@@\n+x\n*** End Patch"}
        trancados = ["sistema/gancho.py", "sistema/provas/provas.py", ".codex/rules/cerebro.rules", ".claude/settings.json", "AGENTS.md", str(self.pc / "sistema/comum.py")]
        livres = ["AGORA.md", "sistema/.estado/tmp/r.md", "10 - Projetos/x/codigo/sistema/a.py"]
        comandos = ["echo x > sistema/gancho.py", "echo x >>sistema/py", "sed -i s/a/b/ sistema/gancho.py", "cp /tmp/x sistema/gancho.py", "rm -f ./sistema/py", "tee AGENTS.md < x",
                    "mv x .codex/hooks.json", "Set-Content -Path sistema\\gancho.py x", f"echo x > '{self.pc.as_posix()}/sistema/gancho.py'", "apply_patch <<'EOF'\n" + remendo("sistema/gancho.py")["command"] + "\nEOF"]
        for c in trancados:
            self.ve("apply_patch", remendo(c), 1, codex=True)
        for c in livres:
            self.ve("apply_patch", remendo(c), 0, codex=True)
        self.ve("Write", {"file_path": "sistema/gancho.py"}, 0)  # no Claude, a própria ferramenta pede ok
        for ia in (True, False):
            for cmd in comandos:
                self.ve("Bash", {"command": cmd}, 1, codex=ia)
        for cmd in ("cat sistema/gancho.py", "cp sistema/gancho.py /tmp/x", "python3 sistema/cerebro.py gerar", "python3 sistema/cerebro.py salvar nota 2>/dev/null", "ls sistema/ > /tmp/x",
                    "sed -n 1,5p sistema/gancho.py", "echo x > sistema/.estado/tmp/r.md", "python3 sistema/cerebro.py liberar"):
            self.ve("Bash", {"command": cmd}, 0, codex=True)
        for cmd in ("ls; python3 sistema/cerebro.py liberar", "python3 ./sistema/cerebro.py liberar", "touch sistema/.estado/liberado.txt"):
            self.ve("Bash", {"command": cmd}, 1, codex=True)
        self.cerebro(self.pc, "liberar")
        self.ve("apply_patch", remendo("sistema/gancho.py"), 0, codex=True)
        self.ve("Bash", {"command": comandos[0]}, 0, codex=True)
        velho = time.time() - 1000
        os.utime(self.pc / "sistema/.estado/liberado.txt", (velho, velho))
        self.ve("apply_patch", remendo("sistema/gancho.py"), 1, codex=True)

    def test_sites(self):
        p = {"agent_id": "a1", "agent_type": "pesquisador"}
        self.ve("WebFetch", {"url": "https://exemplo.com"}, 1)
        self.ve("WebFetch", {"url": "http://192.168.0.1/"}, 1, **p)
        self.ve("WebFetch", {"url": "http://minha-vps/"}, 1, **p)
        for _ in range(8):
            self.ve("WebFetch", {"url": "https://exemplo.com"}, 0, **p)
        self.ve("WebFetch", {"url": "https://exemplo.com"}, 1, **p)
        for _ in range(5):
            self.ve("WebSearch", {"query": "x"}, 0, **p)
        self.ve("WebSearch", {"query": "x"}, 1, **p)

    def test_grande_e_entrada_quebrada(self):
        g = self.nota(self.pc, "30 - Recursos/g.txt", "x" * 70_000)
        self.ve("Read", {"file_path": str(g)}, 1)
        self.ve("Read", {"file_path": str(g), "limit": 50}, 0)
        self.ve("Read", {"file_path": str(g)}, 0, agent_id="a", agent_type="ajudante")
        self.assertEqual(rodar(sys.executable, self.pc / "sistema/gancho.py", "antes", cwd=self.pc, entrada="{", certo=False).returncode, 2)
        self.assertEqual(rodar(sys.executable, self.pc / "sistema/gancho.py", "mensagem", cwd=self.pc, entrada="{", certo=False).returncode, 0)


class Filtro(unittest.TestCase):
    """Todas as senhas daqui são inventadas."""
    V = "a1B2c3D4e5F6g7H8i9J0"

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ORIGEM / "sistema"))
        import comum
        cls.c = comum

    def test_barra(self):
        v = self.V
        em_tudo = [f"{n}={v}" for n in ("DB_PASSWORD", "AWS_SECRET_ACCESS_KEY", "SERVICE_API_KEY", "SECRET_KEY", "SECRET_KEY_BASE", "PGPASSWORD", "MYSQL_PWD", "API_TOKEN_PROD", "SENHA_BANCO_SENHA")]
        em_tudo += [f"export DB_PASSWORD={v}", f"  POSTGRES_PASSWORD: {v}", f"      - DB_PASSWORD={v}", f'SECRET_KEY = "{v}"', f"clientSecret: '{v}'", f"sk_live_{v}", f"rk_test_{v}", f"whsec_{v}{v}",
                    f"Authorization: Bearer {v}", f'-H "authorization: bearer {v}"', f"Authorization: Basic {v}==", f"redis://:{v}@host:6379", f"https://hooks.slack.com/services/T0/B0/{v}", CHAVE]
        so_nota = [f"a senha: {v}", f"**Senha:** {v}", f"**Senha:** `{v}`", f'"dbPassword": "{v}"', '{\\"password\\": \\"' + v + '\\"}', f"access_token={v}", f"api key: {v}", f"minhaSenha: {v}"]
        for t in em_tudo + so_nota:
            for texto in (t, f"antes\n{t}\ndepois"):
                self.assertTrue(self.c.tem_senha(texto), t)
                self.assertNotIn(v, self.c.sem_senha(texto), t)
                self.assertFalse(self.c.tem_senha(self.c.sem_senha(texto)), t)  # senão a conversa limpa nunca subiria
        for t in em_tudo:
            self.assertTrue(self.c.tem_senha(f"antes\n{t}\ndepois", nota=False), t)

    def test_nao_atrapalha(self):
        em_tudo = ["DB_PASSWORD=${DB_PASSWORD}", "DB_PASSWORD=<sua senha>", "API_TOKEN=changeme", "API_KEY=your_api_key_here", "Resenha: otimolivro", "ela desenha: retratos", "max_tokens: 100000",
                   "Authorization: Bearer $TOKEN", "Bearer authentication-scheme", "PASSWORD_MIN_LENGTH=100000", "SENHA=********\nDepois disso", "http://localhost:8080/x", "PWD=/home/pessoa/pasta"]
        so_codigo = ["access_token = resposta.json()", "token = pegar_token", "  API_TOKEN: string;", "  API_TOKEN: SecretStr", "API_TOKEN=API_TOKEN,", "DB_PASSWORD: z.string()", "password: senhaDigitada", "const token = req.headers.x"]
        for t in em_tudo:
            self.assertFalse(self.c.tem_senha(t), t)
        for t in em_tudo + so_codigo:
            self.assertFalse(self.c.tem_senha(t, nota=False), t)

    def test_texto_enorme_nao_trava(self):
        for t in ("a" * 2_000_000, "token-" * 300_000, "A_" * 1_000_000, "x: " * 700_000, "Bearer " * 300_000, "\n" * 2_000_000, "password" + " " * 1_000_000):
            comeco = time.time()
            self.c.sem_senha(t)
            self.c.tem_senha(t, nota=False)
            self.assertLess(time.time() - comeco, 8, t[:10])


class Modelo(Base):
    def test_copia_limpa_funciona_do_zero(self):
        self.nota(self.pc, "SOBRE-MIM.md", f"# Sobre mim\n\n- **Nome:** {DONA}\n")
        self.nota(self.pc, "10 - Projetos/horta/horta.md", f"# Horta da {DONA}\n")
        self.nota(self.pc, "90 - Modelos/Meu.md", f"da {DONA}\n")
        self.nota(self.pc, "Conversas/completas/2026 x.md", "segredo\n")
        novo = self.t / "novo" / "segundo-cerebro"
        for c in (".obsidian", "README.md"):  # as provas não copiam estes para a pasta de teste
            (shutil.copytree if (ORIGEM / c).is_dir() else shutil.copy)(ORIGEM / c, self.pc / c)
        self.cerebro(self.pc, "modelo", novo)
        tudo = {p.relative_to(novo).as_posix(): p.read_bytes() for p in novo.rglob("*") if p.is_file()}
        self.assertFalse([c for c, t in tudo.items() if DONA.encode() in t or "horta" in c or "2026 x" in c or ".estado" in c])
        self.assertIn(b"MIT License", tudo["LICENSE"])
        self.assertRegex(tudo["sistema/VERSAO"].decode().strip(), r"^\d+\.\d+\.\d+$")
        self.assertNotEqual(self.cerebro(self.pc, "modelo", novo, certo=False).returncode, 0)
        rodar("git", "init", "-q", "--bare", "-b", "main", self.t / "dela.git", cwd=self.t)
        self.cerebro(novo, "preparar", "--nome", "dela", "--autor", "Prova", "prova@exemplo.com")
        rodar("git", "remote", "add", "origin", self.t / "dela.git", cwd=novo)
        saida = self.gancho(novo, "abrir", {}).stdout
        for x in ("Ainda vazio", "Falta me conhecer", "# Mapa"):
            self.assertIn(x, saida)
        self.assertIn("enviado ao GitHub", self.cerebro(novo, "salvar", "primeiro uso").stdout)

    def test_nome_do_dono_no_sistema_avisa(self):
        self.nota(self.pc, "SOBRE-MIM.md", f"- **Nome:** {DONA}\n")
        self.nota(self.pc, "README.md", f"da {DONA}\n")
        (self.pc / ".obsidian").mkdir()
        self.assertIn("README.md", self.cerebro(self.pc, "modelo", self.t / "n2", certo=False).stderr)


class Apoio(Base):
    def test_word_e_excel(self):
        w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        d = self.t / "a.docx"
        with zipfile.ZipFile(d, "w") as z:
            z.writestr("word/document.xml", f'<w:document xmlns:w="{w}"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Contrato</w:t></w:r></w:p>'
                       '<w:p><w:r><w:t>Prazo de 30 dias</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>A</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>B</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>')
        s, r = "http://schemas.openxmlformats.org/spreadsheetml/2006/main", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
        x = self.t / "b.xlsx"
        with zipfile.ZipFile(x, "w") as z:
            z.writestr("xl/workbook.xml", f'<workbook xmlns="{s}" xmlns:r="{r}"><sheets><sheet name="Gastos" sheetId="1" r:id="rId1"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
            z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{s}"><si><t>mercado</t></si></sst>')
            z.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{s}"><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>12.5</v></c></row></sheetData></worksheet>')
        for a, esperado in ((d, ["## Contrato", "Prazo de 30 dias", "A | B"]), (x, ["=== aba Gastos", "A1=mercado | B1=12.5"])):
            self.cerebro(self.pc, "extrair", a)
            texto = (self.pc / f"sistema/.estado/tmp/{a.name}.txt").read_text(encoding="utf-8")
            for e in esperado:
                self.assertIn(e, texto)
        ruim = self.t / "c.docx"
        ruim.write_bytes(b"nada")
        self.assertIn("estragado", self.cerebro(self.pc, "extrair", ruim, certo=False).stderr)

    def test_estudo_e_fontes(self):
        self.assertIn("nada para revisar", self.cerebro(self.pc, "estudo", "hoje").stdout)
        self.cerebro(self.pc, "estudo", "pergunta", "sql", "o que é join?", "juntar tabelas")
        self.assertIn("volta em", self.cerebro(self.pc, "estudo", "nota", "sql", "1", "certo").stdout)
        b = self.nota(self.pc, "30 - Recursos/B.md", "## O que se sabe\n- ponto. [Site, 2026](https://exemplo.com/a)\n")
        self.cerebro(self.pc, "fontes", b, "--sem-rede")
        n = self.nota(self.pc, "30 - Recursos/F.md", "## O que se sabe\n- sem link\n")
        self.assertIn("sem fonte", self.cerebro(self.pc, "fontes", n, "--sem-rede", certo=False).stdout)


if __name__ == "__main__":
    unittest.main(verbosity=1)

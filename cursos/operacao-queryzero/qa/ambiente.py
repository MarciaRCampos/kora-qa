"""Ambiente comum dos testes da Operação QueryZero (edição grátis e Avançado).

O jogo vem da variável KORA_JOGO (caminho do arquivo do site, por exemplo
../queryzero/dist/operacao-queryzero.html; relativo à pasta de onde se roda).
A edição (gratis ou avancado) é lida do próprio arquivo (window.QZ_EDICAO), ou de KORA_EDICAO.

Ninguém precisa abrir servidor à mão: este módulo sobe um servidor local (porta livre, com CORS) que serve
  /site-sim.html          a cópia da página /jogar/<slug> do site (iframe blob: com o sandbox do site)
  /<arquivo do jogo>      o jogo de KORA_JOGO
  /videos/...             os vídeos (KORA_VIDEOS, ou <repositório>/videos)
  /aulas/...              as vozes das aulas guiadas (KORA_AULAS, ou <repositório>/audio/aulas)
O <repositório> é a pasta acima de dist/, quando o jogo está em dist/.

Saída (capturas, JSON): KORA_SAIDA, ou qa/saida/ (fora do git).
"""
import functools, http.server, os, re, sys, threading
from pathlib import Path

QA = Path(__file__).resolve().parent
if str(QA) not in sys.path:
    sys.path.insert(0, str(QA))

NOMES = {"gratis": "operacao-queryzero.html", "avancado": "operacao-queryzero-avancado.html"}


def _jogo():
    v = os.environ.get("KORA_JOGO")
    if not v:
        sys.exit("Defina KORA_JOGO com o caminho do arquivo do jogo. Ex.: KORA_JOGO=../queryzero/dist/operacao-queryzero.html")
    p = Path(v).expanduser().resolve()
    if p.is_dir():
        achados = [p / n for n in NOMES.values() if (p / n).is_file()]
        p = achados[0] if len(achados) == 1 else p / "index.html"
    if not p.is_file():
        sys.exit(f"Jogo não encontrado em KORA_JOGO: {p}")
    return p


JOGO = _jogo()
PASTA = JOGO.parent
REPO = PASTA.parent if PASTA.name == "dist" else PASTA
VIDEOS = Path(os.environ.get("KORA_VIDEOS") or REPO / "videos").resolve()
AULAS = Path(os.environ.get("KORA_AULAS") or REPO / "audio" / "aulas").resolve()


def _edicao():
    v = os.environ.get("KORA_EDICAO")
    if v:
        return v
    m = re.search(r'window\.QZ_EDICAO\s*=\s*"(\w+)"', JOGO.read_text(encoding="utf-8"))
    return m.group(1) if m else "gratis"


ED = _edicao()
SAIDA = Path(os.environ.get("KORA_SAIDA") or QA / "saida").resolve()
CAPTURAS = SAIDA / "capturas"
CAPTURAS.mkdir(parents=True, exist_ok=True)


class _Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split("?", 1)[0].split("#", 1)[0]
        if p == "/site-sim.html":
            return str(QA / "site-sim.html")
        if p in ("/" + JOGO.name, "/" + NOMES.get(ED, JOGO.name)):
            return str(JOGO)
        if p.startswith("/videos/"):
            return str(VIDEOS / p[len("/videos/"):])
        if p.startswith("/aulas/"):
            return str(AULAS / p[len("/aulas/"):])
        return str(QA / "_nada_")  # qualquer outro endereço: 404

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *a):
        pass


_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=str(QA)))
threading.Thread(target=_srv.serve_forever, daemon=True).start()
RAIZ = f"http://127.0.0.1:{_srv.server_address[1]}/"


def captura(nome):
    return str(CAPTURAS / nome)

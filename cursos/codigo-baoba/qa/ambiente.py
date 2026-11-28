"""Ambiente comum dos testes do Código Baobá.

O jogo vem da variável KORA_JOGO (caminho do index.html ou da pasta dele; relativo à pasta de onde se roda).
Os testes não dependem da pasta atual nem de servidores abertos à mão: este módulo sobe um servidor local
(porta livre, com CORS) que serve a pasta do jogo (index.html, audio/, videos/, pyodide/...) e, em /_qa/,
as cópias da página do site que os testes geram.

Saída (capturas, JSON, páginas geradas): KORA_SAIDA, ou qa/saida/ (fora do git).
"""
import functools, http.server, os, sys, threading
from pathlib import Path

QA = Path(__file__).resolve().parent
if str(QA) not in sys.path:
    sys.path.insert(0, str(QA))


def _jogo():
    v = os.environ.get('KORA_JOGO')
    if not v:
        sys.exit('Defina KORA_JOGO com o caminho do index.html do Código Baobá. Ex.: KORA_JOGO=../codigo-baoba/index.html')
    p = Path(v).expanduser().resolve()
    if p.is_dir():
        p = p / 'index.html'
    if not p.is_file():
        sys.exit(f'Jogo não encontrado em KORA_JOGO: {p}')
    return p


JOGO = _jogo()
PASTA = JOGO.parent
AUDIO = PASTA / 'audio'
DADOS = QA / 'dados'
SAIDA = Path(os.environ.get('KORA_SAIDA') or QA / 'saida').resolve()
CAPTURAS = SAIDA / 'capturas'
PAGINAS = SAIDA / 'paginas'
for _d in (CAPTURAS, PAGINAS):
    _d.mkdir(parents=True, exist_ok=True)


def html():
    return JOGO.read_text(encoding='utf-8')


class _Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if path.split('?', 1)[0].startswith('/_qa/'):
            return str(PAGINAS / path.split('?', 1)[0][len('/_qa/'):])
        return super().translate_path(path)

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass


_srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Handler, directory=str(PASTA)))
threading.Thread(target=_srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{_srv.server_address[1]}/'
URL = BASE + JOGO.name


def pagina(nome, conteudo):
    """Grava uma cópia da página do site em SAIDA/paginas e devolve o endereço dela no servidor."""
    (PAGINAS / nome).write_text(conteudo, encoding='utf-8')
    return BASE + '_qa/' + nome


def captura(nome):
    return str(CAPTURAS / nome)

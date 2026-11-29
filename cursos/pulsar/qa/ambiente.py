"""Ambiente comum dos testes do Pulsar: Primeiro Prompt.

O jogo vem da variável KORA_JOGO (caminho do HTML do jogo; relativo à pasta de onde se roda).
As vozes e vídeos da versão "em pasta" vêm de KORA_ARQUIVOS (pasta com audio/ e videos/, como em
site/jogos/pulsar/); sem ela, usa a pasta do jogo.
Ninguém abre servidor à mão: este módulo sobe um servidor local (porta livre, com CORS) que serve a pasta
do jogo, os arquivos em /_arq/ e, em /_qa/, as cópias da página do site que os testes geram.

Saída (capturas, páginas geradas): KORA_SAIDA, ou qa/saida/ (fora do git).
"""
import functools, http.server, json, os, sys, threading
from pathlib import Path

QA = Path(__file__).resolve().parent
if str(QA) not in sys.path:
    sys.path.insert(0, str(QA))


def _jogo():
    v = os.environ.get('KORA_JOGO')
    if not v:
        sys.exit('Defina KORA_JOGO com o caminho do HTML do Pulsar. Ex.: KORA_JOGO=../pulsar_site/pulsar-pasta.html')
    p = Path(v).expanduser().resolve()
    if p.is_dir():
        p = p / 'index.html'
    if not p.is_file():
        sys.exit(f'Jogo não encontrado em KORA_JOGO: {p}')
    return p


JOGO = _jogo()
PASTA = JOGO.parent
ARQUIVOS = Path(os.environ.get('KORA_ARQUIVOS') or PASTA).expanduser().resolve()
SAIDA = Path(os.environ.get('KORA_SAIDA') or QA / 'saida').resolve()
CAPTURAS = SAIDA / 'capturas'
PAGINAS = SAIDA / 'paginas'
for _d in (CAPTURAS, PAGINAS):
    _d.mkdir(parents=True, exist_ok=True)


class _Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split('?', 1)[0]
        if p.startswith('/_qa/'):
            return str(PAGINAS / p[len('/_qa/'):])
        if p.startswith('/_arq/'):
            return str(ARQUIVOS / p[len('/_arq/'):])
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
ARQ_URL = BASE + '_arq/'


def site(nome='Ana Souza Lima', completo=True):
    """O objeto que o site injeta no jogo, já com o endereço das vozes e vídeos."""
    return 'window.__MESTRES_GRIOTS__=' + json.dumps({'completo': completo, 'nome': nome, 'arquivosBase': ARQ_URL}) + ';'


def pagina(nome, conteudo):
    """Grava uma cópia da página do site em SAIDA/paginas e devolve o endereço dela no servidor."""
    (PAGINAS / nome).write_text(conteudo, encoding='utf-8')
    return BASE + '_qa/' + nome


def pagina_site(nome='site_jogar.html', aluno='Ana Souza Lima'):
    """Cópia da página /jogar do site: iframe com sandbox, endereço blob, objeto do site e shim de progresso."""
    shim = ('<script>' + site(aluno) + '(function(){var s={};var api={getItem:k=>k in s?s[k]:null,setItem:(k,v)=>{s[k]=String(v)},'
            'removeItem:k=>{delete s[k]},clear:()=>{s={}},key:i=>Object.keys(s)[i]||null};Object.defineProperty(api,"length",'
            '{get:()=>Object.keys(s).length});Object.defineProperty(window,"localStorage",{configurable:true,get:()=>api});})();<\\/script>')
    html = ('<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0">'
            '<iframe id="f" style="width:100vw;height:100vh;border:0" sandbox="allow-scripts allow-forms allow-popups allow-modals '
            'allow-downloads allow-popups-to-escape-sandbox allow-top-navigation-by-user-activation"></iframe><script>'
            f"fetch({json.dumps(URL)}).then(r=>r.text()).then(h=>{{const shim='{shim}';"
            "const m=h.match(/<head[^>]*>/i);const i=h.search(/<head[^>]*>/i)+m[0].length;h=h.slice(0,i)+shim+h.slice(i);"
            "document.getElementById('f').src=URL.createObjectURL(new Blob([h],{type:'text/html'}));});</script></body></html>")
    return pagina(nome, html)


def captura(nome):
    return str(CAPTURAS / nome)

#!/usr/bin/env python3
"""Certificado nos 4 níveis, pior caso (nome longo, 5 competências, 3 projetos), medido em 1080 × 1350 e mostrado nos 4 tamanhos."""
from playwright.sync_api import sync_playwright
import ambiente as A   # jogo (KORA_JOGO), servidor local e pasta de saída
falhas=[]
MED="""(niv)=>{ const d=dadosCert(niv); d.nome='Maria Aparecida dos Santos Oliveira'; d.projetos=[{titulo:'Calculadora de Frete Baobá',github:'github.com/maria-oliveira/calculadora-frete'},{titulo:'Analisador de Vendas',github:'github.com/maria-oliveira/analisador-vendas'},{titulo:'Estoque da Cantina',github:'github.com/maria-oliveira/estoque-cantina'}];
  const el=gerarCertificado(d); el.style.cssText='position:fixed;left:0;top:0;width:1080px;--s:1'; document.body.appendChild(el);
  const r=s=>el.querySelector(s).getBoundingClientRect(); const fr=r('.frame'), ro=r('.rodape'), lv=r('.livre'), qr=r('.qr'), ass=r('.ass'), nm=r('.nome');
  const out={rodape_livre:lv.top-ro.bottom, qr_dentro: qr.right<=fr.right-12&&qr.bottom<=fr.bottom-12, nome_cabe: nm.width<=1080-2*34, ass_livre: lv.top-ass.bottom};
  el.remove(); return out; }"""
with sync_playwright() as p:
  b=p.chromium.launch()
  pg=b.new_page(viewport={'width':1366,'height':768}); pg.goto(A.URL); pg.wait_for_timeout(1500)
  pg.evaluate("document.fonts.ready")
  for niv in ['basico','intermediario','avancado','portfolio']:
    m=pg.evaluate(MED, niv); print(niv, m)
    if m['rodape_livre']<4 or m['ass_livre']<4: falhas.append(f'{niv}: rodapé encosta em "Curso livre" ({m})')
    if not m['qr_dentro']: falhas.append(f'{niv}: QR fora da moldura')
    if not m['nome_cabe']: falhas.append(f'{niv}: nome longo sai da moldura')
  # mostrado nos 4 tamanhos
  for w,h in [(1366,768),(390,844),(844,390),(740,360)]:
    q=b.new_page(viewport={'width':w,'height':h}); q.goto(A.URL); q.wait_for_timeout(1200)
    q.evaluate("localStorage.setItem(ABERTURA_CHAVE,'1')"); q.reload(); q.wait_for_timeout(900)
    q.evaluate("S.iniciado=true; for(let i=0;i<=14;i++) S.feitos[i]=true; S.port.feitos=['frete','vendas','estoque']; S.nomeCert='Maria Aparecida dos Santos Oliveira'; salvar(); abrirCertificado()"); q.wait_for_timeout(2500)
    if q.evaluate("document.documentElement.scrollWidth>innerWidth+1"): falhas.append(f'{w}x{h}: rolagem lateral no certificado')
    cw=q.evaluate("(()=>{const c=document.querySelector('#certBox .kc.cert'); return c?c.getBoundingClientRect().width:0})()")
    if not cw or cw>w: falhas.append(f'{w}x{h}: certificado não cabe ({cw})')
    # curso gratuito (30/11/2026): curso completo + 3 projetos = Portfólio completo, sem pagamento nem botão de emissão
    st=q.evaluate("({niv:certNiv, porNivel:nivelCert(), bport:!!document.querySelector('#bPort'), txt:document.querySelector('#telas').innerText})")
    if st['niv']!='portfolio' or st['porNivel']!='portfolio': falhas.append(f'{w}x{h}: com 3 projetos o nível é {st["niv"]}, não portfolio')
    if st['bport']: falhas.append(f'{w}x{h}: botão de emissão do portfólio ainda aparece')
    for proibido in ['R$','9,90','emissão','Emita no site','pagamento']:
      if proibido in st['txt']: falhas.append(f'{w}x{h}: texto de cobrança na tela do certificado ({proibido!r})')
    if w==390:
      dois=q.evaluate("S.port.feitos=['frete','vendas']; nivelCert()"); q.evaluate("S.port.feitos=['frete','vendas','estoque']")
      if dois!='avancado': falhas.append(f'com 2 projetos o nível é {dois}, não avancado')
    q.screenshot(path=A.captura(f'cert_{w}x{h}.png')); q.close()
  b.close()
print('\n'.join(falhas) or 'tudo certo')

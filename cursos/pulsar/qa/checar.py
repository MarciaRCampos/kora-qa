# Cópia de checar.py (testes próprios do Pulsar), com caminhos relativos e o jogo lido de KORA_JOGO.
#!/usr/bin/env python3
"""Verificador do Pulsar: Primeiro Prompt (adaptado de qa/checar.py do Missão Commit).
Uso: python3 checar.py URL_ou_caminho  -> sai com 1 se houver ERRO."""
import asyncio, re, sys, unicodedata, json
from difflib import SequenceMatcher
from playwright.async_api import async_playwright
from ambiente import URL, ARQ_URL, captura, site, pagina_site  # caminhos e servidor locais (ver ambiente.py)

ERROS, AVISOS = [], []
def erro(c,m): ERROS.append(f"[{c}] {m}")
def aviso(c,m): AVISOS.append(f"[{c}] {m}")
def norm(t):
    t=unicodedata.normalize('NFKD',re.sub(r'<[^>]+>',' ',str(t or '')).lower())
    t=''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9 ]',' ',re.sub(r'\s+',' ',t)).strip()
LER="""()=>{const d=window.__pulsar.dados();return JSON.parse(JSON.stringify({CH:d.CH,IV:d.IV,IVS:d.IVS,TESTS:d.TESTS,PROJ_CH:d.PROJ_CH,BASE:d.BASE,HORAS:d.CERT_HORAS,tela:document.body.innerText},(k,v)=>v instanceof RegExp?String(v):v));}"""
# termos que precisam de definição (cartão) antes do primeiro uso, por caminho de projeto
TERMOS={'prompt':r'\bprompt','alucinacao':r'alucinac','lgpd':r'\blgpd\b','chatbot':r'chatbot','briefing':r'briefing',
 'janela de contexto':r'janela de contexto','vies':r'\bvies\b','caso de teste':r'casos? de teste','saida estruturada':r'saida estruturada',
 'autorrevisao':r'autorrevis','rastreabilidade':r'rastreabil','fonte unica':r'fonte unica','texto alternativo':r'texto alternativo',
 'maquiagem verde':r'maquiagem verde|greenwashing','etarismo':r'etarism','contaminacao cruzada':r'contaminacao cruzada','ia generativa':r'ia generativa','temperatura':r'temperatura','token':r'\btokens?\b','json':r'\bjson\b','api':r'\bapi\b'}
def textos_step(s):
    out=[]
    for k in ('text','q','body','goal','title','intro','msg','why','teaser'):
        if s.get(k): out.append(str(s[k]))
    for o in s.get('opts') or []:
        out.append(o if isinstance(o,str) else str(o.get('txt','')))
        if isinstance(o,dict) and o.get('reply'): out.append(str(o['reply'][1]))
    for L in s.get('lines') or []: out.append(str(L[0])+' '+str(L[2]))
    for c in s.get('cases') or []: out.append(c['msg']+' '+' '.join(c['opts'])+' '+c['why'])
    if isinstance(s.get('a'),str): out.append(s['a'])
    if isinstance(s.get('b'),str): out.append(s['b'])
    return norm(' '.join(out))
def define(s,termo):
    if s.get('t')!='card': return False
    b=norm(s.get('body',''))+' '+norm(s.get('k',''))
    raw=str(s.get('body',''))
    bolds=[norm(x) for x in re.findall(r'<b>(.*?)</b>',raw)]
    return any(re.search(TERMOS[termo],x) for x in bolds) or (re.search(TERMOS[termo],norm(s.get('k',''))) is not None)
def checar(d):
    CH=d['CH']; P=d['PROJ_CH']
    # 1. respostas válidas e repetição prova x atividades do capítulo
    for c in CH:
        if not c: continue
        qz=c.get('quiz') or []
        if c['id']!=0 and len(qz)<2: erro('estrutura',f"cap {c['id']} ({c['t']}): prova rápida com {len(qz)} perguntas")
        perg=[]
        for q in qz:
            if not isinstance(q[2],int) or q[2]>=len(q[1]): erro('resposta',f"cap {c['id']}: prova sem resposta válida — {q[0][:60]}")
            if len(q[1])<2: erro('resposta',f"cap {c['id']}: prova com menos de 2 opções")
            if len(set(norm(o) for o in q[1]))<len(q[1]): erro('resposta',f"cap {c['id']}: opções repetidas — {q[0][:50]}")
            perg.append(('prova',q[0],q[1][q[2]]))
        ativ=[]
        for s in c['steps']:
            if s['t']=='choice': ativ.append(('escolha',s.get('q',''),None))
            if s['t'] in ('boss',):
                for k in s['cases']:
                    if not (0<=k['ok']<len(k['opts'])): erro('resposta',f"cap {c['id']}: chefe sem resposta válida — {k['msg'][:50]}")
                    ativ.append(('chefe',k['msg'],k['opts'][k['ok']]))
            if s['t']=='spot':
                if not any(L[1] for L in s['lines']): erro('resposta',f"cap {c['id']}: revisão sem frase errada")
            if s['t']=='interview':
                for q in d['IVS'].get(s.get('iv')) or d['IV']:
                    ativ.append(('entrevista',q[1],q[2][q[3]]))
            if s['t']=='tests':
                for t in d['TESTS']: ativ.append(('teste',t['msg'],t['opts'][t['ok']]))
        for o1,q1,a1 in perg:
            for o2,q2,a2 in ativ:
                sim=SequenceMatcher(None,norm(q1),norm(q2)).ratio()
                same=a1 and a2 and SequenceMatcher(None,norm(a1),norm(a2)).ratio()>0.8
                if sim>0.7 or same: erro('repetida',f"cap {c['id']} ({c['t']}): prova e {o2} repetem pergunta/resposta (sem={sim:.2f}, resp={bool(same)}) — {q1[:60]}")
        # 2. estrutura: resumo antes do fim
        if c['id']!=0:
            ks=[(s['t'],s.get('k')) for s in c['steps']]
            if ('card','O que você aprendeu') not in ks: erro('estrutura',f"cap {c['id']}: sem cartão de resumo")
            if c['steps'][-1]['t']!='end': erro('estrutura',f"cap {c['id']}: último passo não é 'end'")
    # repetição de perguntas entre capítulos (aviso)
    todas=[(c['id'],q[0]) for c in CH if c for q in (c.get('quiz') or [])]
    for i in range(len(todas)):
        for j in range(i+1,len(todas)):
            if todas[i][0]!=todas[j][0] and SequenceMatcher(None,norm(todas[i][1]),norm(todas[j][1])).ratio()>0.85:
                aviso('repetida',f"caps {todas[i][0]} e {todas[j][0]}: pergunta quase igual — {todas[i][1][:60]}")
    ids=[c['id'] for c in CH if c]
    if len(ids)!=len(set(ids)): erro('estrutura','id de capítulo repetido')
    # 3. termo usado antes de definido, em cada caminho (projeto feito primeiro)
    base_cards=[{'t':'card','k':b[0],'body':b[1]} for b in d['BASE']]
    for p,lista in P.items():
        cam=[0]+lista
        definidos=set(); vistos={}
        for cid in cam:
            c=CH[cid]
            # prova rápida: quem faz a prova já sabe — não conta como uso
            flat=[]
            for s in c['steps']:
                flat+= base_cards if (s['t']=='base' and p!='padaria') else [s]
            for n,st in enumerate(flat):
                    # definição logo no passo seguinte conta como explicada na primeira vez
                    if n+1<len(flat):
                        for termo in TERMOS:
                            if define(flat[n+1],termo): definidos.add(termo)
                    for termo in TERMOS:
                        if define(st,termo): definidos.add(termo)
                    tx=textos_step(st)
                    for termo,rx in TERMOS.items():
                        if termo not in definidos and termo not in vistos and re.search(rx,tx):
                            vistos[termo]=(cid,st['t'],tx[:70])
        for termo,(cid,t,tx) in vistos.items():
            erro('nao-ensinado',f"caminho '{p}': '{termo}' usado no cap {cid} ({t}) antes de ser definido — {tx}")
    # 4. números defasados
    for c in CH:
        if not c: continue
        for s in c['steps']:
            t=textos_step(s)
            if re.search(r'ultimo capitulo|proximo capitulo',t): aviso('numero',f"cap {c['id']}: cita último/próximo capítulo — {t[:60]}")
            m=re.search(r'capitulo (\d+)',t)
            if m and int(m.group(1))>6: erro('numero',f"cap {c['id']}: cita capítulo {m.group(1)}, que não existe no projeto")
    for m in re.findall(r'(\d+)\s+cap[íi]tulos',d['tela']):
        aviso('numero',f"a tela cita '{m} capítulos' — conferir")
async def main():
    url=sys.argv[1] if len(sys.argv)>1 else URL
    async with async_playwright() as pw:
        b=await pw.chromium.launch(args=['--mute-audio'])
        pg=await (await b.new_context()).new_page(); console=[]
        pg.on('console',lambda m: console.append(m.text) if m.type=='error' else None)
        pg.on('pageerror',lambda e: console.append('pageerror: '+str(e)))
        await pg.add_init_script(site())  # como o site: vozes e vídeos vêm de arquivosBase
        pg.on('response',lambda r: console.append(f'{r.status} {r.url}') if r.status>=400 else None)
        await pg.goto(url); await pg.wait_for_timeout(900)
        d=await pg.evaluate(LER)
        # Novo jogo a partir de um perfil salvo: o estado novo precisa ter XP, combo e efeitos
        # (em 19/11 "Comece um novo jogo" criava estado sem XP e o placar mostrava "XP NaN · Nv NaN").
        try:
            await pg.evaluate("""()=>{var S=__pulsar.state();S.profile={name:'Teste',avatar:'avatar_preta_f',trat:'a'};document.getElementById('bNew').click();}""")
            await pg.wait_for_timeout(300)
            r=await pg.evaluate("""()=>{var S=__pulsar.state(),F=__pulsar.fx();F.answer(true,document.body);var t=(document.getElementById('xpc')||{}).textContent||'';return [S.xp,S.combo,S.sfx,t];}""")
            if not (isinstance(r[0],(int,float)) and r[0]>0) or 'NaN' in r[3] or 'undefined' in r[3]:
                erro('estado',f"novo jogo com XP quebrado: {r}")
            if r[2] is not True: erro('estado',f"novo jogo desligou os efeitos sonoros: {r}")
        except Exception as e:
            erro('estado',f"teste de novo jogo falhou: {str(e)[:100]}")
        # A alternativa certa não pode ficar sempre na mesma posição: as opções são sorteadas a cada exibição
        # (em 20/11, 53 das 54 provas rápidas e todos os chefes tinham a certa em 1º lugar, sem embaralhar).
        try:
            r=await pg.evaluate("""()=>{var S=__pulsar.state();var pos={};for(var n=0;n<40;n++){var h=document.createElement('div');h.innerHTML=__pulsar.opcoes(['a','b','c']);var k=h.querySelector('.opt').dataset.k;pos[k]=(pos[k]||0)+1;}return pos;}""")
            if len(r)<2: erro('ordem',f"as opções não são embaralhadas: {r}")
            src=await pg.evaluate("document.documentElement.outerHTML")
            fixos=len(re.findall(r"forEach\(function\(o,k\)\{h\+='<button class=\"opt\" data-k=\"'\+k\+'\">'",src))
            if fixos: erro('ordem',f"{fixos} lista(s) de opções em ordem fixa (use opcoes())")
        except Exception as e:
            erro('ordem',f"teste da ordem das opções falhou: {str(e)[:100]}")
        # A frase de exemplo entre aspas na dica de cada critério do Terminal precisa valer ponto nesse critério
        # (em 20/11 a dica de "Números iguais" não pontuava no próprio critério).
        try:
            r=await pg.evaluate("""()=>{var D=__pulsar.dados(),out=[];D.CH.forEach(c=>c.steps.forEach(s=>{if(s.t!=='tx')return;s.crit.forEach(cr=>{var q=(cr.tip.match(/"([^"]+)"/g)||[]).map(x=>x.slice(1,-1));if(!q.length)return;if(__pulsar.evalCrit(q.join(' '),[cr]).total<1)out.push(s.key+' · '+cr.n);});}));return out;}""")
            for x in r: erro('terminal',f"a dica do critério não pontua nele mesmo: {x}")
        except Exception as e:
            erro('terminal',f"teste das dicas falhou: {str(e)[:100]}")
        # Aula guiada (27/11): claude/aula-guiada-modelo.md, painel do prompt
        try:
            r=await pg.evaluate(r"""()=>{function norm(t){return String(t).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');}
var P=__pulsar,D=P.dados(),G=P.GUIAS,E=[],A=[],CR={};P.CRITF.forEach(c=>CR[c.id]=c);
var QUER=[2,3,4,5,8,9,10,11,14,15,16],PEND=[];
var ins=P.GUIA_INS?null:null;
D.CH.forEach(c=>{var gi=c.steps.findIndex(s=>s.t==='guia');
 if(QUER.indexOf(c.id)>=0&&gi<0){(PEND.indexOf(c.id)>=0?A:E).push('cap '+c.id+': sem aula guiada');return;}
 if(gi<0)return;var st=c.steps[gi],g=G[st.g];if(!g){E.push('cap '+c.id+': aula '+st.g+' não existe');return;}
 if(!st.learn)E.push('cap '+c.id+': aula guiada sem learn (quem passou na prova rápida teria de ver)');
 var prox=c.steps.slice(gi+1).find(s=>s.t==='card');if(!prox||!prox.res)E.push('cap '+c.id+': cartão depois da aula guiada sem o selo "Resumo para consultar"');
 var antes=c.steps.slice(0,gi).filter(s=>s.t==='card');if(!antes.some(s=>/Por que isso importa/.test(s.k)))E.push('cap '+c.id+': aula guiada antes do propósito');
 var Q=g.quadros;if(Q.length<5)E.push(st.g+': menos de 5 quadros');
 if(!Q.some(q=>q.prever&&q.chat))E.push(st.g+': sem pausa "Antes de enviar, pense"');
 if(!Q.some(q=>q.erro))E.push(st.g+': sem erro comum ao vivo');
 if(Q[Q.length-1].prever)E.push(st.g+': último quadro com pausa');
 Q.forEach((q,i)=>{var n=st.g+' quadro '+(i+1);
  if(!window.PEOPLE&&!document)return;
  if(['marina','lia','gilberto','caio','joana','toninha'].indexOf(q.e)<0)E.push(n+': personagem sem retrato ('+q.e+')');
  if(!q.p)E.push(n+': sem fala');else if(q.p.length>300)A.push(n+': fala longa ('+q.p.length+')');
  if(/\{nome\}/.test(q.p))E.push(n+': fala com {nome}');
  (q.hl||[]).forEach(h=>{if(h<0||h>=q.prompt.length)E.push(n+': destaque na linha '+(h+1)+', que não existe');});
  if(q.prever&&!q.chat)E.push(n+': pausa sem resposta para revelar');
  if(q.parte&&q.parte.indexOf('tx:')===0){var pp=q.parte.split(':'),tx=null;D.CH.forEach(cc=>cc.steps.forEach(ss=>{if(ss.t==='tx'&&ss.key===pp[1])tx=ss;}));var cr=tx&&tx.crit.find(x=>x.n===pp[2]);if(!cr)E.push(n+': critério '+q.parte+' não existe');else{var tt=norm((q.hl||[]).map(h=>q.prompt[h]).join('\n'));if(!cr.rx.some(lv=>lv.some(r=>r.test(tt))))E.push(n+': a linha destacada não ganharia ponto em "'+cr.n+'" no Terminal');}}
  else if(q.parte){var c2=CR[q.parte];if(!c2)E.push(n+': parte '+q.parte+' não é critério do Terminal');else{var txt=norm((q.hl||[]).map(h=>q.prompt[h]).join('\n'));if(!(c2.f(txt)>0))E.push(n+': a linha destacada não ganharia o ponto de "'+c2.n+'" no Terminal');}}
 });
 if(P.GUIA_INS_ULT&&P.GUIA_INS_ULT[c.id]!==undefined&&P.GUIA_INS_ULT[c.id]!==gi)E.push('cap '+c.id+': migração do progresso aponta o passo '+P.GUIA_INS_ULT[c.id]+', mas a aula está no passo '+gi);
});
return [E,A];}""")
            for x in r[0]: erro('aula-guiada',x)
            for x in r[1]: aviso('aula-guiada',x)
        except Exception as e:
            erro('aula-guiada',f"teste da aula guiada falhou: {str(e)[:160]}")
        # Progresso antigo (sem gv) continua no mesmo passo depois da inserção das aulas guiadas
        try:
            r=await pg.evaluate(r"""()=>{var P=__pulsar,S=P.state(),D=P.dados(),out=[];var mapa=P.GUIA_INS_ULT;Object.keys(mapa).forEach(function(ch){ch=+ch;var gi=mapa[ch];var steps=D.CH[ch].steps;
 [gi-1,gi,gi+3].forEach(function(velho){if(velho<0)return;var semGuia=steps.filter(function(s){return s.t!=='guia';});var alvo=semGuia[velho];if(!alvo)return;S.gv=0;S.cur={ch:ch,step:velho};P.migraGuia();var agora=steps[S.cur.step];if(agora!==alvo&&JSON.stringify(agora)!==JSON.stringify(alvo))out.push('cap '+ch+' passo antigo '+velho+' foi para '+S.cur.step+' ('+(agora&&agora.t)+')');});});S.cur=null;S.gv=P.GUIA_INS_ULT?1:0;return out;}""")
            for x in r: erro('progresso',x)
        except Exception as e:
            erro('progresso',f"teste de migração falhou: {str(e)[:160]}")
        # Dicas (23/11, feedback de aluno no QueryZero): a dica, com o roteiro, cita toda parte que a resposta usa,
        # e todo conceito cobrado foi explicado em texto numa aula antes do exercício.
        try:
            r=await pg.evaluate(r"""()=>{function norm(t){return String(t).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/<[^>]+>/g,' ');}
var P=__pulsar,D=P.dados(),R=P.ROTEIRO,inc=[],nex=[];
var src=document.documentElement.outerHTML;
function chk(nome,crit,extra,dados){var rot=norm(P.roteiroHTML(crit,extra,dados));crit.forEach(c=>{if(!R[c.n])inc.push(nome+': critério sem roteiro — '+c.n);else if(rot.indexOf(norm(c.n.replace(' (bônus)','')))<0)inc.push(nome+': roteiro não cita '+c.n);});return rot;}
D.CH.forEach(c=>c.steps.forEach(s=>{
 if(s.t==='tx'){var rot=chk('tx '+s.key,s.crit,null,true);if(rot.indexOf('dado pessoal')<0)inc.push('tx '+s.key+': não avisa que dado pessoal real reprova');
  var ctx=norm(s.goal+' '+P.refFor(s.ref,s.extra));s.crit.forEach(cr=>{var tip=norm(cr.tip);(cr.rx||[]).forEach(g=>{var re=g[0];if(re.test(tip))return;if(re.test(ctx)&&/cole/.test(tip))return;inc.push('tx '+s.key+' · '+cr.n+': a dica não leva a '+re);});});}
 if(s.t==='terminal'&&s.mode>1){var rot=chk('terminal v'+s.mode,P.CRIT,s.mode===3?P.ROT_V3:null,s.mode===3);
  if(s.mode===3){['encomenda','48','feriado','dado pessoal'].forEach(w=>{if(rot.indexOf(w)<0)inc.push('terminal v3: roteiro não cita '+w);});}}
}));
var nExtra=(src.match(/extraMsg\.push\(/g)||[]).length;if(nExtra!==P.ROT_V3.length+1)inc.push('terminal v3 confere '+nExtra+' itens extras, mas o roteiro lista '+(P.ROT_V3.length+1)+' (3 extras + dado pessoal)');
if(!/<b>Repositório<\/b> é/.test(src)||!/<b>Commit<\/b> é/.test(src))inc.push('entrega GitHub: repositório ou commit sem explicação');
var base=norm(D.BASE.map(b=>b[1]).join(' '));
function cards(c,upto){return c.steps.slice(0,upto).filter(s=>s.t==='card').map(s=>norm((s.k||'')+' '+s.body)).join(' ');}
Object.keys(D.PROJ_CH).forEach(pj=>{var antes=cards(D.CH[0],999)+' ';D.PROJ_CH[pj].forEach(cid=>{var c=D.CH[cid];c.steps.forEach((st,i)=>{var crits=st.t==='tx'?st.crit:(st.t==='terminal'&&st.mode>1?P.CRIT:null);if(!crits)return;var txt=antes+cards(c,i)+(pj!=='padaria'?' '+base:'');crits.forEach(cr=>{var x=R[cr.n];if(x&&!x.ex.test(txt))nex.push(pj+' cap '+cid+' ('+(st.key||'v'+st.mode)+'): '+cr.n+' cobrado sem aula antes');});});antes+=cards(c,999)+' ';});});
return [inc,nex];}""")
            for x in r[0]: erro('dica-incompleta',x)
            for x in r[1]: erro('nao-explicado',x)
        except Exception as e:
            erro('dica-incompleta',f"teste das dicas falhou: {str(e)[:140]}")
        # Apagar o progresso = primeira visita: a abertura passa de novo (pedido da Márcia, 19/11)
        try:
            await pg.evaluate("""()=>{var S=__pulsar.state();S.profile={name:'Teste',avatar:'avatar_preta_f',trat:'a'};document.getElementById('bReset').click();}""")
            await pg.wait_for_timeout(300); await pg.click('#rY'); await pg.wait_for_timeout(800)
            r=await pg.evaluate("""()=>[document.getElementById('scene').classList.contains('abre'),!document.getElementById('introCtl').hidden,__pulsar.state().profile]""")
            if not (r[0] and r[1] and r[2] is None): erro('estado',f"apagar o progresso não levou à abertura: {r}")
        except Exception as e:
            erro('estado',f"teste de apagar o progresso falhou: {str(e)[:100]}")
        await b.close()
    for c in console: erro('console',c[:120])
    checar(d)
    n=sum(1 for c in d['CH'] if c)
    print(f"{n} capítulos · {sum(len(c['steps']) for c in d['CH'] if c)} passos")
    for e in ERROS: print('❌',e)
    for a in AVISOS: print('⚠️ ',a)
    print(f"\n{len(ERROS)} erro(s), {len(AVISOS)} aviso(s)"); sys.exit(1 if ERROS else 0)
asyncio.run(main())

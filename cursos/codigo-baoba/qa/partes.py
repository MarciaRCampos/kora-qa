"""Partes de uma resposta em Python (palavras-chave, funções, métodos e operadores especiais).
Usado pelo verificador (regras dica-incompleta e nao-explicado). Feito com o tokenize do Python,
de propósito diferente do tokenizador em JavaScript do jogo, para um conferir o outro."""
import io, tokenize, keyword, re

KW = {'for','in','if','elif','else','while','def','return','break','continue','try','except','and','or','not',
      'with','as','import','from','lambda','pass','is','global','del','finally','raise'}
BUILTINS = {'print','input','int','float','str','len','range','sum','sorted','open','max','min','abs','round',
            'list','dict','enumerate','zip','type','bool','reversed','any','all'}
EXCECOES = {'ValueError','KeyError','IndexError','ZeroDivisionError','TypeError','RecursionError'}
OPS = {'%':'%','//':'//','==':'==','!=':'!=','>=':'>=','<=':'<=','**':'**','+=':'+=','-=':'-='}

def toks(code):
    try: return [t for t in tokenize.generate_tokens(io.StringIO(code).readline)]
    except (tokenize.TokenError, IndentationError, SyntaxError): return []

def partes(code, inicial=''):
    """Lista ordenada (pela 1ª aparição) de partes da resposta que NÃO estão prontas no código inicial."""
    import ast
    def brutas(c):
        achou = []   # (linha, coluna, parte)
        ts = [t for t in toks(c) if t.type not in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)]
        linha_for = set()
        for i, t in enumerate(ts):
            s = t.string; ant = ts[i-1].string if i else ''; pos = t.start
            if t.type == tokenize.NAME:
                if s in KW:
                    if s == 'in' and pos[0] in linha_for: continue      # faz parte do for ... in
                    if s == 'for': linha_for.add(pos[0])
                    if s == 'as': continue                              # faz parte do with ... as
                    achou.append((*pos, s))
                elif s in EXCECOES: achou.append((*pos, s))
            elif t.type == tokenize.OP:
                if s in OPS: achou.append((*pos, s))
                if s == ':' and '[' in [x.string for x in ts[max(0,i-4):i]] and ']' in [x.string for x in ts[i+1:i+4]]: achou.append((*pos, '[:]'))
                if s == '-' and ant == '[': achou.append((*pos, '[-1]'))
            elif t.type == tokenize.STRING and re.match(r'^[fF][rR]?["\']', s): achou.append((*pos, 'f-string'))
            elif t.type == getattr(tokenize, 'FSTRING_START', -1): achou.append((*pos, 'f-string'))
        try: arv = ast.parse(c)
        except SyntaxError: arv = None
        if arv is not None:
            defs = {n.name for n in ast.walk(arv) if isinstance(n, ast.FunctionDef)}
            for fd in [n for n in ast.walk(arv) if isinstance(n, ast.FunctionDef)]:
                for n in ast.walk(fd):
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == fd.name:
                        achou.append((n.lineno, n.col_offset, 'recursao'))
            for n in ast.walk(arv):
                if isinstance(n, ast.Call):
                    f = n.func
                    if isinstance(f, ast.Attribute): achou.append((n.lineno, n.col_offset, '.' + f.attr))
                    elif isinstance(f, ast.Name):
                        if f.id in BUILTINS: achou.append((n.lineno, n.col_offset, f.id))
                        elif f.id not in defs: achou.append((n.lineno, n.col_offset, 'fn:' + f.id))
                elif isinstance(n, ast.Assign) and any(isinstance(t, ast.Tuple) for t in n.targets):
                    achou.append((n.lineno, n.col_offset, 'desempacotar'))
                elif isinstance(n, ast.Dict): achou.append((n.lineno, n.col_offset, '{}'))
        else:   # código inicial incompleto: chamadas pelo texto
            for i, t in enumerate(ts[:-1]):
                if t.type == tokenize.NAME and ts[i+1].string == '(' and (not i or ts[i-1].string != 'def'):
                    if i and ts[i-1].string == '.': achou.append((*t.start, '.' + t.string))
                    elif t.string in BUILTINS: achou.append((*t.start, t.string))
                elif t.string == '{': achou.append((*t.start, '{}'))
        return [p for _, _, p in sorted(achou)]
    ja = set(brutas(inicial)) if inicial else set()
    vis = []
    for p in brutas(code):
        if p not in vis and p not in ja: vis.append(p)
    return vis

# como reconhecer cada parte escrita em texto (dica, roteiro, aula)
def citada(p, texto):
    t = texto
    if p.startswith('fn:'): return re.search(r'\b' + re.escape(p[3:]) + r'\b', t) is not None
    if p.startswith('.'): return re.search(r'\b' + re.escape(p[1:]) + r'\b', t) is not None
    if p == 'recursao': return re.search(r'recurs|chama a si mesma|chama ela mesma|chamar a si mesma', t, re.I) is not None
    if p == 'f-string': return re.search(r'f-string|f"|f\'', t) is not None
    if p == '[:]': return re.search(r'\[[^\]]*:[^\]]*\]|fatia', t) is not None
    if p == '[-1]': return re.search(r'\[-\d|índice negativo|índices negativos', t) is not None
    if p in OPS:
        pal = {'%':r'resto', '//':r'divisão inteira', '==':r'\bigual\b', '!=':r'diferente', '>=':r'maior ou igual|ou mais\b', '<=':r'menor ou igual|ou menos\b', '+=':r'\+=', '-=':r'-=', '**':r'potência|\*\*'}[p]
        return (p in t) or re.search(pal, t, re.I) is not None
    if p == 'for': return re.search(r'\bfor\s*…\s*in\b|\bfor\s+\w+(\s*,\s*\w+)*\s+in\b|\bfor\b(?=[\s`]*(\(|/|`|e |\.|,|$))|\bo for\b|\bum for\b|\bfor\b \(', t) is not None
    if p == 'in':
        sem_for = re.sub(r'\bfor\s+[\w…, ]+?\s+in\b', ' ', t)
        return re.search(r'[\w\]\)"\']\s+in\s+[\w"\'\[(]|\bin\b\s*\(|\b(com|use|o) in\b', sem_for) is not None
    if p == 'desempacotar': return re.search(r'\w+\s*,\s*\w+(\s*,\s*\w+)*\s*=|uma variável para cada|desempacot|duas variáveis separadas por vírgula|cada pedaço numa variável', t, re.I) is not None
    if p == '{}': return re.search(r'\{|dicionário|chave', t, re.I) is not None
    if p == 'not': return re.search(r'\bnot\b', t) is not None
    return re.search(r'(?<![\w.])' + re.escape(p) + r'\b', t) is not None

"""Descricao dos botoes de um efeito, que vai no .clo logo depois do container VFX (lida no MCU por patch/slot_botoes.c).
Nomes, faixas, passo e padrao saem do proprio efeito; unidade e nomes das opcoes, de <efeito>.botoes.json, ao lado do .c:
  {"Time": {"unidade": " ms"}, "Type": {"opcoes": ["Digital", "Tape"]}}
Um botao 0..1 de passo 1 vira Off/On; o tempo com chave de Sync mostra a figura quando ela esta ligada."""
import json, os, struct
MAX, MAXB = 700, 12


def monta(info, fonte):
    arq = os.path.splitext(fonte)[0] + '.botoes.json'
    extra = json.load(open(arq, encoding='utf-8')) if os.path.exists(arq) else {}
    ps = info['params']; nomes = [p['name'] for p in ps]
    if not 1 <= len(ps) <= MAXB: raise SystemExit('de 1 a %d botoes' % MAXB)
    if set(extra) - set(nomes): raise SystemExit('%s: botao desconhecido %s' % (arq, set(extra) - set(nomes)))
    ini = 12 + 44 * len(ps); textos = b''; corpo = b''
    for p in ps:
        x = extra.get(p['name'], {}); un = x.get('unidade', '').encode('ascii'); nome = p['name'].encode('ascii'); tipo = chave = lista = 0
        if len(nome) > 15 or len(un) > 7: raise SystemExit('nome (15) ou unidade (7) comprida demais: ' + p['name'])
        if p['sync'] is not None: tipo, chave = 3, p['sync']
        elif 'opcoes' in x:
            if p['min'] or p['max'] != len(x['opcoes']) - 1 or p['step'] != 1: raise SystemExit('opcoes de %s nao batem com a faixa' % p['name'])
            tipo, lista = 1, ini + len(textos); textos += b''.join(o.encode('ascii') + b'\0' for o in x['opcoes'])
        elif (p['min'], p['max'], p['step']) == (0, 1, 1): tipo = 2
        corpo += struct.pack('<16s4f8sBBH', nome, p['min'], p['max'], p['def'], p['step'] or 1, un, tipo, chave, lista)
    corpo += textos + b'\0'
    corpo += bytes(-len(corpo) % 4); s = 0
    for c in corpo: s = (s * 31 + c) & 0xFFFFFFFF
    if 12 + len(corpo) > MAX: raise SystemExit('descricao com %d bytes, limite %d' % (12 + len(corpo), MAX))
    return struct.pack('<IHBBI', 0x31424E4B, 12 + len(corpo), len(ps), 0, s) + corpo

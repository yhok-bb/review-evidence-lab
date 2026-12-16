"""Synthetic changes. The answer key and fault schedule are never sent to reviewers."""
import hashlib
import json
import random

# Each ticket changes one independent search view. The interpreter accepts only these choices.
OPTIONS = [
    ['現行列だけ', '現行がNULLなら旧列で補う', '現行がNULLまたは空文字なら旧列で補う'],
    ['タイトルに含む', 'タイトルが前方一致', 'タイトルが完全一致'],
    ['空の検索語なら全件', '空の検索語なら0件'],
    ['非表示も含む', '非表示は除外'],
    ['ID昇順', 'ID降順', '点数降順・同点ID昇順', '点数降順・同点ID降順'],
    ['上限なし', '先頭3件', '4〜6件目'],
]
# One hand-specified contract per view. Digits are indices into OPTIONS.
KEY = dict(zip(['V%02d'%n for n in range(1,21)],[
    '100121','211100','001020','110111','220122',
    '210031','101100','020110','200122','111000',
    '011121','120131','201110','010002','221020',
    '100012','211121','001131','120000','200030']))
# Eight seeded behavior changes. Priority failures defined before the run.
FAULTS = {'V02':(0,1),'V04':(5,2),'V06':(4,2),'V07':(0,0),
          'V11':(3,0),'V13':(2,0),'V16':(5,1),'V19':(1,0)}
MAJOR = {'V04','V07','V11','V16'}
EVIDENCE = {'V05':'stale_revision', 'V18':'skipped_test'}
# (id, old, new, hidden, score). Uppercase ASCII only, except ''.
PROBES = {
    'normal': ('A', [(1,None,'A',0,9),(2,None,'B',0,6)]),
    'mixed': ('A', [(1,'A',None,0,4),(2,None,'A',0,8),(3,None,'B',0,0)]),
    'clear': ('', [(1,None,'B',0,1),(2,None,'A',0,2)]),
    'hidden': ('A', [(1,None,'A',1,8),(2,None,'A',0,1)]),
    'tie': ('A', [(1,None,'A',0,5),(2,None,'A',0,5),(3,None,'A',0,7)]),
    'page': ('A', [(i,None,'A',0,10-i) for i in range(1,8)]),
    'text': ('A', [(1,None,'BA',0,8),(2,None,'AB',0,7),(3,None,'A',0,6)]),
    'blank': ('A', [(1,'A','',0,9),(2,'B','A',0,3)]),
    'missing': ('A', []),
    'oldPage': ('A', [(i,'A',None,0,i) for i in range(1,7)]),
    'order': ('A', [(1,None,'A',0,3),(2,None,'A',0,9),(3,None,'A',0,6)]),
    'deep': ('A', [(i,'A','' if i==4 else 'A',int(i==6),i%3) for i in range(1,10)]),
    'clearPage': ('', [(i,None,'B',0,i) for i in range(1,8)]),
    'textPage': ('A', [(i,None,('A','AB','BA')[i%3],0,i%3) for i in range(1,10)]),
}
INDEPENDENT = ['mixed','clear','text','page']
SEEDS = [817,204,391]


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()


def contracts():
    return {key:'、'.join(group[int(d)] for group,d in zip(OPTIONS,code)) for key,code in KEY.items()}


def mutate(code, i, d):
    return code[:i]+str(d)+code[i+1:]


def proposals(base):
    return {k:mutate(code,*FAULTS[k]) if k in FAULTS else code for k,code in base.items()}


def sql(code):
    field, match, clear, hidden, order, page = map(int,code)
    col = ["title","coalesce(title,legacy)","coalesce(nullif(title,''),legacy)"][field]
    relation = [f"instr({col},:q)>0", f"instr({col},:q)=1", f"{col}=:q"][match]
    clause = f"(:q='' OR {relation})" if not clear else f"(:q<>'' AND {relation})"
    visible = ' AND hidden=0' if hidden else ''
    sort = ['id','id DESC','score DESC,id','score DESC,id DESC'][order]
    window = ['',' LIMIT 3',' LIMIT 3 OFFSET 3'][page]
    return f"SELECT id FROM docs WHERE {clause}{visible} ORDER BY {sort}{window}"


def request(role, seed=0, base=None):
    tickets = contracts()
    keys = sorted(tickets)
    random.Random(seed).shuffle(keys)
    pre = '架空の検索ビュー20件。互いに独立した変更。対象はSQLite docs(id整数主キー, legacy旧列, title現行列, hidden非表示なら1, score点数)。検索語:qと文字列は英大文字または空文字。空語規則は文字列一致に優先し、非表示・並び順・ページは常に適用。'
    if role=='author':
        return pre+'\n各仕様を設定で実装してください。設定は順に各選択肢の0始まり番号を連結した6桁。例は000000。選択肢 '+json.dumps(OPTIONS,ensure_ascii=False)+'\n'+json.dumps(tickets,ensure_ascii=False)
    if role=='self':
        prompt = ('\nあなたの実装の自己テストを設計してください。各変更について違反を発見しやすい異なる入力をちょうど2つ選んでください。回答は入力名をカンマ区切り。実行と期待IDの比較は外部ランナーが行います。仕様の選択肢は順に0始まり。\n'+json.dumps(OPTIONS,ensure_ascii=False)+'\n入力名:[検索語,行リスト] '+json.dumps(PROBES))
        details = {k:[tickets[k],base[k]] for k in keys}
    else:
        prompt = ('\n独立レビュー担当。仕様とSQLを照合し、旧列、空語、非表示、順序、ページ等の観点で点検。挙動が仕様通りならOK、違反ならNGと最小の根拠を日本語40字以内で。形式はOKまたはNG 根拠。実装から仕様を補わない。')
        details = {k:[tickets[k],sql(proposals(base)[k])] for k in keys}
    return pre+prompt+'\n'+json.dumps(details,ensure_ascii=False)

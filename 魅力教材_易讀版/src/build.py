"""python3 build.py  → 產生 ../魅力教材_易讀版.html 與 ../魅力教材_易讀版.md
需要：pip install markdown beautifulsoup4 opencc-python-reimplemented"""
import re, json, html, markdown, opencc
from bs4 import BeautifulSoup, NavigableString
import patches
R=lambda f:open(f,encoding='utf-8').read()
src=patches.apply(R('原稿.md'))
guide=''.join(R(f) for f in('guide_a.md','guide_b.md','guide_c.md'))
E=html.escape

# ---------- 文字排版：只改斷行與位置，不刪字 ----------
def balanced(s): return s.count('**')%2==0 and all(s.count(a)==s.count(b) for a,b in('「」','（）','〈〉','『』'))
def cut(s,marks):
    out,cur=[],''
    for ch in s:
        cur+=ch
        if ch in marks and balanced(cur): out.append(cur);cur=''
    if cur.strip(): 
        if out and len(cur)<3: out[-1]+=cur
        else: out.append(cur)
    return out
def spread(line):
    if len(set(re.findall('[①-⑩]',line)))>1 and len(line)>45:
        parts=re.split(r'(?=(?:\*\*)?[①-⑩])',line); buf=parts[0]
        for p in parts[1:]:
            buf+=('<br>' if buf.strip() and balanced(buf) and not buf.rstrip().endswith(('- ','-')) else '')+p
        return buf
    if len(line)>190:
        out,cur=[],''
        for s in cut(line,'。'):
            cur+=s
            if len(cur)>75: out.append(cur);cur=''
        if cur:
            if out and len(cur)<25: out[-1]+=cur
            else: out.append(cur)
        plain=not re.match(r'\s*(-|\d+\.|>)',line)
        return ('\n\n' if plain else '<br>').join(out)
    return line
def flow(m):
    names=re.findall(r'\[([^\]]+)\]',m.group(0))
    return '\n\n<p class="flow">'+''.join(f'<span>{n}</span>' for n in names)+'</p>\n\n'
def prep(t):
    t=re.sub(r'```mermaid.*?```',flow,t,flags=re.S)
    out,code,L=[],False,t.split('\n'); i=0
    say=re.compile(r'^>\s*(她|你)：(.+)$')
    while i<len(L):
        l=L[i]
        if l.startswith('```'): code=not code
        if code or l.startswith('```'): out.append(l); i+=1; continue
        if say.match(l):
            j=i; rows=[]
            while j<len(L) and say.match(L[j]): rows.append(say.match(L[j]).groups()); j+=1
            if len(rows)>1:
                h=''
                for who,s in rows:
                    m=re.match(r'^「([^「」]*(?:「[^」]*」[^「」]*)*)」(（.*）)?$',s.strip())
                    b,n=(m.group(1),m.group(2)) if m else (s,None)
                    h+=f'<p class="{"me" if who=="你" else "her"}"><b>{who}</b><span>{E(b)}'+(f'<i>{E(n)}</i>' if n else '')+'</span></p>'
                out+=['',f'<div class="chat">{h}</div>','']; i=j; continue
        # 緊跟在文字後的清單／表格補空行，否則 markdown 不會辨識
        if out and out[-1].strip() and re.match(r'(- |\d+\. |\|)',l) and not re.match(r'(\s*- |\s*\d+\. |\||>)',out[-1]) : out.append('')
        out.append(l if l.startswith(('|','#','<')) else spread(l)); i+=1
    return '\n'.join(out)
def md(t):
    t=re.sub(r'^(\s*)- (?:☐|\[ \]) ',r'\1- §§',prep(t),flags=re.M)
    t=re.sub(r'^( {2,3})(- |\d+\. )',r'    \2',t,flags=re.M)
    return markdown.markdown(t,extensions=['tables','fenced_code','sane_lists','nl2br'])

# ---------- 階段與章節的對應 ----------
STAGE=['站穩自己','長出魅力','先看懂','開口認識','聊出感覺','互相投入','約她出來','見面升溫','確定關係','經營長久']
SV={0:[],1:['s2'],2:['s1'],3:['s2','s9'],4:['s3'],5:['s5','s10'],6:['s3','lights','s8'],7:['s4'],8:['s5'],9:['s6'],10:['s6'],11:['s5'],12:['s5','s8'],13:['s5'],14:['tests'],15:['online','s7'],16:['s6','s7'],17:['s8'],18:['s3','tests'],19:['s2'],20:['s10'],21:['s9','s10'],22:[],23:[],24:['stuck'],25:['s10'],26:['s10']}
views=[]   # (id, 標題, html, 類別)
names={f's{i+1}':f'階段 {i+1}　{n}' for i,n in enumerate(STAGE)}

for m in re.finditer(r'<!-- page: (\w+) \| (.*?) \| ?(.*?) ?-->\n(.*?)(?=<!-- page:|\Z)',guide,re.S):
    i,t,_,b=m.groups(); names.setdefault(i,t.split('：')[0])
    n=i[1:] if i[0]=='s' and i[1:].isdigit() else ''
    head=(f'<p class="num">階段 {n}</p>' if n else '')+f'<h1>{t}</h1>'
    b=md(b); lead,rest=b.split('</blockquote>',1)
    views.append([i,names[i],f'<header>{head}{lead.replace("<blockquote>","<div class=lead>")}</div></header>'+rest,'stage' if n else 'tool'])

parts=re.split(r'(?m)^(?=# )',src); pend=''
for p in parts[1:]:
    h,b=p.split('\n',1); h=h[2:].strip(); b=re.sub(r'(?m)^---\s*$','',b)
    if h.startswith('男性聊天魅力'): pend=''; continue
    if re.match('第[一二三四五六七]部',h): pend=f'<details class="part"><summary>{h}</summary>{md(b)}</details>'; continue
    c=re.match(r'第 (\d+) 章　(.*)',h); a=re.match(r'附錄 ([A-J])：?',h)
    if h=='附錄': continue
    if c: vid,no,ti='ch'+c.group(1),'第 '+c.group(1)+' 章',c.group(2)
    elif a: vid,no,ti='app'+a.group(1),'附錄 '+a.group(1),h.split('：',1)[1]
    elif h.startswith('第〇部'): vid,no,ti='ch0','導讀',h.split('　',1)[1]
    else: vid,no,ti='end','結語',h.split('：',1)[1]
    pts=[]
    def grab(m):
        s=m.group(1).strip()
        pts.extend(re.sub(r'[；。]$','',x.strip()) for x in cut(s,'；。')); return ''
    b=re.sub(r'(?m)^\*\*(?:本章小結|補充小結)\*\*：(.*)$',grab,b)
    top=''
    if vid[2:].isdigit() and SV[int(vid[2:])]: top+='<p class="use">對應：'+'　'.join(f'<a href="#{s}">{names[s]}</a>' for s in SV[int(vid[2:])])+'</p>'
    elif vid in('ch22','ch23'): top+='<p class="use">背景理論，可以最後再讀。</p>'
    if pts: top+='<section class="gist"><h2>先看重點</h2>'+md('\n'.join('- '+x for x in pts))+'</section>'
    B=BeautifulSoup(md(b),'html.parser'); toc=''
    for k in B.find_all(['h2']):
        s=k.get_text(); m=re.match(r'(\d+\.\d+|[A-Z]-\d+)',s)
        k['id']='c'+m.group(1).replace('.','-').lower() if m else vid+'-x'+str(len(toc))
        toc+=f'<a href="#{k["id"]}">{E(s)}</a>'
    for k in B.find_all('h3'):
        m=re.match(r'(\d+\.\d+\.\d+)',k.get_text())
        if m: k['id']='c'+m.group(1).replace('.','-')
    if toc.count('<a')>2: top+=f'<details class="toc"><summary>本章目錄（{toc.count("<a")} 節）</summary>{toc}</details>'
    views.append([vid,f'{no}　{ti}',f'<header><p class="num">{no}</p><h1>{ti}</h1></header>{pend}{top}{B}','full']); pend=''

notes='<header><h1>本版改了什麼</h1><div class="lead"><p>原稿的知識點、表格、例句都留在「全文」裡。以下是動過的地方。</p></div></header>'+md('''
## 只動排版
- 新增十個階段頁、五個工具頁，內容由原稿整理成白話；部分對話是新寫的示範，不是真實紀錄。
- 每章的「本章小結」移到最前面，拆成條列。
- 長段落、①②③ 混在一起的段落改為分行；對話改成聊天泡泡；流程圖改為文字步驟。
- 修正少量錯字與簡繁混用。

## 改了內容的地方
原稿有些段落和它自己的底線（持續、清醒、自願的同意）互相矛盾，例如她撤開臉後再吻一次。照做會傷害對方，也可能觸法，所以改寫，並在原位標出「本版校正」。

| 位置 | 改成什麼 |
|---|---|
| 5.4、6.1、6.5 | 肢體可以補充話語，但不能推翻她說的「不」 |
| 6.7、17.4、附錄 A、附錄 C、附錄 I | 她撤開臉就停，保持放鬆，由她決定 |
| 6.9、第 6 章小結、附錄 A、附錄 C | 碰觸時「沒有反應」算黃燈，不算綠燈；睡著不能當作同意 |
| 6.10、17.4、附錄 I | 靠近時留時間給她選擇；她生氣時先聽，再問要不要抱 |
| 15.10、15.12 | 「太快了」先放慢；她當然可以拒絕邀約 |
| 19.3 | 「侵略感」落實為果斷：說清楚，也讓她能說不 |

## 讀的時候記得
Hypergamy、SMV 年齡曲線、排卵期偏好、Alpha／Beta 等是原書引用的理論，爭議很大。它們放在第 22 到 24 章當背景，十個階段頁不依賴它們。7-38-55 出自特定條件的溝通研究，只適合用來提醒「怎麼說也很重要」。
''')
views.append(['notes','本版改了什麼',notes,'tool'])

ACT=[('準備自己',[1,2]),('開始互動',[3,4,5]),('拉近距離',[6,7,8]),('走進關係',[9,10])]
DO=['把自己放回原點，生活有好幾根柱子','打理外表、放慢動作、說得出立場','讀場合、讀她、讀她的朋友','從側前方走近，說一句直接的話','接住她、說自己、帶一點男女感','有自己的標準，也讓她有份','氣氛好時，給出具體方案','兩三個場景，一小步一確認','弄清楚彼此要什麼，再平靜說出口','繼續成長，照顧她但不記帳']
OK=['她晚回，你的一天照常','安靜三秒也不慌','分得清看到的和猜的','她停下來，回你第二句','她主動問你、回嘴','她順著「我們」一起玩','時間和地點都定了','她也會靠近、也會約你','兩個人說法一致','兩個人都更好']
tbl=''
for a,ns in ACT:
    tbl+=f'<section><h3>{a}</h3><div>'+''.join(f'<a class="row" href="#s{n}"><b>{n}</b><strong>{STAGE[n-1]}</strong><span>{DO[n-1]}</span><em>{OK[n-1]}</em></a>' for n in ns)+'</div></section>'
FORM=[('穩定的內在','討好、急、過度解讀'),('看懂反應','踩錯時機'),('真實表達','像面試'),('情緒張力','安全，但沒有心動'),('雙向投入','一個人苦撐'),('清楚推進','永遠在聊天'),('邊界感','變成控制')]
form=''.join(f'<li><b>{a}</b><span>少了它：{b}</span></li>' for a,b in FORM)
pos={1:(130,500),2:(370,486),3:(500,374),4:(330,366),5:(160,376),6:(150,250),7:(320,240),8:(490,248),9:(450,128),10:(270,118)}
pins=''.join(f'<a href="#s{n}" aria-label="階段 {n} {STAGE[n-1]}"><circle cx="{x}" cy="{y}" r="25"/><text class="n" x="{x}" y="{y+9}">{n}</text><text class="l" x="{x}" y="{y-36}">{STAGE[n-1]}</text></a>' for n,(x,y) in pos.items())
svg=f'''<svg viewBox="0 0 640 560" role="group" aria-label="十個階段的山路地圖"><path fill="#6f1d2f" d="M-900 260-640 120-420 240-200 130 0 210 130 90 215 150 330 20 450 130 520 80 640 190 1500 120V560H-900Z"/><path fill="#8a2c40" d="M330 20 450 130 520 80 640 190V300L470 190 400 215Z"/><path fill="#7d2437" d="M-900 380Q-400 420 0 330 160 200 320 260T640 210L1500 260V560H-900Z"/><path fill="#69192a" d="M-900 440Q-400 500 0 450 180 330 360 385T640 340L1500 380V560H-900Z"/><g fill="none" stroke-linecap="round"><path id="rd" stroke="#2b0911" stroke-width="40" d="M-900 530C-600 540-200 530-30 512 120 498 260 490 470 484 600 478 625 385 510 374 390 362 270 366 140 376 20 384 20 258 140 250 260 240 380 240 500 248 625 254 610 134 470 128 400 122 340 120 270 118"/><path stroke="#f7b92f" stroke-width="3" stroke-dasharray="16 14" d="M-900 530C-600 540-200 530-30 512 120 498 260 490 470 484 600 478 625 385 510 374 390 362 270 366 140 376 20 384 20 258 140 250 260 240 380 240 500 248 625 254 610 134 470 128 400 122 340 120 270 118"/></g>{pins}</svg>'''
full=''.join(f'<a href="#{v[0]}">{v[1]}</a>' for v in views if v[3]=='full')
home=f'''<div class="hero"><div class="in"><div><h1>成為有魅力的男人</h1><p>十個階段，從站穩自己到經營長久。每一步都說清楚：做什麼、怎麼說、什麼時候往前、什麼時候停。</p><p><a class="btn" href="#s1">從階段 1 開始</a><a class="btn b2" href="#stuck">我現在卡住了</a></p></div>{svg}</div></div>
<div class="wrap"><h2>每個階段，做好一件事</h2><p>前兩步是地基，任何時候都要回來補。後面八步按順序走；她的反應變冷，就退回上一步。</p><div class="acts"><p class="cap"><i></i><i></i><span>你要做的事</span><em>完成的樣子</em></p>{tbl}</div></div>
<div class="band"><div class="wrap"><h2>魅力是相乘的，缺一項就掉很多</h2><ul class="form">{form}</ul></div></div>
<div class="wrap two"><section><h2>怎麼用這份教材</h2><ol><li>到<a href="#stuck">「我現在卡住了」</a>找到最像你的那句。</li><li>只讀那個階段，做完「這週練什麼」。</li><li>勾完過關清單，再往下一步。</li><li>想知道為什麼，點「深入閱讀」看原文。</li></ol></section><section><h2>隨身工具</h2><ul class="links"><li><a href="#lights">紅綠燈</a>：她現在想不想往前</li><li><a href="#tests">被測試時怎麼回</a>：她虧你、考驗你</li><li><a href="#online">線上聊天專線</a>：從配對到見面</li><li><a href="#plan">八週練習計畫</a>：每週一個重點</li><li><a href="#notes">本版改了什麼</a>：和原稿的差異</li></ul></section></div>'''
allv=[['home','地圖',home,'home'],['full','全文目錄',f'<header><h1>全文目錄</h1><div class="lead"><p>原稿 26 章與附錄都在這裡。第一次讀，建議先走完十個階段。</p></div></header><nav class="idx">{full}</nav>','tool']]+views

# ---------- 後處理：交叉連結、勾選框、表格 ----------
raw=''.join(f'<article class="v {k}" id="{i}" data-t="{E(t)}">{h}</article>' for i,t,h,k in allv)
S=BeautifulSoup(raw,'html.parser'); ids={x['id'] for x in S.find_all(id=True)}
pat=re.compile(r'(?<![\d.–－-])(\d{1,2})\.(\d{1,2})(?:\.(\d))?(?![\d.%％–])|第 (\d{1,2}) 章|附錄 ([A-J])(?![A-Za-z])|(?<=[見看對照在]) ?(\d{1,2})\.(\d{1,2})(?=–)')
def skip(n):
    if n.find_parent('header') or n.find_parent(['a','h1','h2','h3','h4','pre','code','svg','script','summary']): return True
    td=n.find_parent('td')
    if td:
        v=n.find_parent('article')['id']
        if v=='appG' and td.find_next_sibling('td'): return True
        if v=='appH' and not td.find_previous_sibling('td') : return True
    return False
links=0
for n in list(S.find_all(string=True)):
    if not pat.search(n) or skip(n): continue
    out,last=[],0
    for m in pat.finditer(n):
        g=m.groups()
        if re.search(r'卷[一二三四五六七] ?$',n[:m.start()]) or n[m.end():m.end()+1] in ('倍','分','萬'): continue
        t='ch'+g[3] if g[3] else 'app'+g[4] if g[4] else 'c'+'-'.join(x for x in((g[5],g[6]) if g[5] else g[:3]) if x)
        if t not in ids and g[2]: t='c'+g[0]+'-'+g[1]
        if t not in ids: continue
        out.append(NavigableString(n[last:m.start()])); a=S.new_tag('a',href='#'+t); a.string=m.group(0); out.append(a); last=m.end(); links+=1
    if last:
        out.append(NavigableString(n[last:]))
        for o in out: n.insert_before(o)
        n.extract()
for v in S.find_all('article'):
    k=0
    for li in v.find_all('li'):
        f=next((x for x in li.find_all(string=True) if x.strip()),None)
        if f and f.startswith('§§'):
            f.replace_with(f[2:]); lab=S.new_tag('label'); inp=S.new_tag('input',type='checkbox',id=f'k-{v["id"]}-{k}'); k+=1
            sp=S.new_tag('span')
            for c in list(li.contents): sp.append(c.extract())
            lab.append(inp); lab.append(sp); li.append(lab); li['class']='ck'
    for t in v.find_all('table'):
        n=len(t.find('tr').find_all(['th','td']))
        t['class']='stack' if n>2 else 'pair'; hs=[x.get_text() for x in t.find('tr').find_all(['th','td'])]
        for tr in t.find_all('tr')[1:]:
            for td,l in zip(tr.find_all('td'),hs):
                if n>2 and l: td['data-l']=l
for q in S.find_all(['blockquote','p']):
    if '【本版校正】' in q.get_text() and q.name=='p': q['class']='fix'
dead=[a['href'] for a in S.find_all('a',href=True) if a['href'][0]=='#' and a['href'][1:] not in ids]
assert not dead,dead; assert '§§' not in str(S)
body=str(S)

chars=sorted(set(body+R('page.html'))); cc=opencc.OpenCC('t2s'); mp={c:cc.convert(c) for c in chars if '\u4e00'<=c<='\u9fff'}
mp={k:v for k,v in mp.items() if k!=v and len(v)==1}; mp.update({'妳':'你','著':'着','藉':'借','「':'“','」':'”','『':'‘','』':'’'})
page=R('page.html').replace('%%BODY%%',body).replace('%%A%%',''.join(mp)).replace('%%B%%',''.join(mp.values()))
open('../魅力教材_易讀版.html','w',encoding='utf-8').write(page)
# ---------- Markdown 版 ----------
def mdlayout(t):
    t=re.sub(r'```mermaid.*?```',lambda m:'**'+' → '.join(re.findall(r'\[([^\]]+)\]',m.group(0)))+'**',t,flags=re.S)
    out,code=[],False
    for l in t.split('\n'):
        if l.startswith('```'): code=not code
        if not code and not l.startswith(('|','#','<','```')):
            x=re.match(r'(\s*(?:- |\d+\. |> ?)?)',l).group(1)
            pad='> ' if x.startswith('>') else ' '*len(x)
            l=spread(l).replace('<br>','  \n'+pad)
            l=re.sub(r'^(\s*)- ☐ ',r'\1- [ ] ',l)
        # 對話逐句換行
        if out and not code and re.match(r'> ?(她|你|事實|感受|故事|想像)：',l) and out[-1].startswith('>') and out[-1].strip()!='>': out[-1]=out[-1].rstrip()+'  '
        # 清單、表格前補空行
        if out and not code and out[-1].strip() and re.match(r'(- |\d+\. |\|)',l) and not re.match(r'\s*(- |\d+\. |\||>)',out[-1]) and not out[-1].startswith(' ') and '\n' not in out[-1]: out.append('')
        out.append(l)
    return re.sub(r'\n{3,}','\n\n','\n'.join(out)).strip()
g=[];tocg=[]
for m in re.finditer(r'<!-- page: (\w+) \| (.*?) \|.*?-->\n(.*?)(?=<!-- page:|\Z)',guide,re.S):
    i,ti,b=m.groups(); st=i[0]=='s' and i[1:].isdigit(); ti=names[i] if st else ti
    g.append(f'<a id="{i}"></a>\n\n## {ti}\n\n'+mdlayout(re.sub(r'(?m)^## ','### ',b))); tocg.append((st,f'- [{ti}](#{i})'))
f=[];tocf=[]
for p in re.split(r'(?m)^(?=# )',src)[2:]:
    h,b=p.split('\n',1); h=h[2:].strip()
    if h=='附錄': continue
    c=re.match(r'第 (\d+) 章',h); a=re.match(r'附錄 ([A-J])',h); part=re.match('第[一二三四五六七]部',h)
    i='ch'+c.group(1) if c else 'app'+a.group(1) if a else 'ch0' if h.startswith('第〇部') else 'end' if h.startswith('結語') else 'part'+str(len(tocf))
    pts=[]
    def grab(m): pts.extend(re.sub(r'[；。]$','',x.strip()) for x in cut(m.group(1).strip(),'；。')); return ''
    b=re.sub(r'(?m)^\*\*(?:本章小結|補充小結)\*\*：(.*)$',grab,b); b=re.sub(r'(?m)^---\s*$','',b)
    b=re.sub(r'(?m)^(#{2,4}) ',r'#\1 ',b)
    top=''
    if c and SV[int(c.group(1))]: top+='**對應：**'+'、'.join(f'[{names[s]}](#{s})' for s in SV[int(c.group(1))])+'\n\n'
    if pts: top+='### 先看重點\n\n'+'\n'.join('- '+x for x in pts)+'\n\n'
    f.append(f'<a id="{i}"></a>\n\n## {h}\n\n{top}{mdlayout(b)}'); tocf.append(('\n**' if part else '- ')+(h+'**\n' if part else f'[{h}](#{i})'))
def deep(l):
    if not l.startswith('**深入閱讀：**') : return l
    return re.sub(r'(?<![\[#])(?:第 (\d+) 章|附錄 ([A-J]))',lambda m:f'[{m.group(0)}](#{"ch"+m.group(1) if m.group(1) else "app"+m.group(2)})',l)
gt='\n'.join(deep(l) for l in '\n\n---\n\n'.join(g).split('\n'))
nt=R('build.py').split("+md(\'\'\'",1)[1].split("\'\'\')",1)[0].replace('## ','### ').replace('；對話改成聊天泡泡；流程圖改為文字步驟','；流程圖改為文字步驟')
rows='\n'.join(f'| {n} | [{STAGE[n-1]}](#s{n}) | {DO[n-1]} | {OK[n-1]} |' for n in range(1,11))
J='\n'.join
doc=f"""# 成為有魅力的男人

> 十個階段，從站穩自己到經營長久。每一步都說清楚：做什麼、怎麼說、什麼時候往前、什麼時候停。

## 全局地圖

前兩步是地基，任何時候都要回來補。後面八步按順序走；她的反應變冷，就退回上一步。

| 階段 | 名稱 | 你要做的事 | 完成的樣子 |
|---|---|---|---|
{rows}

### 魅力是相乘的，缺一項就掉很多

| 能力 | 少了它 |
|---|---|
{J(f'| {x} | {y} |' for x,y in FORM)}

### 怎麼用

1. 到[「我現在卡住了」](#stuck)找到最像你的那句。
2. 只讀那個階段，做完「這週練什麼」。
3. 勾完過關清單，再往下一步。
4. 想知道為什麼，照「深入閱讀」的章節編號看後半的原文。

## 目錄

### 第一篇　行動地圖

{J(x for s,x in tocg if s)}

**隨身工具**

{J(x for s,x in tocg if not s)}
- [本版改了什麼](#notes)

### 第二篇　完整全文

{J(tocf)}

---

# 第一篇　行動地圖

{gt}

---

<a id="notes"></a>

## 本版改了什麼

{nt.strip()}

---

# 第二篇　完整全文

{(chr(10)*2+'---'+chr(10)*2).join(f)}
"""
doc=re.sub(r'\n{3,}','\n\n',doc)
open('../魅力教材_易讀版.md','w',encoding='utf-8').write(doc)
lost=set(re.findall(r'\]\(#([\w-]+)\)',doc))-set(re.findall(r'<a id="([\w-]+)"',doc)); assert not lost,lost
print(len(page)//1024,'K chars; views',len(allv),'links',links)

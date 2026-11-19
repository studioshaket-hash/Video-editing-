import json, numpy as np, wave
T=json.load(open('tr.json'))
drop={3:[4,8,9,10],5:[4,5],8:[8,9,10,11],10:[5,6,7,8,9,10],13:[15,16,17],17:[4,5,6,7,8,9],18:'all',21:'all',25:list(range(12,24)),28:[0,1,8,9,10,11]}
fix={'נדבה':'דיבר','ימאמן':'יממן','אמית?':'עמית?','אמית,':'עמית,','אמית.':'עמית.'}
words=[]
for i,s in enumerate(T):
    for j,w in enumerate(s['words']):
        d=drop.get(i,[])
        keep = not (d=='all' or j in d)
        words.append(dict(s=w['s'],e=w['e'],w=fix.get(w['w'].strip(),w['w'].strip()),keep=keep,seg=i))
# ranges from contiguous kept words
rng=[];cur=None
for k,w in enumerate(words):
    if w['keep']:
        if cur is None: cur=[k,k]
        else: cur[1]=k
    elif cur: rng.append(cur);cur=None
if cur: rng.append(cur)
ranges=[]
for a,b in rng:
    s=words[a]['s']-0.06; e=words[b]['e']+0.08
    if a>0: s=max(s,words[a-1]['e'])
    if b+1<len(words): e=min(e,words[b+1]['s'])
    ranges.append([max(0,s),e])
# intersect with VAD speech
V=json.load(open('vad_100_50_0.5.json'))
nr=[]
for s0,e0 in ranges:
    for vs,ve in V:
        a0,b0=max(s0,vs),min(e0,ve)
        if b0-a0>0.03: nr.append([a0,b0])
# re-merge VAD gaps that bite into the start/end of a word
mr=[nr[0]]
for a0,b0 in nr[1:]:
    gs,ge=mr[-1][1],a0
    if ge-gs<0.35 and any(w['keep'] and w['s']+0.06<ge and gs<w['e']-0.06 and w['s']>gs-0.15 for w in words): mr[-1][1]=b0
    else: mr.append([a0,b0])
ranges=mr
# energy
w=wave.open('dl/audio.wav');a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(float)
f=160;n=len(a)//f;db=20*np.log10(np.sqrt((a[:n*f].reshape(n,f)**2).mean(1))+1)  # 10ms frames
db=np.convolve(db,np.ones(3)/3,'same')
C=0.2; THR=65; MINP=0.18; KEEP=0.09
pieces=[]
for s,e in ranges:
    i0,i1=int(s*100),int(e*100)
    low=db[i0:i1]<THR
    cs=s; k=0; L=len(low)
    while k<L:
        if low[k]:
            m=k
            while m<L and low[m]: m+=1
            dur=(m-k)/100
            ps=s+k/100+KEEP/2; pe=s+m/100-KEEP/2
            inword=any(w['s']+C*(w['e']-w['s'])<pe and ps<w['e']-C*(w['e']-w['s']) and (w['e']-w['s'])<1.0 for w in words)
            if dur>MINP and k>0 and m<L and not inword:
                pieces.append([cs,ps]); cs=pe
            k=m
        else: k+=1
    pieces.append([cs,e])
pieces=[p for p in pieces if p[1]-p[0]>0.02]
tot=sum(e-s for s,e in pieces)
print('ranges',len(ranges),'pieces',len(pieces),'kept %.2f'%sum(e-s for s,e in ranges),'compressed %.2f'%tot)
json.dump(dict(pieces=pieces,words=words),open('edl.json','w'),ensure_ascii=False)

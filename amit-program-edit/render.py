import json, sys, re
D=json.load(open('edl.json')); P=D['pieces']; W=D['words']
TARGET=59.8
tot=sum(e-s for s,e in P); SP=tot/TARGET
cum=[];c=0
for s,e in P: cum.append(c); c+=e-s
def m(t,start=True):
    for k,(s,e) in enumerate(P):
        if s<=t<=e: return (cum[k]+t-s)/SP
        if t<s: return cum[k]/SP if start else ((cum[k-1]+P[k-1][1]-P[k-1][0])/SP if k else 0)
    return tot/SP
kw=[dict(w,os=m(w['s'],True),oe=m(w['e'],False)) for w in W if w['keep']]
# group (manual lines)
caps=[];i=0
for line in open('lines.txt',encoding='utf8').read().split('\n'):
    if not line.strip(): continue
    n=len(line.split()); grp=kw[i:i+n]
    assert ' '.join(x['w'] for x in grp)==line.strip(), (line, ' '.join(x['w'] for x in grp))
    caps.append(grp); i+=n
assert i==len(kw)
def ts(t):
    t=max(0,t);h=int(t//3600);mm=int(t%3600//60);s=t%60
    return f"{h}:{mm:02d}:{s:05.2f}"
ev=[]
for i,cp in enumerate(caps):
    st=cp[0]['os']; en=cp[-1]['oe']+0.12
    if i+1<len(caps): en=min(max(en, caps[i+1][0]['os']) if caps[i+1][0]['os']-en<0.4 else en, caps[i+1][0]['os'])
    t=' '.join(x['w'] for x in cp)
    t=re.sub(r'[,.]$','',t)
    ev.append(f"Dialogue: 0,{ts(st)},{ts(en)},Cap,,0,0,0,,{{\\fad(40,0)}}{t}")
hdr="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Heebo ExtraBold,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,6,3,2,80,80,560,177

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open('subs.ass','w').write(hdr+'\n'.join(ev)+'\n')
# srt too
def st2(t): t=max(0,t); return f"{int(t//3600):02d}:{int(t%3600//60):02d}:{int(t%60):02d},{int(round((t%1)*1000))%1000:03d}"
srt=[]
for i,e in enumerate(ev):
    a,b=e.split(',')[1:3]
    def p(x): h,mm,s=x.split(':'); return int(h)*3600+int(mm)*60+float(s)
    srt.append(f"{i+1}\n{st2(p(a))} --> {st2(p(b))}\n{e.split('}',1)[1]}\n")
open('subs.srt','w').write('\n'.join(srt))
# filter (single-stream select)
expr='+'.join(f"between(t,{s:.4f},{e:.4f})" for s,e in P)
f=[f"[0:v]select='{expr}',setpts=N/(60*TB),setpts=PTS/{SP:.5f},fps=30,scale=1080:1920:flags=lanczos,format=yuv420p,subtitles=subs.ass:fontsdir=/root/.fonts[vo];",
   f"[0:a]aselect='{expr}',asetpts=N/SR/TB,atempo={SP:.5f},highpass=f=80,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[ao]"]
open('filter.txt','w').write('\n'.join(f))
print('speed',round(SP,4),'caps',len(caps))

import json, subprocess, os
S="/tmp/claude-0/s/682866513715/scratchpad"
SRC=f"{S}/dl/src.mp4"; B=f"{S}/build"; SFX=f"{S}/sfx"
# (src_start, src_end, zoom, fx)
segs=[(1.05,8.35,1.0,""),(10.80,12.25,1.0,""),(12.25,14.15,1.25,""),
      (20.15,22.75,1.0,""),(24.70,25.75,1.3,""),(28.38,29.22,1.65,""),
      (42.30,45.65,1.0,""),(45.65,47.30,1.35,"glitch"),
      (56.00,57.10,1.1,""),(58.70,59.55,1.0,""),
      (77.45,78.35,1.2,""),(78.95,83.05,1.0,""),
      (85.40,87.40,1.0,""),(87.40,88.75,1.2,"sad"),
      (90.18,91.55,1.5,""),(103.42,104.85,1.15,""),
      (105.45,109.45,1.0,""),(109.98,111.05,1.2,""),(129.05,130.45,1.3,"end")]
TOTAL=40.0
offs=[];t=0
for s in segs: offs.append(t); t+=s[1]-s[0]
pad=TOTAL-t; print("content",round(t,2),"pad",round(pad,2))
def o(src):  # source time -> output time
    for (a,b,_,_),off in zip(segs,offs):
        if a-0.001<=src<=b+0.001: return off+src-a
    raise ValueError(src)
# 1) render segments
files=[]
for i,(a,b,z,fx) in enumerate(segs):
    fn=f"{B}/seg{i:02d}.mp4"; files.append(fn)
    d=b-a
    vf=(f"crop=iw/{z}:ih/{z}:(iw-iw/{z})/2:(ih-ih/{z})*0.42,scale=1080:1920:flags=lanczos,fps=30,setsar=1,"
        "eq=contrast=1.06:saturation=1.12")
    if fx=="glitch": vf+=",rgbashift=rh=-14:bh=14:gv=6:enable='lt(mod(t\\,0.3)\\,0.15)',noise=alls=18:allf=t:enable='lt(t,0.5)'"
    if fx=="sad": vf+=",hue=s=0.25,colorbalance=bs=0.15:bm=0.1"
    af=f"afade=t=in:d=0.015,afade=t=out:st={d-0.02:.3f}:d=0.02"
    if fx=="end":
        vf+=f",tpad=stop_mode=clone:stop_duration={pad:.3f}"; af+=f",apad=pad_dur={pad:.3f}"
    subprocess.run(["ffmpeg","-v","error","-y","-ss",f"{a}","-i",SRC,"-t",f"{d}","-vf",vf,"-af",af,
        "-ar","48000","-ac","2","-c:v","libx264","-preset","fast","-crf","16","-pix_fmt","yuv420p","-c:a","pcm_s16le",fn.replace(".mp4",".mov")],check=True)
open(f"{B}/list.txt","w").write("".join(f"file '{f.replace('.mp4','.mov')}'\n" for f in files))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",f"{B}/list.txt","-c","copy",f"{B}/joined.mov"],check=True)

# 2) subtitles
words=[]
for s in json.load(open(f"{S}/transcript.json")):
    for w in s["words"]:
        mid=(w["s"]+w["e"])/2
        for si,(a,b,_,_) in enumerate(segs):
            if a<=mid<=b: words.append([o(max(w["s"],a)),o(min(w["e"],b)),w["w"].strip(),si]); break
fix={"טוב,":"טוב...","ש...":"ש...","אז...":"אז...","מסתבר?":"מסתבר?!"}
HL={"נורא","מושפעים","מסתבר?!","כולנו","באג","בראש","טובה","רעה","חיים","הפואנטה","מגיעה","בגוגל","please","do","anyway"}
# chunk: max 3 words, break on segment gap or punctuation
chunks=[];cur=[]
for w in words:
    w[2]=fix.get(w[2],w[2])
    if cur and (w[3]!=cur[-1][3] or w[0]-cur[-1][1]>0.4 or len(cur)>=3): chunks.append(cur);cur=[]
    cur.append(w)
    if w[2][-1:] in ",.?!" and w[2]!="טוב..." :
        chunks.append(cur);cur=[]
    if not w[2].endswith("...") : w[2]=w[2].rstrip(",.")
if cur: chunks.append(cur)
def ts(x):
    x=max(0,x);h=int(x//3600);m=int(x%3600//60);s=x%60
    return f"{h}:{m:02d}:{s:05.2f}"
ev=[]
for k,c in enumerate(chunks):
    st=c[0][0]; en=chunks[k+1][0][0] if k+1<len(chunks) and chunks[k+1][0][0]-c[-1][1]<0.6 else c[-1][1]+0.25
    en=min(en,TOTAL)
    txt=" ".join(("{\\c&H00E5FF&}"+w[2]+"{\\c&HFFFFFF&}") if w[2] in HL else w[2] for w in c)
    ev.append(f"Dialogue: 0,{ts(st)},{ts(en)},Cap,,0,0,0,,{{\\fscx70\\fscy70\\t(0,90,\\fscx108\\fscy108)\\t(90,160,\\fscx100\\fscy100)}}{txt}")
# comic stickers (top)
def stick(src_t,dur,text,col="&H00E5FF&",out=None):
    t0=out if out is not None else o(src_t)
    ev.append(f"Dialogue: 1,{ts(t0)},{ts(t0+dur)},Sticker,,0,0,0,,{{\\c{col}\\frz-6\\fscx40\\fscy40\\t(0,120,\\fscx115\\fscy115)\\t(120,200,\\fscx100\\fscy100)}}{text}")
stick(24.72,1.0,"לא כולנו ×2")
stick(28.40,0.8,"לא כולנו ×3 !!!","&H3C3CFF&")
stick(45.70,1.6,"!!! באג בראש","&H3C3CFF&")
stick(57.0,1.0,"...")
stick(82.4,0.75,"★★★★★")
stick(88.0,0.75,"★☆☆☆☆","&HD0A060&")
stick(91.0,0.6,"ב-דום-טסס")
stick(103.45,1.4,"...הפואנטה")
ass=f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Rubik Black,84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,7,4,2,70,70,520,-1
Style: Sticker,Rubik Black,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,8,5,8,60,60,230,-1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""+"\n".join(ev)+"\n"
open(f"{B}/subs.ass","w",encoding="utf-8").write(ass)

# 3) sfx: (file, output_time, volume, maxdur)
cues=[("whoosh",o(12.25)-0.12,0.7,None),("pop",o(24.70),1.0,None),("whoosh",o(28.38)-0.1,0.8,None),("pop",o(28.40),1.2,None),
      ("boing",o(45.72),0.55,1.6),("whoosh",o(58.70)-0.1,0.6,None),("whoosh",o(77.45)-0.1,0.5,None),
      ("ding",o(82.60),0.7,None),("trombone",o(87.95),0.45,2.4),("rimshot",o(91.30),0.8,None),
      ("drumroll",o(103.42),0.55,None),("cash",o(110.50),0.6,None),("laugh",o(130.10),0.45,None)]
inp=[];fil=[];lab=[]
for j,(f,t0,v,md) in enumerate(cues):
    inp+=["-i",f"{SFX}/{f}.wav"]
    tr=f"atrim=0:{md},afade=t=out:st={md-0.4}:d=0.4," if md else ""
    dl=int(t0*1000)
    fil.append(f"[{j+1}:a]{tr}volume={v},adelay={dl}|{dl}[s{j}]"); lab.append(f"[s{j}]")
fil.insert(0,"[0:a]loudnorm=I=-16:TP=-1.5:LRA=9,volume=1.0[v]")
fil.append(f"[v]{''.join(lab)}amix=inputs={len(lab)+1}:normalize=0:duration=first,afade=t=out:st={TOTAL-0.5}:d=0.5,alimiter=limit=0.95,apad[aout]")
fil.append(f"[0:v]ass={B}/subs.ass:fontsdir={S}/fonts,tpad=stop_mode=clone:stop_duration=1,fade=t=out:st={TOTAL-0.35}:d=0.35[vout]")
out=f"{B}/final.mp4"
subprocess.run(["ffmpeg","-v","error","-y","-i",f"{B}/joined.mov",*inp,"-filter_complex",";".join(fil),
  "-map","[vout]","-map","[aout]","-t",f"{TOTAL}","-c:v","libx264","-preset","slow","-crf","19","-pix_fmt","yuv420p",
  "-c:a","aac","-b:a","192k","-movflags","+faststart",out],check=True)
print("done",out)

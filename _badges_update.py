from pathlib import Path
import shutil, py_compile, json, zipfile
base=Path(r"C:\Users\Don Renato\Desktop\Supercopa Pixel Jogo")
src=base/"supercopa_pixel.py"
s=src.read_text(encoding="utf-8")
backup=base/"supercopa_pixel_pre_badges.py"
shutil.copy2(src,backup)

# Bot-specific independent cooldowns.
old='self.ai_tackle_t=0.;self.ai_dribble_t=0.;self.ai_dribble_cd=0.;self.dribble_guard=0.'
new='self.ai_tackle_t=0.;self.ai_tackle_cd=0.;self.ai_dribble_t=0.;self.ai_dribble_cd=0.;self.dribble_guard=0.'
assert s.count(old)==1
s=s.replace(old,new)
s=s.replace('if p.steal_cd<=0 and dist<43 and getattr(o,"dribble_guard",0)<=0:', 'if p.ai_tackle_cd<=0 and dist<43 and getattr(o,"dribble_guard",0)<=0:')
s=s.replace('p.steal=0.;p.steal_cd=2.15;o=p', 'p.steal=0.;p.ai_tackle_cd=2.4;p.steal_cd=2.4;o=p')
s=s.replace('actor.ai_tackle_t=max(0.,actor.ai_tackle_t-dt);actor.ai_dribble_t=max(0.,actor.ai_dribble_t-dt);actor.ai_dribble_cd=max(0.,actor.ai_dribble_cd-dt);', 'actor.ai_tackle_t=max(0.,actor.ai_tackle_t-dt);actor.ai_tackle_cd=max(0.,actor.ai_tackle_cd-dt);actor.ai_dribble_t=max(0.,actor.ai_dribble_t-dt);actor.ai_dribble_cd=max(0.,actor.ai_dribble_cd-dt);')
# AI dribble has a real cooldown and a short protection window.
s=s.replace('p.ai_dribble_t=.62;p.ai_dribble_cd=1.8;p.ai_style=', 'p.ai_dribble_t=.62;p.ai_dribble_cd=2.6;p.dribble_guard=.58;p.ai_style=')

# Persistent win count and a curated badge catalogue.
s=s.replace('"goals":0,"assists":0,"saves":0,"matches":0,"coins":500', '"goals":0,"assists":0,"saves":0,"matches":0,"wins":0,"coins":500')
old='''  def update_badges(self):
   p=self.default_profile()
   checks=[("10G",p["goals"],10),("25G",p["goals"],25),("50G",p["goals"],50),("100G",p["goals"],100),("10A",p["assists"],10),("25A",p["assists"],25),("50A",p["assists"],50),("10S",p["saves"],10),("25S",p["saves"],25),("50S",p["saves"],50),("10T",p["matches"],10),("25T",p["matches"],25),("50T",p["matches"],50),("10D",p.get("dribbles_done",0),10),("25D",p.get("dribbles_done",0),25),("50D",p.get("dribbles_done",0),50)]
   p["badges"]=[name for name,value,need in checks if value>=need]
'''
new='''  BADGE_INFO={
   "10G":("ARTILHEIRO","10 gols","gold"),"25G":("MATADOR","25 gols","gold"),"50G":("LENDÁRIO","50 gols","gold"),"100G":("GOLEADOR","100 gols","gold"),
   "10A":("GARÇOM","10 assistências","blue"),"25A":("MAESTRO","25 assistências","blue"),"50A":("PLAYMAKER","50 assistências","blue"),
   "10S":("MURALHA","10 defesas","cyan"),"25S":("PAREDÃO","25 defesas","cyan"),"50S":("GOLEIRO DE AÇO","50 defesas","cyan"),
   "10T":("DEDICADO","10 partidas","purple"),"25T":("VETERANO","25 partidas","purple"),"50T":("IMPARÁVEL","50 partidas","purple"),
   "10D":("DRIBLADOR","10 dribles","pink"),"25D":("MÁGICO","25 dribles","pink"),"50D":("REI DO DRIBLE","50 dribles","pink"),
   "1W":("PRIMEIRA VITÓRIA","vença 1 partida","green"),"10W":("CAMPEÃO","10 vitórias","green"),"25W":("DOMINANTE","25 vitórias","green"),
   "OWNER":("OWNER","criador do projeto","owner")
  }
  def update_badges(self):
   p=self.default_profile()
   checks=[("10G",p["goals"],10),("25G",p["goals"],25),("50G",p["goals"],50),("100G",p["goals"],100),
    ("10A",p["assists"],10),("25A",p["assists"],25),("50A",p["assists"],50),
    ("10S",p["saves"],10),("25S",p["saves"],25),("50S",p["saves"],50),
    ("10T",p["matches"],10),("25T",p["matches"],25),("50T",p["matches"],50),
    ("10D",p.get("dribbles_done",0),10),("25D",p.get("dribbles_done",0),25),("50D",p.get("dribbles_done",0),50),
    ("1W",p.get("wins",0),1),("10W",p.get("wins",0),10),("25W",p.get("wins",0),25)]
   earned={name for name,value,need in checks if value>=need}
   earned.update(b for b in p.get("badges",[]) if b in ("OWNER",))
   p["badges"]=sorted(earned,key=lambda b:(b!="OWNER",b))
  def draw_badge(self,x,y,code,small=False):
   c=self.c;info=self.BADGE_INFO.get(code,("CONQUISTA","", "blue"));kind=info[2]
   palettes={"gold":("#ffdf79","#a96b18","#fff2bd"),"blue":("#8bdcff","#235eaa","#d8f6ff"),
    "cyan":("#83f5ed","#187c83","#d5fffa"),"purple":("#d2a2ff","#633a9b","#f1ddff"),
    "pink":("#ff9ed1","#a63875","#ffe1f0"),"green":("#a9ef9a","#347b3e","#e1ffcf"),
    "owner":("#ffe38b","#9d3dcb","#fff8d6")}
   hi,lo,edge=palettes[kind];r=19 if small else 25
   # medal silhouette with a custom shield and layered metal rim
   c.create_polygon(x-r*.55,y+r*.35,x-r*.42,y+r*1.05,x,y+r*.78,x+r*.42,y+r*1.05,x+r*.55,y+r*.35,fill=lo,outline=edge,width=2)
   c.create_oval(x-r,y-r,x+r,y+r,fill=lo,outline=edge,width=2)
   c.create_oval(x-r*.78,y-r*.78,x+r*.78,y+r*.78,fill=hi,outline=edge,width=2)
   c.create_polygon(x,y-r*.58,x+r*.17,y-r*.12,x+r*.58,y-r*.08,x+r*.26,y+r*.18,x+r*.36,y+r*.57,x,y+r*.34,x-r*.36,y+r*.57,x-r*.26,y+r*.18,x-r*.58,y-r*.08,x-r*.17,y-r*.12,fill=edge,outline="")
   c.create_text(x,y+r*.02,text=code,font=("Arial",7 if small else 8,"bold"),fill="#17213b")
   if kind=="owner":
    c.create_text(x,y-r*.52,text="✦",font=("Arial",9,"bold"),fill="#ffffff")
   return info
'''
assert s.count(old)==1
s=s.replace(old,new)

# Award wins on match finish.
old='''    won=self.score[0]>self.score[1]
    self.add_progress(100 if won else 30,180 if won else 90)
'''
new='''    won=self.score[0]>self.score[1]
    if won:self.default_profile()["wins"]=self.default_profile().get("wins",0)+1
    self.add_progress(100 if won else 30,180 if won else 90)
'''
assert s.count(old)==1
s=s.replace(old,new)

# Profile page becomes a designed badge showcase with medal icons and labels.
old='''   elif screen=="profile":
    p=self.default_profile();self.panel(100,105,900,600,"#1b2340","#786df0")
    c.create_text(145,145,text=self.user.upper(),anchor="w",font=("Arial",22,"bold"),fill="#edf3ff")
    c.create_text(145,180,text=f"ID ÚNICO: {p['id']}     NÍVEL {p['level']}     XP {p['xp']}",anchor="w",font=("Arial",11,"bold"),fill="#7ce7ff")
    c.create_text(145,235,text=f"GOLS: {p['goals']}     ASSISTÊNCIAS: {p['assists']}     DEFESAS: {p['saves']}     PARTIDAS: {p['matches']}     DRIBLES: {p.get('dribbles_done',0)}",anchor="w",font=("Arial",11,"bold"),fill="white")
    c.create_text(145,290,text="INSÍGNIAS DESBLOQUEADAS",anchor="w",font=("Arial",13,"bold"),fill="#7ce7ff")
    badges=p.get("badges",[])
    c.create_text(145,330,text="   ".join("🏅"+b for b in badges) if badges else "Ainda sem insígnias. Chegue a 10 gols, assistências, defesas, partidas ou dribles!",anchor="w",font=("Arial",10),fill="#b8c6e8",width=690)
    c.create_text(145,410,text=f"INVENTÁRIO: {len(p['inventory'])} acessórios   |   DRIBLES: {len(p['owned_dribbles'])}",anchor="w",font=("Arial",11,"bold"),fill="white")
    c.create_window(500,545,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=38)
'''
new='''   elif screen=="profile":
    p=self.default_profile();self.update_badges();badges=p.get("badges",[])
    self.panel(62,82,938,612,"#151d36","#786df0")
    c.create_text(92,111,text="PERFIL DO JOGADOR",anchor="w",font=("Arial",19,"bold"),fill="#edf3ff")
    c.create_text(92,151,text=self.user.upper(),anchor="w",font=("Arial",21,"bold"),fill="#ffffff")
    c.create_text(92,180,text=f"ID {p['id']}   •   NÍVEL {p['level']}   •   {p['xp']} XP",anchor="w",font=("Arial",10,"bold"),fill="#7ce7ff")
    if "OWNER" in badges:
     c.create_rectangle(760,126,900,163,fill="#542c82",outline="#ffe38b",width=2)
     self.draw_badge(780,144,"OWNER",True)
     c.create_text(846,145,text="OWNER",font=("Arial",10,"bold"),fill="#fff1b8")
    c.create_rectangle(88,204,912,260,fill="#202b4c",outline="#394b78",width=1)
    stats=[("⚽",p["goals"],"GOLS"),("✦",p["assists"],"ASSIST."),("🧤",p["saves"],"DEFESAS"),("🏟",p["matches"],"JOGOS"),("🏆",p.get("wins",0),"VITÓRIAS"),("✧",p.get("dribbles_done",0),"DRIBLES")]
    for i,(ico,val,label) in enumerate(stats):
     xx=112+i*135
     c.create_text(xx,222,text=str(val),font=("Arial",13,"bold"),fill="#ffffff")
     c.create_text(xx,243,text=label,font=("Arial",8,"bold"),fill="#91a8d8")
    c.create_text(92,290,text=f"VITRINE DE INSÍGNIAS  •  {len(badges)} DESBLOQUEADAS",anchor="w",font=("Arial",13,"bold"),fill="#7ce7ff")
    c.create_line(90,305,910,305,fill="#3c4b75",width=2)
    if badges:
     for i,code in enumerate(badges):
      col=i%8;row=i//8;xx=132+col*105;yy=350+row*91
      self.draw_badge(xx,yy,code,True)
      title,desc,_=self.BADGE_INFO.get(code,(code,"Conquista","blue"))
      c.create_text(xx,yy+34,text=title,font=("Arial",7,"bold"),fill="#e9efff",width=100)
      c.create_text(xx,yy+46,text=desc,font=("Arial",6),fill="#9eafd8",width=100)
    else:
     c.create_text(500,390,text="AINDA NÃO HÁ INSÍGNIAS",font=("Arial",14,"bold"),fill="#b8c6e8")
     c.create_text(500,418,text="Faça gols, dê assistências, vença partidas e desbloqueie medalhas!",font=("Arial",9),fill="#91a8d8")
    c.create_text(92,548,text=f"INVENTÁRIO  {len(p['inventory'])} ITENS     •     DRIBLES  {len(p['owned_dribbles'])}",anchor="w",font=("Arial",10,"bold"),fill="#c5d4f3")
    c.create_window(500,584,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=34)
'''
assert s.count(old)==1
s=s.replace(old,new)

src.write_text(s,encoding="utf-8")
py_compile.compile(str(src),doraise=True)
print("COMPILE_OK",len(s.splitlines()))
# Ensure the requested badge thresholds, owner, win stat and bot cooldowns are present.
for token in ['"10G"','"1W"','"OWNER"','ai_dribble_cd=2.6','ai_tackle_cd=2.4','def draw_badge','VITRINE DE INSÍGNIAS']:
 assert token in s,token
print("STATIC_CHECKS_OK")

# Grant the OWNER badge to the user's established account, without changing credentials.
save=Path.home()/"supercopa_pixel_career.json"
data=json.loads(save.read_text(encoding="utf-8"))
account="𝔀𝓮𝓼𝓵𝓵𝓮𝔂"
assert account in data
data[account].setdefault("badges",[])
if "OWNER" not in data[account]["badges"]: data[account]["badges"].append("OWNER")
data[account]["wins"]=data[account].get("wins",0)
save.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
print("OWNER_BADGE_GRANTED",account)

# Rebuild desktop distribution.
z=Path(r"C:\Users\Don Renato\Desktop\Supercopa-Pixel-Desktop.zip")
with zipfile.ZipFile(z,"w",zipfile.ZIP_DEFLATED,compresslevel=8) as out:
 for f in base.rglob("*"):
  if not f.is_file(): continue
  rel=f.relative_to(base)
  if "__pycache__" in rel.parts or f.name.startswith("_") or f.name=="supercopa_pixel_pre_badges.py" or f.suffix==".pyc": continue
  out.write(f,rel.as_posix())
print("ZIP_OK",z.stat().st_size)

import tkinter as tk, math, random, json, time
from pathlib import Path
BASE=Path(__file__).parent; AS=BASE/"assets"; SAVE=Path.home()/"supercopa_pixel_career.json"
W,H=1000,650
TEAMS=["Flamengo","Palmeiras","São Paulo","Corinthians","Santos","Vasco","Botafogo","Fluminense","Grêmio","Internacional","Atlético-MG","Cruzeiro","Bahia","Fortaleza","Sport","Ceará","Vitória","Athletico-PR","Bragantino","Goiás"]
TEAM_COLORS={
 "Flamengo":("#c8102e","#111111"),"Palmeiras":("#087a45","#ffffff"),"São Paulo":("#ffffff","#d71920"),
 "Corinthians":("#ffffff","#111111"),"Santos":("#ffffff","#111111"),"Vasco":("#ffffff","#111111"),
 "Botafogo":("#111111","#ffffff"),"Fluminense":("#7a1530","#16834a"),"Grêmio":("#1595d3","#111111"),
 "Internacional":("#d71920","#ffffff"),"Atlético-MG":("#111111","#ffffff"),"Cruzeiro":("#0755a5","#ffffff"),
 "Bahia":("#0755a5","#d71920"),"Fortaleza":("#0755a5","#d71920"),"Sport":("#d71920","#111111"),
 "Ceará":("#111111","#ffffff"),"Vitória":("#d71920","#111111"),"Athletico-PR":("#111111","#d71920"),
 "Bragantino":("#ffffff","#d71920"),"Goiás":("#087a45","#ffffff")}
TEAM_ABBR={"Flamengo":"FLA","Palmeiras":"PAL","São Paulo":"SPFC","Corinthians":"SCCP","Santos":"SAN","Vasco":"VAS","Botafogo":"BOT","Fluminense":"FLU","Grêmio":"GRE","Internacional":"INT","Atlético-MG":"CAM","Cruzeiro":"CRU","Bahia":"BAH","Fortaleza":"FOR","Sport":"SPT","Ceará":"CEA","Vitória":"VIT","Athletico-PR":"CAP","Bragantino":"RBB","Goiás":"GOI"}
class Player:
 def __init__(self,t,x,y,r): self.t=t;self.x=x;self.y=y;self.vx=0.;self.vy=0.;self.r=r;self.gk=r==0;self.cd=0.;self.st=1.;self.steal=0.;self.steal_cd=0.
class Game:
 def __init__(self,root):
  self.root=root;root.title("SUPER COPA PIXEL FOOTBALL");root.geometry("1000x650");root.resizable(False,False);root.configure(bg="#101810")
  self.c=tk.Canvas(root,width=W,height=H,highlightthickness=0,bg="#101810");self.c.pack()
  self.keys=set();self.mouse=(850,325);self.running=False;self.paused=False;self.last=time.perf_counter();self.user="";self.profiles={};self.load()
  self.img={}
  for k,f in {"login":"login_bg.png","ball":"ball.png","pitch":"pitch.png","sheet":"players_sheet.png","play":"play_banner.png","pblue0":"player_blue_0.png","pred0":"player_red_0.png","pblue1":"player_blue_1.png","pred1":"player_red_1.png","pblue2":"player_blue_2.png","pred2":"player_red_2.png","pblue3":"player_blue_3.png","pred3":"player_red_3.png","blue_frames":[f"player_blue_{i}.png" for i in range(4)],"red_frames":[f"player_red_{i}.png" for i in range(4)],"balls":[f"ball_{i}.png" for i in range(4)]}.items():
   try:
    if isinstance(f,list):self.img[k]=[tk.PhotoImage(file=AS/name) for name in f]
    else:self.img[k]=tk.PhotoImage(file=AS/f)
   except Exception as e:print("Asset:",f,e)
  self.team_imgs={}
  for team in TEAMS:
   fn=team.replace("ã","a").replace("á","a").replace("é","e").replace("ó","o").replace("í","i").replace("ç","c").replace("-","_").replace(" ","_").lower()+".png"
   try:self.team_imgs[team]=tk.PhotoImage(file=AS/"teams"/fn)
   except Exception as e:print("Team crest:",team,e)
  self.c.bind("<Motion>",lambda e:setattr(self,"mouse",(e.x,e.y)))
  self.c.bind("<ButtonPress-1>",self.press);self.c.bind("<ButtonRelease-1>",self.release);self.c.bind("<Button-3>",self.passing)
  root.bind("<KeyPress>",self.down);root.bind("<KeyRelease>",lambda e:self.keys.discard(e.keysym.lower()))
  self.menu("login");self.tick()
 def load(self):
  try:self.profiles=json.loads(SAVE.read_text(encoding="utf8"))
  except:self.profiles={}
 def save(self):
  try:SAVE.write_text(json.dumps(self.profiles,ensure_ascii=False,indent=2),encoding="utf8")
  except:pass
 def stats(self):return self.profiles.setdefault(self.user,{"goals":0,"assists":0,"saves":0,"matches":0})
 def panel(self,x1,y1,x2,y2,fill="#101a18",outline="#718b68"):
  self.c.create_rectangle(x1,y1,x2,y2,fill=fill,outline=outline,width=2)
 def clear_widgets(self):
  for w in self.root.winfo_children():
   if w is not self.c:w.destroy()
 def menu(self,screen):
  self.clear_widgets();self.running=False;self.screen=screen;c=self.c;c.delete("all")
  if screen=="login":
   if "login" in self.img:c.create_image(0,0,image=self.img["login"],anchor="nw")
   c.create_rectangle(0,0,W,H,fill="#07130c",stipple="gray50",outline="")
   c.create_rectangle(0,0,W,92,fill="#0b1712",outline="#a3c26b",width=2)
   c.create_text(42,27,text="SC",anchor="w",font=("Arial",13,"bold"),fill="#d8f37a")
   c.create_text(42,60,text="SUPER COPA",anchor="w",font=("Arial",30,"bold"),fill="white")
   c.create_text(957,48,text="PIXEL FOOTBALL  /  DESKTOP",anchor="e",font=("Arial",10,"bold"),fill="#d8f37a")
   self.panel(285,145,715,570,"#101c17","#d9f36b")
   c.create_rectangle(293,153,707,562,outline="#3d6243",width=2)
   c.create_rectangle(285,145,715,151,fill="#d9f36b",outline="")
   c.create_text(500,248,text="PLAYER LOGIN",font=("Arial",9,"bold"),fill="#7eaa61")
   c.create_text(500,184,text="SUPER COPA  â€¢  PIXEL FOOTBALL",font=("Arial",21,"bold"),fill="#e9f7d1")
   c.create_text(500,218,text="Entre com seu nome e entre em campo",font=("Arial",11),fill="#b5c7ad")
   c.create_text(500,280,text="NOME DO JOGADOR",font=("Arial",10,"bold"),fill="#d8f37a")
   self.entry=tk.Entry(self.root,font=("Arial",18,"bold"),justify="center",bg="#24372d",fg="white",insertbackground="white",relief="flat")
   c.create_window(500,320,window=self.entry,width=300,height=42)
   c.create_window(500,390,window=self.btn("ENTRAR NO JOGO",self.enter),width=240,height=48)
   if "sheet" in self.img:c.create_image(500,500,image=self.img["sheet"])
   c.create_text(500,600,text="CARREIRA LOCAL  â€¢  SEUS DADOS FICAM SALVOS NO PC",font=("Arial",9,"bold"),fill="#d2e3c1")
  elif screen=="lobby":
   c.create_rectangle(0,0,W,H,fill="#0b1511",outline="")
   for yy in range(88,650,44):
    c.create_rectangle(0,yy,W,yy+21,fill="#101f17" if (yy//44)%2 else "#0d1a14",outline="")
   c.create_rectangle(0,0,W,84,fill="#17271e",outline="#a6ce64",width=2)
   c.create_rectangle(12,96,988,638,outline="#314b35",width=2)
   c.create_rectangle(22,104,978,630,outline="#1d3325",width=1)
   c.create_text(30,38,text="SUPER COPA",anchor="w",font=("Arial",25,"bold"),fill="#d9f36b")
   c.create_text(965,38,text="LOBBY  /  PERFIL",anchor="e",font=("Arial",10,"bold"),fill="#c4d7b1")
   c.create_text(48,120,text="OLÃ, "+self.user.upper(),anchor="w",font=("Arial",20,"bold"),fill="white")
   c.create_text(48,151,text="Sua carreira. Seu time. Sua histÃ³ria.",anchor="w",font=("Arial",11),fill="#afc1a4")
   s=self.stats()
   for i,(label,val) in enumerate([("GOLS",s["goals"]),("ASSISTÃŠNCIAS",s["assists"]),("DEFESAS",s["saves"]),("PARTIDAS",s["matches"])]):
    x=50+i*150;self.panel(x,185,x+130,260,"#1b2c21","#557348");c.create_text(x+65,208,text=str(val),font=("Arial",23,"bold"),fill="#e4f67b");c.create_text(x+65,239,text=label,font=("Arial",9,"bold"),fill="#b6c9a9")
   self.panel(50,290,950,595,"#14251b","#91b95e")
   c.create_rectangle(58,298,942,587,outline="#344f35",width=1)
   c.create_text(75,320,text="ESCOLHA OS TIMES",anchor="w",font=("Arial",15,"bold"),fill="#e7f3d8")
   c.create_text(75,355,text="AZUL",anchor="w",font=("Arial",9,"bold"),fill="#5db6ff")
   c.create_text(530,355,text="VERMELHO",anchor="w",font=("Arial",9,"bold"),fill="#ff7777")
   self.blue=tk.StringVar(value="Flamengo");self.red=tk.StringVar(value="Palmeiras")
   tk.OptionMenu(self.root,self.blue,*TEAMS).place(x=75,y=370,width=190,height=32)
   tk.OptionMenu(self.root,self.red,*TEAMS).place(x=530,y=370,width=190,height=32)
   self.blue_badge=c.create_image(330,438,image=self.team_imgs.get(self.blue.get(),""))
   self.red_badge=c.create_image(785,438,image=self.team_imgs.get(self.red.get(),""))
   self.blue.trace_add("write",lambda *_:self.update_team_badges())
   self.red.trace_add("write",lambda *_:self.update_team_badges())
   c.create_text(500,580,text="20 CLUBES BRASILEIROS  â€¢  ESCOLHA SEU CONFRONTO",font=("Arial",9,"bold"),fill="#d3e6bd")
   self.panel(695,215,950,425,"#111b13","#d9f36b")
   c.create_rectangle(701,221,944,419,outline="#496a3c",width=1)
   c.create_image(822,293,image=self.img["play"])
   c.create_text(822,369,text="ESCOLHA SEU TIME E JOGUE",font=("Arial",9,"bold"),fill="#e6f2d1")
   c.create_window(822,397,window=self.btn("▶  PLAY / JOGAR",self.start),width=174,height=38)
   c.create_window(820,445,window=self.btn("TROCAR CONTA",lambda:self.menu("login")),width=170,height=36)
 def update_team_badges(self):
  if not hasattr(self,"blue_badge"):return
  self.c.itemconfigure(self.blue_badge,image=self.team_imgs.get(self.blue.get(),""))
  self.c.itemconfigure(self.red_badge,image=self.team_imgs.get(self.red.get(),""))
 def btn(self,t,fn):return tk.Button(self.root,text=t,command=fn,font=("Arial",11,"bold"),bg="#d9f36b",fg="#152016",activebackground="#efffa9",relief="flat",cursor="hand2")
 def enter(self):
  n=self.entry.get().strip()[:16]
  if n:self.user=n;self.stats();self.menu("lobby")
 def start(self):
  self.clear_widgets();self.c.delete("all");self.score=[0,0];self.clock=180.;self.charge=0.;self.charging=False;self.toast="";self.toast_t=0;self.tackle_cd=0.;self.dribble_cd=0.;self.slide_t=0.;self.dribble_t=0.;self.slide_dir=(1.,0.);self.anim_t=0.;self.goal_t=0.;self.goal_team=0;self.goal_scorer=""
  self.ps=[];spots=[[(105,325),(280,205),(280,445),(455,245),(455,405)],[(895,325),(720,205),(720,445),(545,245),(545,405)]]
  for t in (0,1):
   for r,(x,y) in enumerate(spots[t]):self.ps.append(Player(t,x,y,r))
  self.active=3;self.ball={"x":474.,"y":245.,"vx":0.,"vy":0.,"o":self.ps[3]};self.lasttouch=self.ps[3];self.lastpass=None;self.running=True;self.paused=False;self.last=time.perf_counter()
 def press(self,e):
  if self.running and not self.paused:
   if 810<=e.x<=980 and 565<=e.y<=605:
    self.request_ball();return
   self.charging=True;self.charge=0
 def release(self,e):
  if self.running and self.charging and not self.paused:self.charging=False;self.shoot()
 def passing(self,e):
  if not self.running or self.paused:return
  p=self.ps[self.active]
  if self.ball["o"] is not p:return
  x,y=self.aim(p);mates=[q for q in self.ps if q.t==p.t and q is not p and not q.gk]
  if mates:
   q=max(mates,key=lambda z:(z.x-p.x)*x+(z.y-p.y)*y);self.lastpass=p;self.kick(p,q.x-p.x,q.y-p.y,450)
 def down(self,e):
  k=e.keysym.lower();self.keys.add(k)
  if k=="escape" and self.running:self.paused=not self.paused;self.last=time.perf_counter()
  elif k=="tab" and self.running:self.switch()
  elif k=="e" and self.running:self.tackle()
  elif k=="q" and self.running:self.dribble()
  elif k=="c" and self.running and not self.paused:self.request_ball()
 def aim(self,p):
  x=self.mouse[0]-p.x;y=self.mouse[1]-p.y;n=math.hypot(x,y) or 1
  return (x/n,y/n) if n>8 else ((1 if p.t==0 else -1),0)
 def kick(self,p,dx,dy,power):
  b=self.ball;n=math.hypot(dx,dy) or 1;dx/=n;dy/=n;b.update(x=p.x+dx*23,y=p.y+dy*23,o=None,vx=dx*power,vy=dy*power);self.lasttouch=p
 def request_ball(self):
  if not self.running or self.paused:return
  p=self.ps[self.active];holder=self.ball["o"]
  if holder is p:
   self.toast="VOCE JA ESTA COM A BOLA";self.toast_t=.7;return
  teammates=[q for q in self.ps if q.t==p.t and q is not p and not q.gk]
  if holder in teammates:
   self.lastpass=holder
   self.kick(holder,p.x-holder.x,p.y-holder.y,430)
   self.toast="PEDIU A BOLA! PASSE RECEBIDO";self.toast_t=1.0
  elif holder is None:
   self.toast="PEDIU A BOLA! VA ATE ELA";self.toast_t=.8
  else:
   self.toast="PEDIU A BOLA! SE MOVIMENTE PARA RECEBER";self.toast_t=.9
 def shoot(self):
  p=self.ps[self.active]
  if self.ball["o"] is p:
   x,y=self.aim(p);self.kick(p,x,y,360+min(650,self.charge*520))
 def switch(self):
  opts=[p for p in self.ps if p.t==0 and not p.gk];self.active=self.ps.index(min(opts,key=lambda p:math.hypot(p.x-self.ball["x"],p.y-self.ball["y"])))
 def tackle(self):
  if self.tackle_cd>0:return
  self.tackle_cd=2.0;self.slide_t=.42
  p=self.ps[self.active]
  foes=[q for q in self.ps if q.t!=p.t and not q.gk]
  q=min(foes,key=lambda z:math.hypot(z.x-p.x,z.y-p.y))
  dx=q.x-p.x;dy=q.y-p.y;n=math.hypot(dx,dy) or 1
  self.slide_dir=(dx/n,dy/n);p.vx+=dx/n*390;p.vy+=dy/n*390
  if n<61 and (self.ball["o"] is q or (self.ball["o"] is None and math.hypot(q.x-self.ball["x"],q.y-self.ball["y"])<35)):
   self.ball.update(o=p,vx=0,vy=0);self.lasttouch=p;self.lastpass=None
   self.toast="CARRINHO! BOLA RECUPERADA";self.toast_t=1.1
  else:
   self.toast="CARRINHO!";self.toast_t=.55
 def dribble(self):
  if self.dribble_cd>0:return
  p=self.ps[self.active]
  if self.ball["o"] is not p:
   self.toast="PEGUE A BOLA PARA DRIBLAR";self.toast_t=.65;return
  x=("d" in self.keys or "right" in self.keys)-("a" in self.keys or "left" in self.keys)
  y=("s" in self.keys or "down" in self.keys)-("w" in self.keys or "up" in self.keys)
  if not x and not y:x,y=self.aim(p)
  n=math.hypot(x,y) or 1;x/=n;y/=n
  self.dribble_cd=1.35;self.dribble_t=.42;p.vx+=x*260;p.vy+=y*260
  self.ball["x"]=p.x+x*27;self.ball["y"]=p.y+y*27
  self.toast="DRIBLE!";self.toast_t=.55
 def home(self,p):
  a=[(105,325),(280,205),(280,445),(455,245),(455,405)][p.r];return (1000-a[0],a[1]) if p.t else a
 def steer(self,p,x,y,s,dt):
  dx=x-p.x;dy=y-p.y;n=math.hypot(dx,dy) or 1;p.vx+=(dx/n*s-p.vx)*min(1,dt*5);p.vy+=(dy/n*s-p.vy)*min(1,dt*5)
 def ai(self,dt):
  b=self.ball;o=b["o"]
  for p in self.ps:
   if p is self.ps[self.active]:continue
   if p.gk:
    # Posicionamento e antecipacao de chute dentro da pequena area.
    goal_x=105 if p.t==0 else 895
    attacking=(b["vx"]< -35 if p.t==0 else b["vx"]>35)
    own_half=(b["x"]<500 if p.t==0 else b["x"]>500)
    tx=goal_x+(max(-18,min(18,(b["x"]-goal_x)*.10)) if own_half else 0)
    predicted_y=b["y"]
    if attacking and abs(b["vx"])>1:
     travel=abs((goal_x-b["x"])/b["vx"])
     predicted_y+=b["vy"]*min(.42,travel)
    ty=max(245,min(405,predicted_y));speed=265 if attacking else 205
   elif o is p:
    tx=p.x+(170 if p.t==0 else -170);ty=325+(325-p.y)*.18;speed=180
    if (p.t==1 and p.x<410) or (p.t==0 and p.x>590):
     self.kick(p,1 if p.t==0 else -1,325-p.y,500);continue
   elif o is not None and o.t!=p.t:
    defenders=[q for q in self.ps if q.t==p.t and not q.gk]
    pres=min(defenders,key=lambda q:math.hypot(q.x-o.x,q.y-o.y))
    if p is pres:
     tx,ty=o.x,o.y;speed=285
     dist=math.hypot(o.x-p.x,o.y-p.y)
     if p.steal_cd<=0 and dist<34:
      p.steal+=dt
      if p.steal>=0.34:
       b.update(o=p,vx=0.,vy=0.);self.lasttouch=p;self.lastpass=None
       self.toast="ROUBADA DE BOLA!";self.toast_t=.9;p.steal=0.;p.steal_cd=2.;o=p
     else:p.steal=0.
    else:
     tx,ty=self.home(p);tx+=(o.x-500)*.08;ty+=(o.y-325)*.12;speed=175
   elif o is None:
    team=[q for q in self.ps if q.t==p.t and not q.gk]
    pres=min(team,key=lambda q:math.hypot(q.x-b["x"],q.y-b["y"]))
    if p is pres:tx,ty=b["x"],b["y"];speed=245
    else:tx,ty=self.home(p);tx+=(b["x"]-500)*.18;ty+=(b["y"]-325)*.12;speed=150
   else:
    tx,ty=self.home(p);tx+=65 if p.t==0 else -65;ty+=(o.y-325)*.25;speed=165
   self.steer(p,tx,ty,speed,dt)
 def goal(self,t):
  self.score[t]+=1
  self.goal_team=t
  self.goal_scorer=self.user if t==0 and self.lasttouch and self.lasttouch.t==0 else (self.blue.get() if t==0 else self.red.get())
  self.goal_t=3.0
  if t==0:
   s=self.stats()
   if self.lasttouch and self.lasttouch.t==0:s["goals"]+=1
   if self.lastpass and self.lastpass.t==0 and self.lastpass is not self.lasttouch:s["assists"]+=1
   self.save()
  self.toast="GOOOOOOL!"
  self.toast_t=1.4
  self.ball.update(x=474.,y=245.,vx=0.,vy=0.,o=self.ps[3])
  self.lasttouch=self.ps[3]
  self.lastpass=None
 def update(self,dt):
  if not self.running or self.paused:return
  self.clock-=dt;self.anim_t+=dt;self.goal_t=max(0.,self.goal_t-dt);self.tackle_cd=max(0.,self.tackle_cd-dt);self.dribble_cd=max(0.,self.dribble_cd-dt);self.slide_t=max(0.,self.slide_t-dt);self.dribble_t=max(0.,self.dribble_t-dt)
  if self.clock<=0:
   self.running=False;s=self.stats();s["matches"]+=1;self.save();self.menu("lobby");return
  if self.charging:self.charge=min(1.2,self.charge+dt)
  p=self.ps[self.active];x=("d" in self.keys or "right" in self.keys)-("a" in self.keys or "left" in self.keys);y=("s" in self.keys or "down" in self.keys)-("w" in self.keys or "up" in self.keys);n=math.hypot(x,y) or 1
  sprint=1.5 if ("shift_l" in self.keys or "shift_r" in self.keys) and p.st>0 else 1;p.st=max(0,min(1,p.st+(-.25 if sprint>1 else .12)*dt))
  self.steer(p,p.x+x/n*100,p.y+y/n*100,225*sprint,dt) if x or y else self.steer(p,p.x,p.y,0,dt);self.ai(dt)
  for q in self.ps:
   q.x+=q.vx*dt;q.y+=q.vy*dt;q.vx*=.86**(dt*60);q.vy*=.86**(dt*60);q.cd=max(0,q.cd-dt);q.steal_cd=max(0.,q.steal_cd-dt);q.x=max(83,min(917,q.x));q.y=max(93,min(557,q.y))
  for i,a in enumerate(self.ps):
   for z in self.ps[i+1:]:
    dx=z.x-a.x;dy=z.y-a.y;d=math.hypot(dx,dy)
    if d<30:
     if d<.01:dx=1;d=1
     push=(30-d)/2;a.x-=dx/d*push;a.y-=dy/d*push;z.x+=dx/d*push;z.y+=dy/d*push
  b=self.ball
  if b["o"]:
   o=b["o"];b["x"]=o.x+(19 if o.t==0 else -19);b["y"]=o.y+max(-5,min(5,o.vy*.035));b["vx"]=o.vx;b["vy"]=o.vy
  else:
   b["x"]+=b["vx"]*dt;b["y"]+=b["vy"]*dt;b["vx"]*=.988**(dt*60);b["vy"]*=.988**(dt*60)
   if b["y"]<84 or b["y"]>566:b["y"]=max(84,min(566,b["y"]));b["vy"]*=-.72
   keep=min([q for q in self.ps if q.gk],key=lambda q:math.hypot(q.x-b["x"],q.y-b["y"]))
   keeper_dist=math.hypot(keep.x-b["x"],keep.y-b["y"])
   toward=(b["vx"]<0 if keep.t==0 else b["vx"]>0)
   if keeper_dist<34 and toward:
    if keep.t==0:self.stats()["saves"]+=1;self.save()
    shot_speed=math.hypot(b["vx"],b["vy"])
    if shot_speed<250:b.update(o=keep,vx=0.,vy=0.)
    else:
     side=1 if b["y"]<keep.y else -1
     b["vx"]=(1 if keep.t==0 else -1)*min(300,max(155,shot_speed*.42))
     b["vy"]=side*min(360,max(170,abs(b["vy"])*.55+130))
     b["x"]=keep.x+(26 if keep.t==0 else -26);b["y"]=max(95,min(555,b["y"]));b["o"]=None
     self.toast="DEFESA DO GOLEIRO!";self.toast_t=.8
   else:
    near=[q for q in self.ps if not q.gk and math.hypot(q.x-b["x"],q.y-b["y"])<20]
    if near:
     q=min(near,key=lambda q:math.hypot(q.x-b["x"],q.y-b["y"]));b.update(o=q,vx=0,vy=0)
     if q is not self.lasttouch and q.t==self.lasttouch.t:self.lastpass=self.lasttouch
     self.lasttouch=q
  if b["x"]<65 and abs(b["y"]-325)<70:self.goal(1)
  elif b["x"]>935 and abs(b["y"]-325)<70:self.goal(0)
  self.toast_t=max(0,self.toast_t-dt)
 def draw(self):
  c=self.c;c.delete("all")
  if "pitch" in self.img:c.create_image(0,0,image=self.img["pitch"],anchor="nw")
  else:c.create_rectangle(0,0,W,H,fill="#287b45",outline="")
  # The supplied usar3 texture already contains the complete pitch markings.
  c.create_rectangle(8,286,34,364,fill="#eee9d5",outline="#f5f0dc",width=2);c.create_rectangle(966,286,992,364,fill="#eee9d5",outline="#f5f0dc",width=2)
  for q in sorted(self.ps,key=lambda a:a.y):
   frames=self.img.get("blue_frames" if q.t==0 else "red_frames")
   moving=math.hypot(q.vx,q.vy)>22
   frame=int(self.anim_t*11)%4 if moving else 1
   sprite=frames[frame] if frames else self.img.get("pblue" if q.t==0 else "pred")
   bob=(1 if moving and frame in (0,2) else 0)
   if q is self.ps[self.active] and self.slide_t>0:
    dx,dy=self.slide_dir
    c.create_line(q.x-dx*42,q.y-dy*42,q.x-dx*12,q.y-dy*12,fill="#fff0a0",width=9,capstyle="round")
    c.create_line(q.x-dx*34-dy*5,q.y-dy*34+dx*5,q.x-dx*8-dy*5,q.y-dy*8+dx*5,fill="#d8f36b",width=3)
    c.create_oval(q.x-18,q.y+8,q.x+18,q.y+18,fill="#d7e7b4",outline="#263d25",width=2)
   if q is self.ps[self.active] and self.dribble_t>0:
    c.create_line(q.x-18,q.y+17,q.x+18,q.y+17,fill="#ffe36b",width=3)
    c.create_text(q.x,q.y-34,text="✦",font=("Arial",16,"bold"),fill="#fff09a")
   if sprite:c.create_image(q.x,q.y-2-bob,image=sprite)
   else:
    col="#35a9ff" if q.t==0 else "#f04f60"
    c.create_oval(q.x-10,q.y-15,q.x+10,q.y+12,fill=col,outline="#152019",width=2)
   if q.gk:c.create_oval(q.x-5,q.y-5,q.x+5,q.y+5,outline="#f0d44d",width=2)
   if q is self.ps[self.active]:c.create_oval(q.x-19,q.y-25,q.x+19,q.y+25,outline="#f3ff83",width=2)
  # Mira de chute: linha de direção e retícula pixelada no ponto escolhido
  shooter=self.ps[self.active]
  if self.ball["o"] is shooter:
   ax,ay=self.aim(shooter);mx,my=self.mouse
   dist=min(260,math.hypot(mx-shooter.x,my-shooter.y))
   tx,ty=shooter.x+ax*dist,shooter.y+ay*dist
   c.create_line(shooter.x+ax*20,shooter.y+ay*20,tx,ty,fill="#f5f4a4" if self.charging else "#d8f36b",width=3 if self.charging else 2,dash=(5,4))
   rr=12+(int(self.charge*5)%5 if self.charging else 0)
   c.create_oval(tx-rr,ty-rr,tx+rr,ty+rr,outline="#fff49a",width=2)
   c.create_line(tx-19,ty,tx-7,ty,fill="white",width=2);c.create_line(tx+7,ty,tx+19,ty,fill="white",width=2)
   c.create_line(tx,ty-19,tx,ty-7,fill="white",width=2);c.create_line(tx,ty+7,tx,ty+19,fill="white",width=2)
  b=self.ball
  balls=self.img.get("balls")
  if balls:c.create_image(b["x"],b["y"],image=balls[int(self.anim_t*13)%4] if math.hypot(b["vx"],b["vy"])>25 else balls[0])
  elif "ball" in self.img:c.create_image(b["x"],b["y"],image=self.img["ball"])
  else:c.create_oval(b["x"]-9,b["y"]-9,b["x"]+9,b["y"]+9,fill="white")
  c.create_rectangle(0,0,W,67,fill="#101a17",outline="#b1ce77",width=2)
  if self.team_imgs.get(self.blue.get()):c.create_image(24,32,image=self.team_imgs[self.blue.get()])
  c.create_text(54,25,text=self.blue.get().upper(),anchor="w",font=("Arial",12,"bold"),fill="#70c4ff")
  c.create_text(500,25,text=f"{self.score[0]}  -  {self.score[1]}",font=("Arial",23,"bold"),fill="white")
  c.create_text(946,25,text=self.red.get().upper(),anchor="e",font=("Arial",12,"bold"),fill="#ff8585")
  if self.team_imgs.get(self.red.get()):c.create_image(976,32,image=self.team_imgs[self.red.get()])
  c.create_text(500,52,text=f"{int(self.clock//60):02d}:{int(self.clock%60):02d}",font=("Arial",11,"bold"),fill="#e1f2bf")
  c.create_rectangle(0,610,W,650,fill="#101a17",outline="#8da85f")
  c.create_text(350,630,text="WASD MOVER  â€¢  CLIQUE: CHUTE  â€¢  DIREITO: PASSE  â€¢  E CARRINHO  â€¢  Q DRIBLE  â€¢  SHIFT CORRER",font=("Arial",8,"bold"),fill="#e2f1d0",anchor="w")
  c.create_rectangle(810,565,980,605,fill="#d9f36b",outline="#f3ffc0",width=3)
  c.create_text(895,585,text="PEDIR A BOLA  [C]",font=("Arial",10,"bold"),fill="#142016")
  ttxt=f"E CARRINHO {self.tackle_cd:.1f}s" if self.tackle_cd>0 else "E CARRINHO OK"
  dtxt=f"Q DRIBLE {self.dribble_cd:.1f}s" if self.dribble_cd>0 else "Q DRIBLE OK"
  c.create_text(965,621,text=ttxt,font=("Arial",9,"bold"),fill="#ffcf69" if self.tackle_cd>0 else "#c8f27a",anchor="e")
  c.create_text(965,640,text=dtxt,font=("Arial",9,"bold"),fill="#ffcf69" if self.dribble_cd>0 else "#c8f27a",anchor="e")
  if self.charging:c.create_rectangle(420,585,580,596,fill="#253c2c",outline="white");c.create_rectangle(422,587,422+min(156,self.charge/1.2*156),594,fill="#d9f36b",outline="")
  if self.goal_t>0:
   pulse=1+0.045*math.sin(self.anim_t*13)
   c.create_rectangle(105,155,895,470,fill="#07130c",outline="#e3f47c",width=5)
   c.create_rectangle(115,165,885,460,outline="#5b824a",width=2)
   label="GOOOOOOOOOOLLLLLLL!"
   c.create_text(500,220,text=label,font=("Arial",int(34*pulse),"bold"),fill="#f2ff9b")
   team=self.blue.get() if self.goal_team==0 else self.red.get()
   icon=self.team_imgs.get(team)
   if icon:c.create_image(500,315,image=icon)
   c.create_text(500,395,text=("DE "+self.goal_scorer.upper()) if self.goal_team==0 else ("GOL DO "+team.upper()),font=("Arial",20,"bold"),fill="white")
   c.create_text(500,435,text=f"{self.blue.get().upper()}  {self.score[0]}  x  {self.score[1]}  {self.red.get().upper()}",font=("Arial",13,"bold"),fill="#d8f36b")
  if self.paused:c.create_rectangle(0,0,W,H,fill="#07110d",stipple="gray50",outline="");c.create_text(500,300,text="PAUSADO  â€¢  ESC PARA VOLTAR",font=("Arial",25,"bold"),fill="#e5f5a0")
  if self.toast_t:c.create_text(500,110,text=self.toast,font=("Arial",25,"bold"),fill="#f4ffb5")
 def tick(self):
  now=time.perf_counter();dt=min(.04,now-self.last);self.last=now
  if self.running and not self.paused:self.update(dt)
  if self.running:self.draw()
  self.root.after(16,self.tick)
if __name__=="__main__":
 root=tk.Tk();Game(root);root.mainloop()


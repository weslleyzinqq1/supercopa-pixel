import tkinter as tk, math, random, json, time, hashlib, os, uuid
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
 def __init__(self,t,x,y,r): self.t=t;self.x=x;self.y=y;self.vx=0.;self.vy=0.;self.r=r;self.gk=r==0;self.cd=0.;self.st=1.;self.steal=0.;self.steal_cd=0.;self.ai_tackle_t=0.;self.ai_tackle_cd=0.;self.ai_dribble_t=0.;self.ai_dribble_cd=0.;self.dribble_guard=0.;self.ai_style="Pedalada";self.slide_dir=(1.,0.)
class Game:
 def __init__(self,root):
  self.root=root;root.title("SUPER COPA PIXEL FOOTBALL");root.geometry("1000x650");root.resizable(False,False);root.configure(bg="#101426")
  self.c=tk.Canvas(root,width=W,height=H,highlightthickness=0,bg="#101426");self.c.pack()
  self.keys=set();self.mouse=(850,325);self.running=False;self.paused=False;self.last=time.perf_counter();self.user="";self.profiles={};self.load()
  self.img={}
  for k,f in {"login":"login_bg.png","ball":"ball.png","pitch":"pitch.png","sheet":"players_sheet.png","play":"play_banner.png","pblue0":"player_blue_0.png","pred0":"player_red_0.png","pblue1":"player_blue_1.png","pred1":"player_red_1.png","pblue2":"player_blue_2.png","pred2":"player_red_2.png","pblue3":"player_blue_3.png","pred3":"player_red_3.png","blue_frames":[f"player_blue_{i}.png" for i in range(4)],"red_frames":[f"player_red_{i}.png" for i in range(4)],"balls":[f"ball_{i}.png" for i in range(4)]}.items():
   try:
    if isinstance(f,list):self.img[k]=[tk.PhotoImage(file=AS/name) for name in f]
    else:self.img[k]=tk.PhotoImage(file=AS/f)
   except Exception as e:print("Asset:",f,e)
  self.acc_imgs={}
  for i,name in enumerate(self.ACCESSORIES):
   try:self.acc_imgs[name]=tk.PhotoImage(file=AS/"accessories"/f"acc_{i:02d}.png")
   except Exception as e:print("Accessory asset:",name,e)
  self.acc_match_imgs={};self.acc_preview_imgs={}
  for i,name in enumerate(self.ACCESSORIES):
   try:self.acc_match_imgs[name]=tk.PhotoImage(file=AS/"accessories_match"/f"acc_{i:02d}.png")
   except Exception as e:print("Accessory match asset:",name,e)
   try:self.acc_preview_imgs[name]=tk.PhotoImage(file=AS/"accessories_preview"/f"acc_{i:02d}.png")
   except Exception as e:print("Accessory preview asset:",name,e)
  self.hair_imgs={}
  for i,name in enumerate(self.HAIRS):
   try:self.hair_imgs[name]=tk.PhotoImage(file=AS/"hair"/f"hair_{i:02d}.png")
   except Exception as e:print("Hair asset:",name,e)
  self.hair_match_imgs={k:v.subsample(2,2) for k,v in self.hair_imgs.items()}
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
 ACCESSORIES=["Boné Neon","Coroa Dourada","Coroa Rubi","Coroa Safira","Coroa Esmeralda","Chifres de Fogo","Chifres de Gelo","Orelhas de Gato","Orelhas de Coelho","Máscara Ninja","Máscara Oni","Óculos Pixel","Óculos Estrela","Óculos Dourados","Fone Gamer","Headset Neon","Tiara Rosa","Tiara Celeste","Bandana Vermelha","Bandana Azul","Capuz Sombrio","Capuz Fantasma","Halo Celestial","Asas de Anjo","Asas Demoníacas","Mochila Foguete","Mochila Dragão","Mochila Tubarão","Espada nas Costas","Katana Neon","Aura de Raios","Aura de Fogo","Aura de Gelo","Aura Cósmica","Rastro de Estrelas","Rastro de Chamas","Luvas Douradas","Luvas de Boxe","Bracelete Rubi","Bracelete Safira","Cachecol de Inverno","Cachecol Flamejante","Capa Real","Capa Sombria","Capa Galáctica","Ombreira Dourada","Ombreira Espinhosa","Asas Cyber","Coroa Pixel","Chapéu de Mago","Chapéu Pirata","Chapéu de Cowboy","Máscara de Raposa","Máscara de Lobo","Máscara de Dragão","Pet Mini Slime","Pet Mini Fantasma","Pet Mini Dragão","Pet Capivara","Pet Foguinho","Partículas Rosa","Partículas Azuis","Partículas Douradas","Partículas Arco-Íris"]
 DRIBBLES=["Pedalada","Elástico","Chapéu","Corte Seco","Caneta","Lambreta","Giro 360","Finta Relâmpago","Drible Fantasma","Corte Croqueta","Pedalada Dupla","Elástico Invertido","Finta Neon","Giro do Rei","Chapéu Duplo"]
 HAIRS=["Curto Preto","Moicano","Degradê","Cacheado","Espetado","Franja","Longo","Rosa Neon","Azul Neon","Loiro","Branco","Vermelho"]
 SHIRTS=["Padrão","Preta","Branca","Vermelha","Azul","Verde","Roxa","Dourada","Neon"]
 def profile(self):
  return self.profiles.setdefault(self.user,{})
 def default_profile(self):
  p=self.profile()
  p.setdefault("id","SC-"+uuid.uuid4().hex[:8].upper())
  for k,v in {"goals":0,"assists":0,"saves":0,"matches":0,"wins":0,"coins":500,"rubies":0,"xp":0,"level":1,"claimed_pass":[],"inventory":["Sem acessório"],"owned_dribbles":["Pedalada"],"hair":"Curto Preto","shirt":"Padrão","accessory":"Sem acessório","dribble":"Pedalada","badges":[]}.items():p.setdefault(k,v)
  self.save()
  return p
 def pass_rewards(self):
  return ["Boné Neon","Óculos Pixel","Bandana Vermelha","Orelhas de Gato","Luvas Douradas","Aura de Raios","Máscara Ninja","Fone Gamer","Coroa Esmeralda","Mochila Foguete","Asas de Anjo","Capuz Sombrio","Pet Mini Slime","Katana Neon","Capa Real","Chifres de Gelo","Óculos Estrela","Aura Cósmica","Mochila Dragão","Máscara Oni","Asas Cyber","Coroa Safira","Pet Mini Dragão","Rastro de Estrelas","Capa Galáctica","Coroa Rubi","Máscara de Dragão","Partículas Douradas","Asas Demoníacas","Coroa Dourada"]
 BADGE_INFO={
  "10G":("ARTILHEIRO","10 gols","gold"),"25G":("MATADOR","25 gols","gold"),"50G":("LENDÃRIO","50 gols","gold"),"100G":("GOLEADOR","100 gols","gold"),
  "10A":("GARÃ‡OM","10 assistÃªncias","blue"),"25A":("MAESTRO","25 assistÃªncias","blue"),"50A":("PLAYMAKER","50 assistÃªncias","blue"),
  "10S":("MURALHA","10 defesas","cyan"),"25S":("PAREDÃƒO","25 defesas","cyan"),"50S":("GOLEIRO DE AÃ‡O","50 defesas","cyan"),
  "10T":("DEDICADO","10 partidas","purple"),"25T":("VETERANO","25 partidas","purple"),"50T":("IMPARÃVEL","50 partidas","purple"),
  "10D":("DRIBLADOR","10 dribles","pink"),"25D":("MÃGICO","25 dribles","pink"),"50D":("REI DO DRIBLE","50 dribles","pink"),
  "1W":("PRIMEIRA VITÃ“RIA","venÃ§a 1 partida","green"),"10W":("CAMPEÃƒO","10 vitÃ³rias","green"),"25W":("DOMINANTE","25 vitÃ³rias","green"),
  "OWNER":("OWNER","criador do projeto","owner")}
 BADGE_INFO={
  "10G":("ARTILHEIRO","10 gols","gold"),"25G":("MATADOR","25 gols","gold"),"50G":("LENDÃRIO","50 gols","gold"),"100G":("GOLEADOR","100 gols","gold"),
  "10A":("GARÃ‡OM","10 assistÃªncias","blue"),"25A":("MAESTRO","25 assistÃªncias","blue"),"50A":("PLAYMAKER","50 assistÃªncias","blue"),
  "10S":("MURALHA","10 defesas","cyan"),"25S":("PAREDÃƒO","25 defesas","cyan"),"50S":("GOLEIRO DE AÃ‡O","50 defesas","cyan"),
  "10T":("DEDICADO","10 partidas","purple"),"25T":("VETERANO","25 partidas","purple"),"50T":("IMPARÃVEL","50 partidas","purple"),
  "10D":("DRIBLADOR","10 dribles","pink"),"25D":("MÃGICO","25 dribles","pink"),"50D":("REI DO DRIBLE","50 dribles","pink"),
  "1W":("PRIMEIRA VITÃ“RIA","venÃ§a 1 partida","green"),"10W":("CAMPEÃƒO","10 vitÃ³rias","green"),"25W":("DOMINANTE","25 vitÃ³rias","green"),
  "OWNER":("OWNER","criador do projeto","owner")}
 def update_badges(self):
  p=self.default_profile()
  checks=[("10G",p["goals"],10),("25G",p["goals"],25),("50G",p["goals"],50),("100G",p["goals"],100),
   ("10A",p["assists"],10),("25A",p["assists"],25),("50A",p["assists"],50),
   ("10S",p["saves"],10),("25S",p["saves"],25),("50S",p["saves"],50),
   ("10T",p["matches"],10),("25T",p["matches"],25),("50T",p["matches"],50),
   ("10D",p.get("dribbles_done",0),10),("25D",p.get("dribbles_done",0),25),("50D",p.get("dribbles_done",0),50),
   ("1W",p.get("wins",0),1),("10W",p.get("wins",0),10),("25W",p.get("wins",0),25)]
  earned={name for name,value,need in checks if value>=need}
  earned.update(b for b in p.get("badges",[]) if b=="OWNER")
  p["badges"]=sorted(earned,key=lambda b:(b!="OWNER",b))
 def draw_badge(self,x,y,code,small=False):
  c=self.c;info=self.BADGE_INFO.get(code,(code,"","blue"));kind=info[2]
  colors={"gold":("#ffdf79","#a96b18","#fff2bd"),"blue":("#8bdcff","#235eaa","#d8f6ff"),
   "cyan":("#83f5ed","#187c83","#d5fffa"),"purple":("#d2a2ff","#633a9b","#f1ddff"),
   "pink":("#ff9ed1","#a63875","#ffe1f0"),"green":("#a9ef9a","#347b3e","#e1ffcf"),
   "owner":("#ffe38b","#9d3dcb","#fff8d6")}
  hi,lo,edge=colors[kind];r=19 if small else 25
  c.create_polygon(x-r*.55,y+r*.35,x-r*.42,y+r*1.05,x,y+r*.78,x+r*.42,y+r*1.05,x+r*.55,y+r*.35,fill=lo,outline=edge,width=2)
  c.create_oval(x-r,y-r,x+r,y+r,fill=lo,outline=edge,width=2)
  c.create_oval(x-r*.78,y-r*.78,x+r*.78,y+r*.78,fill=hi,outline=edge,width=2)
  c.create_polygon(x,y-r*.58,x+r*.17,y-r*.12,x+r*.58,y-r*.08,x+r*.26,y+r*.18,x+r*.36,y+r*.57,x,y+r*.34,x-r*.36,y+r*.57,x-r*.26,y+r*.18,x-r*.58,y-r*.08,x-r*.17,y-r*.12,fill=edge,outline="")
  c.create_text(x,y+r*.02,text=code,font=("Arial",7 if small else 8,"bold"),fill="#17213b")
  if kind=="owner":c.create_text(x,y-r*.52,text="âœ¦",font=("Arial",9,"bold"),fill="#ffffff")
  return info
 def add_progress(self,xp,coins):
  p=self.default_profile();p["xp"]+=xp;p["coins"]+=coins;p["level"]=p["xp"]//100+1;self.update_badges();self.save()
 def hash_password(self,password,salt=None):
  salt=salt or os.urandom(16).hex()
  digest=hashlib.pbkdf2_hmac("sha256",password.encode("utf8"),bytes.fromhex(salt),180000).hex()
  return salt+":"+digest
 def verify_password(self,password,stored):
  try:
   salt,digest=stored.split(":",1)
   return self.hash_password(password,salt).split(":",1)[1]==digest
  except:return False
 def login_account(self,create=False):
  name=self.auth_name.get().strip()[:16];password=self.auth_pass.get()
  if len(name)<3 or len(password)<4:
   self.auth_msg.config(text="Use nome com 3+ letras e senha com 4+ caracteres",fg="#ff9b83");return
  if name in self.profiles:
   p=self.profiles[name]
   if "password_hash" not in p:
    if create:
     p["password_hash"]=self.hash_password(password);self.user=name;self.default_profile();self.menu("lobby");return
    self.auth_msg.config(text="Conta antiga: clique em CRIAR/RECUPERAR para definir uma senha",fg="#f5d77b");return
   if create:
    self.auth_msg.config(text="Esse nome já existe. Entre na conta.",fg="#ff9b83");return
   if not self.verify_password(password,p["password_hash"]):
    self.auth_msg.config(text="Senha incorreta.",fg="#ff9b83");return
  else:
   if not create:
    self.auth_msg.config(text="Conta não encontrada. Clique em CRIAR CONTA.",fg="#ff9b83");return
   self.profiles[name]={"password_hash":self.hash_password(password)}
  self.user=name;self.default_profile();self.menu("lobby")
 def panel(self,x1,y1,x2,y2,fill="#101a18",outline="#718b68"):
  self.c.create_rectangle(x1,y1,x2,y2,fill=fill,outline=outline,width=2)
 def clear_widgets(self):
  for w in self.root.winfo_children():
   if w is not self.c:w.destroy()
 def menu(self,screen):
  self.clear_widgets();self.running=False;self.screen=screen;c=self.c;c.delete("all")
  c.create_rectangle(0,0,W,H,fill="#101426",outline="")
  for yy in range(88,650,44):c.create_rectangle(0,yy,W,yy+21,fill="#191f39" if (yy//44)%2 else "#131a30",outline="")
  c.create_rectangle(0,0,W,78,fill="#202849",outline="#8b7dff",width=2)
  c.create_text(28,38,text="SUPER COPA",anchor="w",font=("Arial",25,"bold"),fill="#7ce7ff")
  c.create_text(970,38,text=screen.upper()+"  /  PIXEL FOOTBALL",anchor="e",font=("Arial",10,"bold"),fill="#c2cdeb")
  if screen=="login":
   self.panel(285,105,715,590,"#101c17","#7ce7ff")
   c.create_text(500,153,text="CRIE SUA CONTA OU ENTRE",font=("Arial",19,"bold"),fill="#e9f7d1")
   c.create_text(500,188,text="Sua conta, moedas, itens e progresso ficam salvos neste PC",font=("Arial",9),fill="#aebcdd")
   c.create_text(500,238,text="NOME DO JOGADOR",font=("Arial",10,"bold"),fill="#9b8cff")
   self.auth_name=tk.StringVar();self.auth_pass=tk.StringVar()
   self.name_entry=tk.Entry(self.root,textvariable=self.auth_name,font=("Arial",16,"bold"),justify="center",bg="#252e50",fg="white",insertbackground="white",relief="flat")
   c.create_window(500,272,window=self.name_entry,width=300,height=38)
   c.create_text(500,322,text="SENHA",font=("Arial",10,"bold"),fill="#9b8cff")
   self.pass_entry=tk.Entry(self.root,textvariable=self.auth_pass,show="●",font=("Arial",16),justify="center",bg="#252e50",fg="white",insertbackground="white",relief="flat")
   c.create_window(500,356,window=self.pass_entry,width=300,height=38)
   c.create_window(500,420,window=self.btn("ENTRAR NA CONTA",lambda:self.login_account(False)),width=240,height=42)
   c.create_window(500,470,window=self.btn("＋ CRIAR CONTA",lambda:self.login_account(True)),width=240,height=42)
   self.auth_msg=tk.Label(self.root,text="Senha protegida por hash. Dados guardados localmente.",bg="#101c17",fg="#9eafd8",font=("Arial",9))
   c.create_window(500,525,window=self.auth_msg)
   c.create_text(500,565,text="Cada jogador recebe um ID único e perfil próprio",font=("Arial",9,"bold"),fill="#cbd8f4")
   self.name_entry.focus_set()
  elif screen=="lobby":
   p=self.default_profile()
   c.create_text(38,105,text="OLÁ, "+self.user.upper(),anchor="w",font=("Arial",19,"bold"),fill="white")
   c.create_text(38,132,text=f"ID: {p['id']}     NÍVEL {p['level']}     XP {p['xp']%100}/100",anchor="w",font=("Arial",10,"bold"),fill="#b9c9e8")
   self.panel(38,151,355,205,"#172a20","#66894d")
   c.create_text(55,169,text=f"🪙 {p['coins']} MOEDAS",anchor="w",font=("Arial",12,"bold"),fill="#ffe58a")
   c.create_text(55,190,text=f"♦ {p['rubies']} RUBIS",anchor="w",font=("Arial",11,"bold"),fill="#ff9bb6")
   c.create_window(300,178,window=self.btn("+",lambda:self.unavailable("Compra de rubis")),width=35,height=27)
   self.panel(380,98,962,205,"#1b2340","#786df0")
   c.create_text(400,120,text="PASSE DA TEMPORADA 1  •  GRÁTIS",anchor="w",font=("Arial",14,"bold"),fill="#edf3ff")
   c.create_text(400,151,text=f"PROGRESSO: NÍVEL {p['level']}  |  {p['xp']} XP",anchor="w",font=("Arial",11,"bold"),fill="#7ce7ff")
   c.create_rectangle(400,169,930,183,fill="#263d2d",outline="#617d4c")
   c.create_rectangle(402,171,402+min(526,p["xp"]%3000/3000*526),181,fill="#7ce7ff",outline="")
   self.panel(38,225,962,610,"#1b2340","#786df0")
   c.create_text(58,248,text="CENTRAL DO JOGADOR",anchor="w",font=("Arial",15,"bold"),fill="#edf3ff")
   c.create_text(58,276,text=f"GOLS {p['goals']}   ASSISTÊNCIAS {p['assists']}   DEFESAS {p['saves']}   PARTIDAS {p['matches']}   INSÍGNIAS {len(p['badges'])}",anchor="w",font=("Arial",10,"bold"),fill="#c3cee8")
   c.create_text(500,340,text="⚽ SUPER COPA PIXEL",font=("Arial",24,"bold"),fill="#7ce7ff")
   c.create_text(500,372,text="Personalize seu jogador, desbloqueie dribles e suba no passe!",font=("Arial",10),fill="#b8c6e8")
   buttons=[("▶ JOGAR PARTIDA",self.choose_match),("👕 PERSONALIZAR",lambda:self.menu("customize")),("🎟 PASSE DA TEMPORADA",lambda:self.menu("pass")),("🎰 ROLETA DA SORTE",lambda:self.menu("roulette")),("🛒 LOJA DE DRIBLES",lambda:self.menu("shop")),("👤 MEU PERFIL",lambda:self.menu("profile"))]
   for i,(label,fn) in enumerate(buttons):
    x=190+(i%3)*310;y=430+(i//3)*65
    c.create_window(x,y,window=self.btn(label,fn),width=260,height=43)
   c.create_window(850,575,window=self.btn("SAIR DA CONTA",lambda:self.menu("login")),width=180,height=30)
  elif screen=="customize":
   p=self.default_profile()
   c.create_rectangle(24,94,976,620,fill="#171d35",outline="#786df0",width=2)
   c.create_text(52,119,text="VESTIÁRIO",anchor="w",font=("Arial",20,"bold"),fill="#edf3ff")
   c.create_text(950,120,text="SEU ESTILO • AO VIVO",anchor="e",font=("Arial",9,"bold"),fill="#7ce7ff")
   # Player preview card
   c.create_rectangle(45,145,390,575,fill="#202849",outline="#7ce7ff",width=2)
   c.create_text(217,174,text="PRÉVIA DO JOGADOR",font=("Arial",11,"bold"),fill="#c5f6ff")
   c.create_oval(105,205,330,465,fill="#252e50",outline="#786df0",width=3)
   self.preview_angle=getattr(self,"preview_angle",0)
   self.draw_avatar(217,335,p,self.preview_angle)
   c.create_window(125,555,window=self.btn("◀ GIRAR",lambda:self.rotate_preview(-1)),width=105,height=30)
   c.create_window(310,555,window=self.btn("GIRAR ▶",lambda:self.rotate_preview(1)),width=105,height=30)
   c.create_text(217,493,text=self.user.upper(),font=("Arial",14,"bold"),fill="#edf3ff")
   c.create_text(217,520,text="Visual atualizado instantaneamente",font=("Arial",9),fill="#9eafd8")
   # Selection cards
   c.create_rectangle(415,145,955,575,fill="#202849",outline="#786df0",width=2)
   c.create_text(440,174,text="PERSONALIZAÇÃO",anchor="w",font=("Arial",12,"bold"),fill="#edf3ff")
   c.create_text(440,218,text="CABELO",anchor="w",font=("Arial",9,"bold"),fill="#7ce7ff")
   self.hair_var=tk.StringVar(value=p.get("hair","Curto Preto"))
   hair_menu=tk.OptionMenu(self.root,self.hair_var,*self.HAIRS,command=lambda v:self.set_cosmetic("hair",v))
   hair_menu.config(bg="#303b65",fg="white",activebackground="#786df0",activeforeground="white",relief="flat",highlightthickness=0,font=("Arial",10,"bold"))
   hair_menu["menu"].config(bg="#202849",fg="white",activebackground="#786df0",activeforeground="white")
   c.create_window(690,215,window=hair_menu,width=230,height=32)
   c.create_text(440,278,text="CAMISA",anchor="w",font=("Arial",9,"bold"),fill="#7ce7ff")
   self.shirt_var=tk.StringVar(value=p.get("shirt","Padrão"))
   shirt_menu=tk.OptionMenu(self.root,self.shirt_var,*self.SHIRTS,command=lambda v:self.set_cosmetic("shirt",v))
   shirt_menu.config(bg="#303b65",fg="white",activebackground="#786df0",activeforeground="white",relief="flat",highlightthickness=0,font=("Arial",10,"bold"))
   shirt_menu["menu"].config(bg="#202849",fg="white",activebackground="#786df0",activeforeground="white")
   c.create_window(690,275,window=shirt_menu,width=230,height=32)
   c.create_text(440,338,text="ACESSÓRIO EQUIPADO",anchor="w",font=("Arial",9,"bold"),fill="#7ce7ff")
   owned=p.get("inventory",["Sem acessório"])
   self.acc_var=tk.StringVar(value=p.get("accessory","Sem acessório"))
   acc_menu=tk.OptionMenu(self.root,self.acc_var,*owned,command=lambda v:self.set_cosmetic("accessory",v))
   acc_menu.config(bg="#303b65",fg="white",activebackground="#786df0",activeforeground="white",relief="flat",highlightthickness=0,font=("Arial",10,"bold"))
   acc_menu["menu"].config(bg="#202849",fg="white",activebackground="#786df0",activeforeground="white")
   c.create_window(690,335,window=acc_menu,width=230,height=32)
   selected=p.get("accessory","Sem acessório")
   icon=self.acc_imgs.get(selected)
   if icon:c.create_image(515,425,image=icon)
   c.create_text(565,425,text=selected.upper(),anchor="w",font=("Arial",11,"bold"),fill="#f4d78b",width=300)
   c.create_text(440,478,text="DRIBLE EQUIPADO",anchor="w",font=("Arial",9,"bold"),fill="#7ce7ff")
   self.dri_var=tk.StringVar(value=p.get("dribble","Pedalada"))
   dri_menu=tk.OptionMenu(self.root,self.dri_var,*p.get("owned_dribbles",["Pedalada"]),command=lambda v:self.set_cosmetic("dribble",v))
   dri_menu.config(bg="#303b65",fg="white",activebackground="#786df0",activeforeground="white",relief="flat",highlightthickness=0,font=("Arial",10,"bold"))
   dri_menu["menu"].config(bg="#202849",fg="white",activebackground="#786df0",activeforeground="white")
   c.create_window(690,475,window=dri_menu,width=230,height=32)
   c.create_text(685,535,text="Escolha e veja a mudança na mesma hora ✦",font=("Arial",9,"bold"),fill="#b8c6e8")
   c.create_window(500,595,window=self.btn("← VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=230,height=34)
  elif screen=="pass":
    p=self.default_profile();self.panel(30,95,970,610,"#1b2340","#786df0")
    c.create_text(55,120,text="PASSE DA TEMPORADA 1  •  TRILHA DE RECOMPENSAS",anchor="w",font=("Arial",16,"bold"),fill="#edf3ff")
    c.create_text(55,148,text=f"XP {p['xp']}  |  NÍVEL {p['level']}  |  100 XP por nível  •  GRÁTIS",anchor="w",font=("Arial",10,"bold"),fill="#7ce7ff")
    rewards=self.pass_rewards();nodes=[];self.pass_icon_refs=[]
    for i,item in enumerate(rewards):
     row=i//6;col=i%6
     if row%2:col=5-col
     nodes.append((100+col*145,218+row*65+(18 if col%2 else 0)))
    for i in range(len(nodes)-1):
     x1,y1=nodes[i];x2,y2=nodes[i+1]
     c.create_line(x1,y1,x2,y2,fill="#6d75a8",width=7,capstyle="round")
     c.create_line(x1,y1,x2,y2,fill="#b5c7f4",width=2,dash=(4,4))
    next_tier=next((i+1 for i in range(30) if i+1 not in p["claimed_pass"] and p["xp"]>=(i+1)*100),None)
    for i,item in enumerate(rewards):
     x,y=nodes[i];claimed=i+1 in p["claimed_pass"];available=p["xp"]>=(i+1)*100
     fill="#315e48" if claimed else ("#6c5a24" if available else "#27304f")
     outline="#a7f19a" if claimed else ("#ffe17b" if available else "#7785b5")
     c.create_oval(x-23,y-23,x+23,y+23,fill=fill,outline=outline,width=3)
     icon=getattr(self,"acc_imgs",{}).get(item)
     if icon:
      small=icon.subsample(3,3);self.pass_icon_refs.append(small);c.create_image(x,y,image=small)
     else:c.create_text(x,y,text="★",font=("Arial",18,"bold"),fill="#ffe17b")
     c.create_text(x,y+29,text=f"{i+1:02d}",font=("Arial",8,"bold"),fill="#ffffff")
     c.create_text(x,y+40,text="✓" if claimed else (f"{(i+1)*100} XP" if not available else "LIBERADO"),font=("Arial",7,"bold"),fill="#a7f19a" if claimed else ("#ffe17b" if available else "#aebcdd"))
    c.create_text(500,555,text=("PRÓXIMA RECOMPENSA: NÍVEL "+str(next_tier)) if next_tier else "Jogue partidas e ganhe XP para avançar na trilha",font=("Arial",9,"bold"),fill="#ffdb8b")
    c.create_window(500,585,window=self.btn("RESGATAR PRÓXIMA RECOMPENSA",self.claim_pass),width=300,height=34)
    c.create_window(880,585,window=self.btn("VOLTAR",lambda:self.menu("lobby")),width=120,height=34)
  elif screen=="shop":
   p=self.default_profile();self.panel(40,100,960,600,"#1b2340","#786df0")
   c.create_text(65,130,text="LOJA DE DRIBLES",anchor="w",font=("Arial",18,"bold"),fill="#edf3ff")
   c.create_text(65,160,text=f"Moedas: {p['coins']}     Rubis: {p['rubies']}   •   Dribles novos mudam a animação!",anchor="w",font=("Arial",10,"bold"),fill="#7ce7ff")
   for i,name in enumerate(self.DRIBBLES):
    x=70+(i%3)*300;y=205+(i//3)*55
    owned=name in p["owned_dribbles"]
    c.create_text(x,y,text=name+("  ✓" if owned else ""),anchor="w",font=("Arial",11,"bold"),fill="#8de9ff" if owned else "white")
    if not owned:
     c.create_window(x+185,y,window=self.btn("500 🪙",lambda n=name:self.buy_dribble(n,"coins")),width=90,height=27)
     c.create_window(x+185,y+27,window=self.btn("3 ♦",lambda n=name:self.buy_dribble(n,"rubies")),width=90,height=24)
   c.create_window(500,565,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=36)
  elif screen=="roulette":
   p=self.default_profile();self.panel(110,105,890,600,"#1b2340","#786df0")
   c.create_text(500,145,text="🎰 ROLETA DA SORTE",font=("Arial",22,"bold"),fill="#edf3ff")
   c.create_text(500,185,text="Gire e tente ganhar acessórios raros, épicos e lendários!",font=("Arial",11),fill="#b8c6e8")
   c.create_text(500,265,text="✦  ?  ✦",font=("Arial",58,"bold"),fill="#f5df7a")
   self.roulette_result=c.create_text(500,350,text="Sua próxima recompensa pode ser lendária...",font=("Arial",13,"bold"),fill="#7ce7ff")
   c.create_text(500,405,text=f"Saldo: {p['coins']} moedas  |  {p['rubies']} rubis",font=("Arial",11,"bold"),fill="white")
   c.create_window(390,470,window=self.btn("GIRAR • 250 MOEDAS",lambda:self.spin_roulette("coins")),width=220,height=42)
   c.create_window(620,470,window=self.btn("GIRAR • 1 RUBI",lambda:self.spin_roulette("rubies")),width=190,height=42)
   c.create_window(500,550,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=36)
  elif screen=="profile":
   p=self.default_profile();self.update_badges();badges=p.get("badges",[])
   self.panel(62,82,938,612,"#151d36","#786df0")
   c.create_text(92,111,text="PERFIL DO JOGADOR",anchor="w",font=("Arial",19,"bold"),fill="#edf3ff")
   c.create_text(92,151,text=self.user.upper(),anchor="w",font=("Arial",21,"bold"),fill="#ffffff")
   c.create_text(92,180,text=f"ID {p['id']}   â€¢   NÃVEL {p['level']}   â€¢   {p['xp']} XP",anchor="w",font=("Arial",10,"bold"),fill="#7ce7ff")
   if "OWNER" in badges:
    c.create_rectangle(760,126,900,163,fill="#542c82",outline="#ffe38b",width=2)
    self.draw_badge(780,144,"OWNER",True);c.create_text(846,145,text="OWNER",font=("Arial",10,"bold"),fill="#fff1b8")
   c.create_rectangle(88,204,912,260,fill="#202b4c",outline="#394b78",width=1)
   stats=[(p["goals"],"GOLS"),(p["assists"],"ASSIST."),(p["saves"],"DEFESAS"),(p["matches"],"JOGOS"),(p.get("wins",0),"VITÃ“RIAS"),(p.get("dribbles_done",0),"DRIBLES")]
   for i,(val,label) in enumerate(stats):
    xx=112+i*135;c.create_text(xx,222,text=str(val),font=("Arial",13,"bold"),fill="#ffffff")
    c.create_text(xx,243,text=label,font=("Arial",8,"bold"),fill="#91a8d8")
   c.create_text(92,290,text=f"VITRINE DE INSÃGNIAS  â€¢  {len(badges)} DESBLOQUEADAS",anchor="w",font=("Arial",13,"bold"),fill="#7ce7ff")
   c.create_line(90,305,910,305,fill="#3c4b75",width=2)
   if badges:
    for i,code in enumerate(badges):
     xx=132+(i%8)*105;yy=350+(i//8)*91
     self.draw_badge(xx,yy,code,True)
     title,desc,_=self.BADGE_INFO.get(code,(code,"Conquista","blue"))
     c.create_text(xx,yy+34,text=title,font=("Arial",7,"bold"),fill="#e9efff",width=100)
     c.create_text(xx,yy+46,text=desc,font=("Arial",6),fill="#9eafd8",width=100)
   else:
    c.create_text(500,390,text="AINDA NÃƒO HÃ INSÃGNIAS",font=("Arial",14,"bold"),fill="#b8c6e8")
    c.create_text(500,418,text="FaÃ§a gols, dÃª assistÃªncias, venÃ§a partidas e desbloqueie medalhas!",font=("Arial",9),fill="#91a8d8")
   c.create_text(92,548,text=f"INVENTÃRIO  {len(p['inventory'])} ITENS     â€¢     DRIBLES  {len(p['owned_dribbles'])}",anchor="w",font=("Arial",10,"bold"),fill="#c5d4f3")
   c.create_window(500,584,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=34)
 def update_team_badges(self):
  if not hasattr(self,"blue_badge"):return
  self.c.itemconfigure(self.blue_badge,image=self.team_imgs.get(self.blue.get(),""))
  self.c.itemconfigure(self.red_badge,image=self.team_imgs.get(self.red.get(),""))
 def btn(self,t,fn):return tk.Button(self.root,text=t,command=fn,font=("Arial",11,"bold"),bg="#7ce7ff",fg="#11182d",activebackground="#c5f6ff",relief="flat",cursor="hand2")
 def enter(self):
  self.login_account(False)
 def unavailable(self,what):
  self.toast=what.upper()+" AINDA NÃO DISPONÍVEL";self.toast_t=1.5
  if hasattr(self,"screen") and self.screen=="lobby":
   self.c.create_text(500,590,text=what+" ainda não disponível",font=("Arial",12,"bold"),fill="#ffcf83")
 def set_cosmetic(self,key,value):
  p=self.default_profile();p[key]=value;self.save()
  if getattr(self,"screen",None)=="customize":
   self.menu("customize")
 def rotate_preview(self,direction):
  self.preview_angle=(getattr(self,"preview_angle",0)+direction)%4
  self.menu("customize")
 def accessory_slot(self,name):
   # Explicit slots for the full catalogue (do not guess by accent-sensitive keywords).
   slots={
    "Boné Neon":"head","Coroa Dourada":"head","Coroa Rubi":"head","Coroa Safira":"head","Coroa Esmeralda":"head",
    "Chifres de Fogo":"head","Chifres de Gelo":"head","Orelhas de Gato":"head","Orelhas de Coelho":"head",
    "Máscara Ninja":"face","Máscara Oni":"face","Óculos Pixel":"face","Óculos Estrela":"face","Óculos Dourados":"face",
    "Fone Gamer":"head","Headset Neon":"head","Tiara Rosa":"head","Tiara Celeste":"head","Bandana Vermelha":"head","Bandana Azul":"head",
    "Capuz Sombrio":"head","Capuz Fantasma":"head","Halo Celestial":"head",
    "Asas de Anjo":"back","Asas Demoníacas":"back","Mochila Foguete":"back","Mochila Dragão":"back","Mochila Tubarão":"back",
    "Espada nas Costas":"back","Katana Neon":"back","Capa Real":"back","Capa Sombria":"back","Capa Galáctica":"back","Asas Cyber":"back",
    "Aura de Raios":"effect","Aura de Fogo":"effect","Aura de Gelo":"effect","Aura Cósmica":"effect",
    "Rastro de Estrelas":"effect","Rastro de Chamas":"effect","Partículas Rosa":"effect","Partículas Azuis":"effect",
    "Partículas Douradas":"effect","Partículas Arco-Íris":"effect",
    "Luvas Douradas":"hands","Luvas de Boxe":"hands","Bracelete Rubi":"wrist","Bracelete Safira":"wrist",
    "Cachecol de Inverno":"neck","Cachecol Flamejante":"neck","Ombreira Dourada":"shoulder","Ombreira Espinhosa":"shoulder",
    "Pet Mini Slime":"pet","Pet Mini Fantasma":"pet","Pet Mini Dragão":"pet","Pet Capivara":"pet","Pet Foguinho":"pet",
    "Chapéu de Mago":"head","Chapéu Pirata":"head","Chapéu de Cowboy":"head","Máscara de Raposa":"face",
    "Máscara de Lobo":"face","Máscara de Dragão":"face"
   }
   return slots.get(name,"head")
 def draw_accessory(self,x,y,name,icon,angle=0,scale="preview"):
  if not icon or name=="Sem acessório":return
  slot=self.accessory_slot(name)
  size=1
  if slot=="back":
   offsets=[(-25,5),(-28,0),(25,5),(28,0)]
   dx,dy=offsets[angle%4]
   self.c.create_image(x+dx,y+dy,image=icon)
  elif slot=="face":self.c.create_image(x,y-37,image=icon)
  elif slot=="neck":self.c.create_image(x,y-2,image=icon)
  elif slot=="shoulder":self.c.create_image(x+(-29 if angle%2==0 else 25),y-3,image=icon)
  elif slot=="hands":self.c.create_image(x+(38 if angle%2==0 else 24),y+42,image=icon)
  elif slot=="wrist":self.c.create_image(x+(-35 if angle%2==0 else 23),y+19,image=icon)
  elif slot=="effect":self.c.create_image(x,y+10,image=icon)
  elif slot=="pet":self.c.create_image(x+48,y+43,image=icon)
  else:self.c.create_image(x,y-82,image=icon)
 def draw_avatar(self,x,y,p,angle=0):
  c=self.c
  c.create_oval(x-75,y-95,x+75,y+95,fill="#203b2b",outline="#9acb63",width=3)
  hair=p.get("hair","Curto Preto");shirt=p.get("shirt","Padrão")
  hair_colors={"Curto Preto":"#171717","Moicano":"#202020","Degradê":"#272727","Cacheado":"#3a2417","Espetado":"#202020","Franja":"#291c18","Longo":"#241812","Rosa Neon":"#ff55bb","Azul Neon":"#37c8ff","Loiro":"#e8c85a","Branco":"#e8eeee","Vermelho":"#c52b32"}
  shirt_colors={"Padrão":"#248bd1","Preta":"#171717","Branca":"#eeeeee","Vermelha":"#d62e42","Azul":"#1766c9","Verde":"#17884e","Roxa":"#813fc2","Dourada":"#d7a72f","Neon":"#a4ee45"}
  side=angle in (1,3);back=angle==2
  acc=p.get("accessory","Sem acessório")
  acc_icon=getattr(self,"acc_preview_imgs",{}).get(acc)
  if self.accessory_slot(acc)=="back":
   self.draw_accessory(x,y,acc,acc_icon,angle)
  c.create_oval(x-34,y+77,x+38,y+94,fill="#101729",outline="")
  if back:
   c.create_polygon(x-24,y-7,x+20,y-7,x+30,y+55,x-30,y+55,fill=shirt_colors.get(shirt,"#248bd1"),outline="#dce9c7",width=2)
   c.create_rectangle(x-20,y+54,x-4,y+86,fill="#263344",outline="#9cb8d4")
   c.create_rectangle(x+5,y+54,x+21,y+86,fill="#263344",outline="#9cb8d4")
   c.create_oval(x-25,y-70,x+25,y-17,fill="#b77e59",outline="#e5b18a",width=2)
  elif side:
   c.create_polygon(x-18,y-8,x+20,y-5,x+24,y+54,x-18,y+58,fill=shirt_colors.get(shirt,"#248bd1"),outline="#dce9c7",width=2)
   c.create_oval(x-18,y-67,x+20,y-12,fill="#d49b70",outline="#f0c49c",width=2)
   c.create_rectangle(x-13,y+57,x+7,y+88,fill="#263344",outline="#9cb8d4")
   c.create_line(x+(-18 if angle==1 else 18),y+5,x+(-26 if angle==1 else 26),y+45,fill="#d49b70",width=8)
  else:
   c.create_polygon(x-29,y-8,x+29,y-8,x+38,y+55,x-38,y+55,fill=shirt_colors.get(shirt,"#248bd1"),outline="#dce9c7",width=2)
   c.create_oval(x-27,y-65,x+27,y-10,fill="#d49b70",outline="#f0c49c",width=2)
   c.create_rectangle(x-45,y+5,x-30,y+55,fill="#d49b70",outline="")
   c.create_rectangle(x+30,y+5,x+45,y+55,fill="#d49b70",outline="")
   c.create_rectangle(x-28,y+58,x-8,y+88,fill="#263344",outline="")
   c.create_rectangle(x+8,y+58,x+28,y+88,fill="#263344",outline="")
  hs=getattr(self,"hair_imgs",{}).get(hair)
  if hs:c.create_image(x,y-66,image=hs)
  else:c.create_arc(x-29,y-75,x+29,y-25,start=0,extent=180,fill=hair_colors.get(hair,"#171717"),outline="")
  if self.accessory_slot(acc)!="back":
   self.draw_accessory(x,y,acc,acc_icon,angle)
 def draw_match_avatar(self,q,p,frame=0,bob=0):
  c=self.c;x,y=q.x,q.y
  speed=math.hypot(q.vx,q.vy)
  if speed>18:
   # Four views follow the actual movement vector, not the old fixed side sprite.
   if abs(q.vx)>abs(q.vy)*1.15:direction=1 if q.vx>0 else 3
   else:direction=2 if q.vy>0 else 0
  else:direction=0 if q.t==0 else 2
  side=direction in (1,3);back=direction==2
  phase=(frame%4);stride=(-1,1,-1,1)[phase] if speed>18 else 0
  team_color="#35a9ff" if q.t==0 else "#ef5368"
  shirt_colors={"Padrão":team_color,"Preta":"#171717","Branca":"#eeeeee","Vermelha":"#d62e42","Azul":"#1766c9","Verde":"#17884e","Roxa":"#813fc2","Dourada":"#d7a72f","Neon":"#a4ee45"}
  skin="#d49b70";shirt=shirt_colors.get(p.get("shirt","Padrão"),team_color)
  hair_colors={"Curto Preto":"#171717","Moicano":"#202020","Degradê":"#272727","Cacheado":"#3a2417","Espetado":"#202020","Franja":"#291c18","Longo":"#241812","Rosa Neon":"#ff55bb","Azul Neon":"#37c8ff","Loiro":"#e8c85a","Branco":"#e8eeee","Vermelho":"#c52b32"}
  # Draw back-mounted items first so the torso naturally covers their straps/edges.
  acc=p.get("accessory","Sem acessório");icon=self.acc_match_imgs.get(acc)
  if icon and self.accessory_slot(acc)=="back":
   if direction in (0,2):ax,ay=x,y-1
   elif direction==1:ax,ay=x-8,y-1
   else:ax,ay=x+8,y-1
   c.create_image(ax,ay,image=icon)
  # Shadow and animated legs/arms: the limbs alternate every frame.
  c.create_oval(x-10,y+9,x+10,y+14,fill="#17251d",outline="")
  leg_a=-stride*3;leg_b=stride*3
  c.create_line(x-3,y+3,x-4+leg_a,y+11,fill="#263344",width=4,capstyle="round")
  c.create_line(x+3,y+3,x+4+leg_b,y+11,fill="#263344",width=4,capstyle="round")
  c.create_line(x-6+leg_a,y+11,x-2+leg_a,y+12,fill="#e7eaf1",width=3)
  c.create_line(x+2+leg_b,y+11,x+6+leg_b,y+12,fill="#e7eaf1",width=3)
  if side:
   armx=-1 if direction==3 else 1
   c.create_line(x+armx*5,y-1,x+armx*(9+stride),y+5,fill=skin,width=4,capstyle="round")
   c.create_polygon(x-5,y-7,x+5,y-7,x+7,y+4,x-6,y+4,fill=shirt,outline="#dce9c7",width=1)
   c.create_oval(x-4,y-17,x+5,y-7,fill=skin,outline="#f0c49c",width=1)
   c.create_line(x-armx*5,y-1,x-armx*7,y+6,fill=skin,width=3,capstyle="round")
  else:
   c.create_line(x-5,y-1,x-8-stride,y+5,fill=skin,width=4,capstyle="round")
   c.create_line(x+5,y-1,x+8+stride,y+5,fill=skin,width=4,capstyle="round")
   c.create_polygon(x-7,y-7,x+7,y-7,x+8,y+5,x-8,y+5,fill=shirt,outline="#dce9c7",width=1)
   c.create_oval(x-5,y-19,x+5,y-8,fill=skin,outline="#f0c49c",width=1)
  # Hair follows the facing direction; rear view exposes the back of the head.
  hair=self.hair_match_imgs.get(p.get("hair","Curto Preto"))
  if hair:c.create_image(x,y-17,image=hair)
  else:c.create_arc(x-6,y-22,x+6,y-10,start=0,extent=180,fill=hair_colors.get(p.get("hair"),"#171717"),outline="")
  if icon:
   slot=self.accessory_slot(acc)
   if slot=="back":pass
   elif slot=="head":c.create_image(x,y-24,image=icon)
   elif slot=="face":c.create_image(x,y-14,image=icon)
   elif slot=="neck":c.create_image(x,y-5,image=icon)
   elif slot=="shoulder":c.create_image(x-8 if direction!=1 else x+8,y-4,image=icon)
   elif slot in ("hands","wrist"):c.create_image(x+(9 if direction!=3 else -9),y+6,image=icon)
   elif slot=="pet":c.create_image(x+13,y+9,image=icon)
   elif slot=="effect":c.create_image(x,y+2,image=icon)
 def draw_match_avatar(self,q,moving,phase):
  c=self.c
  speed=math.hypot(q.vx,q.vy)
  if speed>18:
   if abs(q.vx)>abs(q.vy): q.facing=1 if q.vx>0 else 3
   else: q.facing=0 if q.vy>0 else 2
  angle=getattr(q,"facing",0)
  swing=math.sin(phase)*(8 if moving else 1)
  bob=abs(math.sin(phase))*2 if moving else 0
  team_color="#248bd1" if q.t==0 else "#d83c4c"
  dark="#14517d" if q.t==0 else "#812330"
  skin="#d49b70"
  prof=self.profile() if q is self.ps[self.active] else {}
  shirt=prof.get("shirt","Padrão") if prof else "Padrão"
  shirt_colors={"Padrão":"#248bd1","Preta":"#171717","Branca":"#eeeeee","Vermelha":"#d62e42","Azul":"#1766c9","Verde":"#17884e","Roxa":"#813fc2","Dourada":"#d7a72f","Neon":"#a4ee45"}
  torso=shirt_colors.get(shirt,team_color) if prof else team_color
  c.create_oval(q.x-13,q.y+12,q.x+14,q.y+19,fill="#10251d",outline="")
  acc=prof.get("accessory","Sem acessório") if prof else "Sem acessório"
  acc_icon=self.acc_match_imgs.get(acc) if prof else None
  if prof and self.accessory_slot(acc)=="back":
   self.draw_accessory(q.x,q.y,acc,acc_icon,angle,"match")
  if angle in (1,3):
   side=1 if angle==1 else -1
   c.create_line(q.x+side*4,q.y+3,q.x+side*4+swing*.45,q.y+15,fill="#26354a",width=6,capstyle="round")
   c.create_line(q.x-side*4,q.y+3,q.x-side*4-swing*.45,q.y+15,fill="#354761",width=6,capstyle="round")
   c.create_line(q.x+side*4+swing*.45,q.y+15,q.x+side*4+swing*.45+2,q.y+19,fill="#e8edf6",width=5,capstyle="round")
   c.create_line(q.x-side*4-swing*.45,q.y+15,q.x-side*4-swing*.45+2,q.y+19,fill="#e8edf6",width=5,capstyle="round")
  else:
   c.create_line(q.x-5,q.y+3,q.x-7-swing*.45,q.y+16,fill="#26354a",width=6,capstyle="round")
   c.create_line(q.x+5,q.y+3,q.x+7+swing*.45,q.y+16,fill="#354761",width=6,capstyle="round")
   c.create_line(q.x-7-swing*.45,q.y+16,q.x-9-swing*.45,q.y+19,fill="#e8edf6",width=5,capstyle="round")
   c.create_line(q.x+7+swing*.45,q.y+16,q.x+9+swing*.45,q.y+19,fill="#e8edf6",width=5,capstyle="round")
  arm=swing*.65
  if angle==2:
   c.create_polygon(q.x-9,q.y-10,q.x+9,q.y-10,q.x+12,q.y+7,q.x-12,q.y+7,fill=torso,outline="#172238")
   c.create_oval(q.x-8,q.y-22-bob,q.x+8,q.y-6-bob,fill=skin,outline="#f0c49c")
  elif angle in (1,3):
   sign=1 if angle==1 else -1
   c.create_line(q.x+sign*7,q.y-7,q.x+sign*(12+arm*.35),q.y+5,fill=skin,width=5,capstyle="round")
   c.create_polygon(q.x-7,q.y-10,q.x+7,q.y-10,q.x+9,q.y+8,q.x-9,q.y+8,fill=torso,outline="#dce9c7")
   c.create_oval(q.x-7+sign*2,q.y-24-bob,q.x+8+sign*2,q.y-8-bob,fill=skin,outline="#f0c49c")
  else:
   c.create_line(q.x-8,q.y-6,q.x-13-arm*.35,q.y+5,fill=skin,width=5,capstyle="round")
   c.create_line(q.x+8,q.y-6,q.x+13+arm*.35,q.y+5,fill=skin,width=5,capstyle="round")
   c.create_polygon(q.x-10,q.y-11-bob,q.x+10,q.y-11-bob,q.x+12,q.y+8,q.x-12,q.y+8,fill=torso,outline="#dce9c7")
   c.create_oval(q.x-8,q.y-25-bob,q.x+8,q.y-8-bob,fill=skin,outline="#f0c49c")
   if angle==0:
    c.create_rectangle(q.x-4,q.y-17-bob,q.x-2,q.y-15-bob,fill="#18202c",outline="")
    c.create_rectangle(q.x+2,q.y-17-bob,q.x+4,q.y-15-bob,fill="#18202c",outline="")
  if prof:
   hs=self.hair_match_imgs.get(prof.get("hair","Curto Preto"))
   if hs and angle!=2:c.create_image(q.x,q.y-23-bob,image=hs)
   if self.accessory_slot(acc)!="back":
    self.draw_accessory(q.x,q.y-7-bob,acc,acc_icon,angle,"match")
  if q.gk:c.create_oval(q.x-3,q.y-3,q.x+3,q.y+3,outline="#f0d44d",width=2)
 def draw_dribble_animation(self,q,style,phase):
  c=self.c;t=max(0.0,min(1.0,phase));pulse=math.sin(t*math.pi)
  styles={"Pedalada":("step","↻"),"Elástico":("elastic","S"),"Chapéu":("lob","↑"),"Corte Seco":("cut","↗"),"Caneta":("tunnel","⇢"),"Lambreta":("flick","⌁"),"Giro 360":("spin","⟳"),"Finta Relâmpago":("dash","⚡"),"Drible Fantasma":("ghost","◇"),"Corte Croqueta":("double","⇄"),"Pedalada Dupla":("double_step","↻↻"),"Elástico Invertido":("reverse","Ƨ"),"Finta Neon":("neon","✦"),"Giro do Rei":("crown","♛"),"Chapéu Duplo":("double_lob","↑↑")}
  kind,symbol=styles.get(style,("step","✦"));c.create_text(q.x,q.y-39,text=symbol,font=("Arial",17,"bold"),fill="#fff09a")
  if kind in ("spin","crown"):
   a=phase*720 if kind=="spin" else phase*520
   c.create_arc(q.x-30,q.y-29,q.x+30,q.y+29,start=a,extent=245,style="arc",outline="#c49aff" if kind=="spin" else "#ffdc72",width=4)
   c.create_arc(q.x-22,q.y-21,q.x+22,q.y+21,start=a+180,extent=130,style="arc",outline="#7ce7ff",width=3)
  elif kind in ("lob","double_lob"):
   lift=math.sin(t*math.pi)*38;c.create_arc(q.x-28,q.y-44-lift,q.x+28,q.y+12-lift,start=5,extent=170,style="arc",outline="#ffe36b",width=4)
   if kind=="double_lob":c.create_arc(q.x-38,q.y-58-lift*.65,q.x+38,q.y+18-lift*.65,start=190,extent=160,style="arc",outline="#7ce7ff",width=3)
  elif kind in ("elastic","reverse","flick"):
   sign=-1 if kind=="reverse" else 1;off=math.sin(t*math.pi*2)*24*sign
   c.create_line(q.x-25,q.y+10,q.x+off,q.y-16,q.x+25,q.y+10,smooth=True,fill="#ff66d9" if kind!="flick" else "#ff9b57",width=4)
   c.create_oval(q.x+off-5,q.y+3,q.x+off+5,q.y+13,fill="white",outline="#202849",width=2)
  elif kind in ("cut","dash","neon"):
   direction=-1 if t<.5 else 1;c.create_line(q.x-35*direction,q.y+19,q.x,q.y-13,q.x+35*direction,q.y+19,fill="#6beaff" if kind!="dash" else "#fff27a",width=4,arrow="last")
   if kind=="neon":c.create_oval(q.x-28,q.y-25,q.x+28,q.y+25,outline="#ff66d9",width=3)
  elif kind in ("tunnel","double"):
   c.create_arc(q.x-29,q.y-5,q.x+29,q.y+32,start=0,extent=180,style="arc",outline="#b7ff70",width=5)
   c.create_line(q.x-34,q.y+19,q.x+34,q.y+19,fill="#b7ff70",width=3,arrow="last")
   if kind=="double":c.create_line(q.x+30,q.y-2,q.x-30,q.y-2,fill="#7ce7ff",width=3,arrow="last")
  elif kind in ("step","double_step"):
   for n in range(2 if kind=="double_step" else 1):
    a=phase*360+n*180;c.create_arc(q.x-24-n*5,q.y-12-n*5,q.x+24+n*5,q.y+25+n*5,start=a,extent=115,style="arc",outline="#ffe36b" if n==0 else "#7ce7ff",width=4)
  elif kind=="ghost":
   c.create_oval(q.x-22,q.y-23,q.x+22,q.y+22,outline="#a7f4ff",width=3,dash=(3,3));c.create_oval(q.x-31,q.y-29,q.x+31,q.y+28,outline="#a7f4ff",width=2)
  c.create_oval(q.x+12-pulse*12,q.y+8-pulse*10,q.x+22-pulse*12,q.y+18-pulse*10,fill="white",outline="#26334f",width=2)
 def claim_pass(self):
  p=self.default_profile()
  tier=next((i+1 for i in range(30) if i+1 not in p["claimed_pass"] and p["xp"]>=(i+1)*100),None)
  if tier is None:
   self.c.create_text(500,530,text="Jogue partidas e marque gols para liberar o próximo nível!",font=("Arial",10,"bold"),fill="#ffdb8b");return
  item=self.pass_rewards()[tier-1];p["claimed_pass"].append(tier)
  if item not in p["inventory"]:p["inventory"].append(item)
  else:p["coins"]+=150
  self.save();self.menu("pass")
 def buy_dribble(self,name,currency):
  p=self.default_profile()
  if name in p["owned_dribbles"]:return
  cost=500 if currency=="coins" else 3
  if p[currency]<cost:
   self.c.create_text(500,540,text="Saldo insuficiente!",font=("Arial",12,"bold"),fill="#ff9b83");return
  p[currency]-=cost;p["owned_dribbles"].append(name);self.save();self.menu("shop")
 def spin_roulette(self,currency):
  p=self.default_profile();cost=250 if currency=="coins" else 1
  if p[currency]<cost:
   self.c.itemconfigure(self.roulette_result,text="Saldo insuficiente!");return
  p[currency]-=cost
  roll=random.random()
  if roll<.07:rarity="LENDÁRIO";pool=self.ACCESSORIES[1:15]
  elif roll<.28:rarity="ÉPICO";pool=self.ACCESSORIES[15:35]
  else:rarity="RARO";pool=self.ACCESSORIES[35:]
  item=random.choice(pool)
  if item not in p["inventory"]:p["inventory"].append(item);result=f"{rarity}! Você ganhou: {item}"
  else:p["coins"]+=200;result=f"{rarity}! {item} repetido: +200 moedas"
  self.save();self.c.itemconfigure(self.roulette_result,text=result)
  self.c.create_text(500,380,text="RECOMPENSA!",font=("Arial",16,"bold"),fill="#f5df7a")
 def choose_match(self):
  c=self.c;c.delete("all");c.create_rectangle(0,0,W,H,fill="#101426",outline="")
  c.create_text(500,130,text="ESCOLHA OS TIMES",font=("Arial",22,"bold"),fill="#7ce7ff")
  self.blue=tk.StringVar(value="Flamengo");self.red=tk.StringVar(value="Palmeiras")
  c.create_text(230,220,text="AZUL",font=("Arial",12,"bold"),fill="#70c4ff")
  c.create_text(730,220,text="VERMELHO",font=("Arial",12,"bold"),fill="#ff8585")
  tk.OptionMenu(self.root,self.blue,*TEAMS).place(x=140,y=245,width=190,height=36)
  tk.OptionMenu(self.root,self.red,*TEAMS).place(x=640,y=245,width=190,height=36)
  c.create_text(500,360,text="Ganhe moedas e XP jogando. Cada gol vale progresso no Passe!",font=("Arial",11),fill="#b8c6e8")
  c.create_window(500,450,window=self.btn("▶ COMEÇAR PARTIDA",self.start),width=260,height=48)
  c.create_window(500,515,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=38)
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
  self.tackle_cd=2.0;self.slide_t=.48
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
  self.dribble_cd=1.35;self.dribble_t=.72;self.dribble_style=self.default_profile().get("dribble","Pedalada");p.dribble_guard=.78;p.vx+=x*205;p.vy+=y*205
  prof=self.default_profile();prof["dribbles_done"]=prof.get("dribbles_done",0)+1;self.update_badges();self.save()
  self.ball.update(x=p.x+(19 if p.t==0 else -19),y=p.y+max(-5,min(5,p.vy*.035)),o=p,vx=p.vx,vy=p.vy)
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
    threats=[q for q in self.ps if q.t!=p.t and not q.gk and math.hypot(q.x-p.x,q.y-p.y)<76]
    if threats and p.ai_dribble_cd<=0:
     threat=min(threats,key=lambda q:math.hypot(q.x-p.x,q.y-p.y));dx=(p.x-threat.x);dy=(p.y-threat.y);nn=math.hypot(dx,dy) or 1
     dx/=nn;dy/=nn;p.ai_dribble_t=.62;p.ai_dribble_cd=2.6;p.dribble_guard=.58;p.ai_style=random.choice(self.DRIBBLES);p.vx+=dx*175+ (170 if p.t==0 else -170);p.vy+=dy*145
    if (p.t==1 and p.x<410) or (p.t==0 and p.x>590):
     self.kick(p,1 if p.t==0 else -1,325-p.y,500);continue
   elif o is not None and o.t!=p.t:
    defenders=[q for q in self.ps if q.t==p.t and not q.gk]
    pres=min(defenders,key=lambda q:math.hypot(q.x-o.x,q.y-o.y))
    if p is pres:
     tx,ty=o.x,o.y;speed=285
     dist=math.hypot(o.x-p.x,o.y-p.y)
     if p.ai_tackle_cd<=0 and dist<43 and getattr(o,"dribble_guard",0)<=0:
      p.steal+=dt
      if p.steal>=0.20:
       p.ai_tackle_t=.42;p.slide_dir=((o.x-p.x)/(dist or 1),(o.y-p.y)/(dist or 1));p.vx+=p.slide_dir[0]*235;p.vy+=p.slide_dir[1]*235
       b.update(o=p,vx=0.,vy=0.);self.lasttouch=p;self.lastpass=None
       self.toast="CARRINHO DA IA! BOLA RECUPERADA";self.toast_t=.9;p.steal=0.;p.steal_cd=2.4;p.ai_tackle_cd=2.4;o=p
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
   self.add_progress(60,35)
  self.toast="GOOOOOOL!"
  self.toast_t=1.4
  self.ball.update(x=474.,y=245.,vx=0.,vy=0.,o=self.ps[3])
  self.lasttouch=self.ps[3]
  self.lastpass=None
 def update(self,dt):
  if not self.running or self.paused:return
  self.clock-=dt;self.anim_t+=dt;self.goal_t=max(0.,self.goal_t-dt);self.tackle_cd=max(0.,self.tackle_cd-dt);self.dribble_cd=max(0.,self.dribble_cd-dt);self.slide_t=max(0.,self.slide_t-dt);self.dribble_t=max(0.,self.dribble_t-dt)
  for actor in self.ps:
   actor.ai_tackle_t=max(0.,actor.ai_tackle_t-dt);actor.ai_tackle_cd=max(0.,actor.ai_tackle_cd-dt);actor.ai_dribble_t=max(0.,actor.ai_dribble_t-dt);actor.ai_dribble_cd=max(0.,actor.ai_dribble_cd-dt);actor.dribble_guard=max(0.,actor.dribble_guard-dt)
  if self.clock<=0:
   self.running=False;s=self.stats();s["matches"]+=1
   won=self.score[0]>self.score[1]
   if won:self.default_profile()["wins"]=self.default_profile().get("wins",0)+1
   self.add_progress(100 if won else 30,180 if won else 90)
   self.update_badges();self.save();self.menu("lobby");return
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
   moving=math.hypot(q.vx,q.vy)>22
   frame=int(self.anim_t*10)%4 if moving else 0
   bob=(1 if moving and frame in (1,3) else 0)
   tackling=(q is self.ps[self.active] and self.slide_t>0) or q.ai_tackle_t>0
   slide_dir=self.slide_dir if q is self.ps[self.active] else q.slide_dir
   if tackling:
    dx,dy=slide_dir
    c.create_line(q.x-dx*42,q.y-dy*42,q.x-dx*12,q.y-dy*12,fill="#fff0a0",width=9,capstyle="round")
    c.create_line(q.x-dx*34-dy*5,q.y-dy*34+dx*5,q.x-dx*8-dy*5,q.y-dy*8+dx*5,fill="#d8f36b",width=3)
    c.create_oval(q.x-18,q.y+8,q.x+18,q.y+18,fill="#d7e7b4",outline="#263d25",width=2)
   actor_dribbling=(q is self.ps[self.active] and self.dribble_t>0) or q.ai_dribble_t>0
   if actor_dribbling:
    c.create_line(q.x-18,q.y+17,q.x+18,q.y+17,fill="#ffe36b",width=3)
    c.create_text(q.x,q.y-34,text="✦",font=("Arial",16,"bold"),fill="#fff09a")
   prof=self.profile() if q is self.ps[self.active] else {"hair":"Curto Preto","shirt":"Padrão","accessory":"Sem acessório"}
   self.draw_match_avatar(q,prof,self.anim_t*13+q.r*1.7)
   if q is self.ps[self.active] and self.dribble_t>0:
    self.draw_dribble_animation(q,self.dribble_style,1-self.dribble_t/.72)
   elif q.ai_dribble_t>0:
    self.draw_dribble_animation(q,q.ai_style,1-q.ai_dribble_t/.62)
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
  c.create_rectangle(810,565,980,605,fill="#7ce7ff",outline="#f3ffc0",width=3)
  c.create_text(895,585,text="PEDIR A BOLA  [C]",font=("Arial",10,"bold"),fill="#142016")
  ttxt=f"E CARRINHO {self.tackle_cd:.1f}s" if self.tackle_cd>0 else "E CARRINHO OK"
  dtxt=f"Q DRIBLE {self.dribble_cd:.1f}s" if self.dribble_cd>0 else "Q DRIBLE OK"
  c.create_text(965,621,text=ttxt,font=("Arial",9,"bold"),fill="#ffcf69" if self.tackle_cd>0 else "#c8f27a",anchor="e")
  c.create_text(965,640,text=dtxt,font=("Arial",9,"bold"),fill="#ffcf69" if self.dribble_cd>0 else "#c8f27a",anchor="e")
  if self.charging:c.create_rectangle(420,585,580,596,fill="#253c2c",outline="white");c.create_rectangle(422,587,422+min(156,self.charge/1.2*156),594,fill="#7ce7ff",outline="")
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


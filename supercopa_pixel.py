import tkinter as tk, math, random, json, time, hashlib, os, uuid, urllib.request, urllib.error, urllib.parse, threading, ctypes, base64, io, socket, unicodedata
import urllib3
from auto_updater import schedule_auto_update
from tkinter import simpledialog, messagebox, ttk, filedialog
from PIL import Image, ImageDraw, ImageTk, ImageOps
try:
 import winsound
 import wave, array
except ImportError:
 winsound=None
from pathlib import Path
BASE=Path(__file__).parent; AS=BASE/"assets"; SAVE=Path.home()/"supercopa_pixel_career.json"
# Pool thread-safe com keep-alive: reaproveita TCP/TLS entre os workers curtos
# de sincroniza??o, evitando negociar uma conex?o HTTPS nova a cada pacote.
CLOUD_HTTP_POOL=urllib3.PoolManager(num_pools=4,maxsize=16,block=True,retries=False)
CLOUD_HTTP_TIMEOUT=urllib3.Timeout(connect=5.0,read=25.0)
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

GAME_VERSION = '4.9.1'
UPDATE_HISTORY = [
 ('v4.9.1','2026-12-07','Servidor Fly alinhado à porta 8080; carregamento sob demanda de cosméticos para acelerar a inicialização e evitar janela sem resposta'),
 ('v4.9.0','2026-12-07','Correção da tela de resultado que era sobrescrita no último quadro; FPS padrão em 120, migração automática de configurações antigas e ciclo de renderização otimizado'),
 ('v4.8.1','2026-12-05','Ranqueada 1v1 reconstruida com estado compartilhado no PostgreSQL, sincronizacao de posse e chutes dos dois lados, saida central, resultado e pontuacao; API aceita chutes carregados de ate 1.280 (API 1.14.1)'),

 ('v4.7.2','2026-12-05','Ajustes finais de acentuacao no inventario, cartas e catalogo de clubes e selecoes'),
 ('v4.7.1','2026-12-05','Textos corrigidos, carta redesenhada e provador de personagem giratório'),
 ('v4.7.0','2026-12-05','Inventário por categorias, Card Market com 120 cartas e carta OWNER'),
 ('v4.6.1','2026-12-05','Loja rotativa com preços e raridades definidos pela API'),
 ('v4.6.0','2026-12-05','Loja rotativa com 100 cosméticos e vitrine renovada a cada 2 horas'),
 ('v4.5.0','2026-12-05','Fila ranqueada humana, saída central sincronizada e goleiros na área'),
 ('v4.4.8','2026-12-05','Correções de matchmaking, cronômetro e goleiros'),
 ('v4.4.0','2026-12-05','Partidas ranqueadas 1v1 com dois jogadores e goleiros automáticos'),
 ('v4.3.0','2026-12-05','Perfis, patentes e presença no Discord'),
 ('v4.1.0','2026-12-05','Mercy Rule, tela de resultado e revanche direta'),
 ('v4.0.0','2026-12-05','Gramado procedural, sombras dinâmicas e melhorias visuais'),
]

def calculate_frame_schedule(limit,frame_start,frame_end,previous_deadline=0.0,previous_mode=None):
 normalized=str(limit).strip().lower()
 # Tkinter/Windows fica mais estavel em 120 FPS do que em loop ilimitado.
 if normalized in ("ilimitado","maximo","máximo","unlimited","max"):
  normalized="120"
 try:target=max(15,min(360,int(normalized)))
 except (TypeError,ValueError):target=60
 if previous_mode!=target:previous_deadline=0.0
 interval=1.0/target
 deadline=(previous_deadline if previous_deadline>0 else frame_start)+interval
 if deadline<=frame_end:deadline=frame_end+interval
 return max(0,math.ceil((deadline-frame_end)*1000.0)),deadline,target
class Player:
 def __init__(self,t,x,y,r): self.t=t;self.x=x;self.y=y;self.vx=0.;self.vy=0.;self.r=r;self.gk=r==0;self.cd=0.;self.st=1.;self.steal=0.;self.steal_cd=0.;self.ai_tackle_t=0.;self.ai_tackle_cd=0.;self.ai_dribble_t=0.;self.ai_dribble_cd=0.;self.dribble_guard=0.;self.ai_style="Pedalada";self.slide_dir=(1.,0.)
class Game:
 def __init__(self,root):
  self.root=root;root.title("SUPER COPA PIXEL FOOTBALL • v"+GAME_VERSION);root.geometry("1000x650");root.resizable(True,True);root.configure(bg="#101426")
  self.timer_resolution_active=False
  self._presence_refresh_at=0.0
  self.discord_rank_data={}
  self._discord_rank_refresh_at=0.0
  self.c=tk.Canvas(root,width=W,height=H,highlightthickness=0,bg="#101426");self.c.pack(expand=True)
  self.keys=set();self.mouse=(850,325);self.running=False;self.paused=False;self.last=time.perf_counter();self.fps=0.0;self.fps_frames=0;self.fps_stamp=self.last;self.ping_ms=None;self._ranked_ping_samples=[];self.display_mode="window";self.user="";self.profiles={};self.cloud_token=None;self.is_owner=False;self.cloud_sync_lock=threading.Lock();self.cloud_config_path=BASE/"cloud_config.json"
  DEFAULT_API_URL="https://supercopa-pixel.fly.dev"
  LEGACY_API_URL="https://supercopa-pixel-api.onrender.com"
  self.api_servers={"Fly.io":DEFAULT_API_URL,"Render":LEGACY_API_URL}
  try:self.cloud_url=json.loads(self.cloud_config_path.read_text(encoding="utf8")).get("api_url","").strip().rstrip("/")
  except:self.cloud_url=""
  # Migra automaticamente instalações antigas do endpoint Render para o Fly.
  if not self.cloud_url or self.cloud_url==LEGACY_API_URL:
   self.cloud_url=DEFAULT_API_URL
   try:self.cloud_config_path.write_text(json.dumps({"api_url":self.cloud_url},indent=2),encoding="utf8")
   except Exception as e:print("Cloud config:",e)
  self.settings_path=Path.home()/"supercopa_pixel_settings.json"
  self.login_store_path=Path.home()/".supercopa_pixel_login.json"
  self.settings={"theme":"Neon","ui_scale":100,"show_fps":True,"music_enabled":True,"music_volume":45,"sfx_volume":75,"graphics_quality":"Alta","target_fps":"120","particles":True,"camera_shake":True,"camera_zoom":100,"auto_reconnect":True,"aim_assist":False,"colorblind_mode":"Desativado","reduce_motion":False,"large_text":False,"keybinds":{"up":"w","down":"s","left":"a","right":"d","shoot":"f","pass":"v","tackle":"e","dribble":"q","celebrate":"x","request":"c","switch":"tab","sprint":"shift_l"}}
  try:self.settings.update(json.loads(self.settings_path.read_text(encoding="utf-8-sig")))
  except Exception as e:print("Settings file:",e)
  if str(self.settings.get("target_fps","120")).strip().lower() in ("ilimitado","maximo","máximo","unlimited","max"):
   self.settings["target_fps"]="120"
   try:self.settings_path.write_text(json.dumps(self.settings,ensure_ascii=False,indent=2),encoding="utf-8")
   except Exception as e:print("FPS settings migration:",e)
  self.load()
  self.particles=[]
  self.music_path=AS/"music"/"supercopa_original.wav"
  self.music_playing=False
  self.keybinds={"up":"w","down":"s","left":"a","right":"d","shoot":"f","pass":"v","tackle":"e","dribble":"q","celebrate":"x","request":"c","switch":"tab","sprint":"shift_l"}
  self.keybinds.update(self.settings.get("keybinds",{}))
  self.init_controller()
  self.start_music()
  try:
   from discord_presence import DiscordPresence
   self.discord_presence=DiscordPresence();self.discord_presence.start()
  except Exception as e:
   self.discord_presence=None;print("Discord Rich Presence:",e)
  try:root.iconbitmap(str(BASE/"supercopapixel.ico"))
  except Exception as e:print("Window icon:",e)
  self.img={}
  for k,f in {"login":"login_bg.png","ball":"ball.png","pitch":"pitch.png","sheet":"players_sheet.png","play":"play_banner.png","pblue0":"player_blue_0.png","pred0":"player_red_0.png","pblue1":"player_blue_1.png","pred1":"player_red_1.png","pblue2":"player_blue_2.png","pred2":"player_red_2.png","pblue3":"player_blue_3.png","pred3":"player_red_3.png","blue_frames":[f"player_blue_{i}.png" for i in range(4)],"red_frames":[f"player_red_{i}.png" for i in range(4)],"balls":[f"ball_{i}.png" for i in range(4)]}.items():
   try:
    if isinstance(f,list):self.img[k]=[tk.PhotoImage(file=AS/name) for name in f]
    else:self.img[k]=tk.PhotoImage(file=AS/f)
   except Exception as e:print("Asset:",f,e)
  try:
   self.img["brand_full"]=tk.PhotoImage(file=AS/"supercopapixel2.png")
   self.img["brand"]=self.img["brand_full"].subsample(4,4)
   root.iconphoto(True,self.img["brand"])
  except Exception as e:print("Brand image:",e)
  # Carrega imagens cosméticas sob demanda para evitar congelar a janela ao abrir.
  self.acc_imgs={};self.acc_match_imgs={};self.acc_preview_imgs={}
  self.hair_imgs={};self.hair_match_imgs={}
  self.team_imgs={}
  for team in TEAMS:
   fn=team.replace("ã","a").replace("á","a").replace("é","e").replace("ó","o").replace("í","i").replace("ç","c").replace("-","_").replace(" ","_").lower()+".png"
   try:self.team_imgs[team]=tk.PhotoImage(file=AS/"teams"/fn)
   except Exception as e:print("Team crest:",team,e)
  self.c.bind("<Motion>",lambda e:setattr(self,"mouse",(e.x,e.y)))
  self.c.bind("<ButtonPress-1>",self.press);self.c.bind("<ButtonRelease-1>",self.release);self.c.bind("<Button-3>",self.passing)
  root.bind_all("<KeyPress>",self.down);root.bind_all("<KeyRelease>",self.key_release)
  root.bind("<F11>",lambda e:self.set_display_mode("fullscreen"))
  root.bind("<F10>",lambda e:self.set_display_mode("bordered"))
  self.field_texture_img=self.build_field_texture()
  self.crowd_img=self.build_crowd_image()
  self.goal_img=self.build_goal_image()
  self.menu("login");self.check_cloud_health()
  # Inicia o relogio so depois de carregar os assets; evita contar o tempo de inicializacao como FPS baixo.
  self.last=time.perf_counter();self.fps_stamp=self.last;self.fps_frames=0
  self.root.after(1,self.tick)
 def accessory_image(self,name,variant="icon"):
  cache={"icon":self.acc_imgs,"match":self.acc_match_imgs,"preview":self.acc_preview_imgs}.get(variant,self.acc_imgs)
  if name in cache:return cache[name]
  try:
   index=self.ACCESSORIES.index(name)
   folder={"icon":"accessories","match":"accessories_match","preview":"accessories_preview"}.get(variant,"accessories")
   image=tk.PhotoImage(file=AS/folder/f"acc_{index:02d}.png")
   cache[name]=image
   return image
  except (ValueError,tk.TclError,OSError):return None
 def hair_match_image(self,name):
  if name in self.hair_match_imgs:return self.hair_match_imgs[name]
  try:
   index=self.HAIRS.index(name)
   image=tk.PhotoImage(file=AS/"hair"/f"hair_{index:02d}.png").subsample(2,2)
   self.hair_match_imgs[name]=image
   return image
  except (ValueError,tk.TclError,OSError):return None
 def build_field_texture(self):
  # Textura leve pré-renderizada: adiciona profundidade sem gerar milhares de itens no Canvas.
  rng=random.Random(404)
  img=Image.new("RGBA",(W,H),(0,0,0,0));d=ImageDraw.Draw(img)
  for x in range(0,W,80):
   alpha=7 if (x//80)%2 else 3
   d.rectangle((x,68,x+39,H-42),fill=(220,255,210,alpha))
  for _ in range(1800):
   x=rng.randrange(18,W-18);y=rng.randrange(82,H-52)
   if rng.random()<.55:color=(225,255,210,rng.randrange(5,13))
   else:color=(5,35,15,rng.randrange(4,11))
   d.point((x,y),fill=color)
  return ImageTk.PhotoImage(img)
 def build_crowd_image(self):
  # Renderiza a arquibancada uma vez em alta resolução e reutiliza como um único sprite.
  scale=1
  img=Image.new("RGBA",(W*scale,H*scale),(0,0,0,0))
  d=ImageDraw.Draw(img)
  palette=["#66899a","#168bd2","#d83c4c","#d5a943","#43a66b","#9b70d0","#c46c3d","#46c5bd"]
  skins=["#f2c6a0","#d89a70","#a96848","#f0b98b","#80513c"]
  for side in (0,1):
   x0=4 if side==0 else 920
   x1=80 if side==0 else 996
   # Clear a full goal tunnel between the two stand sections.
   d.rectangle((x0*scale,70*scale,x1*scale,210*scale),fill="#17232c",outline="#52616d",width=2*scale)
   d.rectangle((x0*scale,430*scale,x1*scale,580*scale),fill="#17232c",outline="#52616d",width=2*scale)
   for row in range(10):
    y=82+row*49
    if 210 <= y <= 430: continue
    d.rectangle((x0*scale,(y+25)*scale,x1*scale,(y+31)*scale),fill="#344653")
    for col in range(4):
     x=x0+8+col*17+(row%2)*3
     shirt=palette[(row*7+col*3+side*2)%len(palette)]
     skin=skins[(row*3+col+side)%len(skins)]
     # Assento, braços, camisa, rosto e cabelo em blocos pixelados.
     d.rectangle(((x-5)*scale,(y+14)*scale,(x+7)*scale,(y+25)*scale),fill="#263b49")
     d.rectangle(((x-5)*scale,(y+2)*scale,(x-2)*scale,(y+13)*scale),fill=skin)
     d.rectangle(((x+4)*scale,(y+2)*scale,(x+7)*scale,(y+13)*scale),fill=skin)
     d.rectangle(((x-3)*scale,(y+3)*scale,(x+5)*scale,(y+17)*scale),fill=shirt,outline="#101c28")
     d.rectangle(((x-2)*scale,(y-6)*scale,(x+4)*scale,(y+2)*scale),fill=skin)
     d.rectangle(((x-2)*scale,(y-8)*scale,(x+4)*scale,(y-6)*scale),fill="#30252a")
     d.point(((x+2)*scale,(y-2)*scale),fill="#17202b")
     if (row+col+side)%7==0:
      flag="#f5d34e" if (row+col)%2 else "#70dcff"
      d.rectangle(((x-7)*scale,(y-19)*scale,(x+8)*scale,(y-12)*scale),fill=flag,outline="#17202b")
      d.line((x*scale,(y-12)*scale,x*scale,(y+1)*scale),fill="#718f8d",width=scale)
   d.rectangle((x0*scale,70*scale,x1*scale,76*scale),fill="#71808b")
   d.rectangle((x0*scale,574*scale,x1*scale,580*scale),fill="#71808b")
  img=img.resize((W,H),Image.Resampling.LANCZOS)
  return ImageTk.PhotoImage(img)
 def build_goal_image(self):
  # Redes estaticas sao rasterizadas uma unica vez, em vez de recriar ~50 linhas por frame.
  img=Image.new("RGBA",(W,H),(0,0,0,0));d=ImageDraw.Draw(img)
  for gx,inside in ((80,-1),(920,1)):
   back=gx+inside*104;top,bottom=242,408
   d.rectangle((min(gx,back),top+5,max(gx,back),bottom-5),fill="#153b32",outline="#a9c7ad",width=2)
   for yy in range(top+12,bottom-4,12):d.line((back,yy,gx,yy),fill="#9bc3a8",width=2)
   for xx in range(min(gx,back)+10,max(gx,back),12):d.line((xx,top+5,xx,bottom-5),fill="#9bc3a8",width=2)
   d.line((gx,top,gx,bottom),fill="#ffffff",width=10)
   d.line((back,top,gx,top),fill="#ffffff",width=8)
   d.line((back,bottom,gx,bottom),fill="#ffffff",width=8)
   d.line((back+inside*3,top+7,back+inside*3,bottom-7),fill="#547d68",width=3)
  return ImageTk.PhotoImage(img)
 def set_display_mode(self,mode):
  self.display_mode=mode
  try:
   if mode=="fullscreen":
    self.root.state("normal")
    self.root.overrideredirect(True)
    self.root.attributes("-fullscreen",True)
   elif mode=="bordered":
    self.root.attributes("-fullscreen",False)
    self.root.overrideredirect(False)
    self.root.state("zoomed")
   else:
    self.root.attributes("-fullscreen",False)
    self.root.overrideredirect(False)
    self.root.state("normal")
    self.root.geometry("1000x650")
  except Exception as e:
   print("Display mode:",e)
 def load(self):
  try:self.profiles=json.loads(SAVE.read_text(encoding="utf8"))
  except:self.profiles={}
 def save(self):
  try:SAVE.write_text(json.dumps(self.profiles,ensure_ascii=False,indent=2),encoding="utf8")
  except:pass
  if self.cloud_token and self.user and self.cloud_sync_lock.acquire(False):
   profile=dict(self.profiles.get(self.user,{}));token=self.cloud_token
   def worker():
    try:self.cloud_request("PUT","/profile",{"profile":profile},token)
    except Exception as e:print("Cloud profile sync:",e)
    finally:self.cloud_sync_lock.release()
   threading.Thread(target=worker,daemon=True).start()
 def cloud_request(self,method,path,data=None,token=None):
  if not self.cloud_url:raise RuntimeError("Servidor na nuvem ainda não configurado")
  body=None if data is None else json.dumps(data,ensure_ascii=False).encode("utf8")
  headers={"Content-Type":"application/json"}
  if token:headers["Authorization"]="Bearer "+token
  try:
   response=CLOUD_HTTP_POOL.request(method,self.cloud_url+path,body=body,headers=headers,timeout=CLOUD_HTTP_TIMEOUT,preload_content=True)
   try:result=json.loads(response.data.decode("utf8")) if response.data else {}
   except Exception:result={}
   if response.status>=400:
    message=result.get("detail",f"HTTP {response.status}") if isinstance(result,dict) else f"HTTP {response.status}"
    raise RuntimeError(str(message))
   return result
  except urllib3.exceptions.HTTPError as e:
   raise RuntimeError("Falha na conexão com o servidor: "+str(e))
 def logout(self):
  self.cloud_token=None;self.user="";self.is_owner=False;self.presence_started=False
  self.menu("login")
 def configure_cloud(self):
  choice=messagebox.askyesnocancel(
   "Servidor da Supercopa Pixel",
   "Escolha o servidor da nuvem:\n\nSIM = Fly.io (São Paulo) • recomendado para ranqueadas\nNÃO = Render (alternativo)\nCANCELAR = manter o atual",
   parent=self.root)
  if choice is None:return
  value=self.api_servers["Fly.io" if choice else "Render"]
  previous=self.cloud_url
  self.cloud_url=value
  try:
   health=self.cloud_request("GET","/health")
   if not isinstance(health,dict) or not health.get("ok"):raise RuntimeError("O servidor não confirmou o health check")
   self.cloud_config_path.write_text(json.dumps({"api_url":value},indent=2),encoding="utf8")
  except Exception as e:
   self.cloud_url=previous
   self.auth_msg.config(text="Servidor não validado; mantive o anterior: "+str(e)[:75],fg="#ff9b83");return
  self.auth_msg.config(text=("Fly.io" if choice else "Render")+" selecionado e testado. Entre na sua conta.",fg="#9ef2b0")
 def stats(self):return self.profiles.setdefault(self.user,{"goals":0,"assists":0,"saves":0,"matches":0})
 ACCESSORIES=["Boné Neon","Coroa Dourada","Coroa Rubi","Coroa Safira","Coroa Esmeralda","Chifres de Fogo","Chifres de Gelo","Orelhas de Gato","Orelhas de Coelho","Máscara Ninja","Máscara Oni","Óculos Pixel","Óculos Estrela","Óculos Dourados","Fone Gamer","Headset Neon","Tiara Rosa","Tiara Celeste","Bandana Vermelha","Bandana Azul","Capuz Sombrio","Capuz Fantasma","Halo Celestial","Asas de Anjo","Asas Demoníacas","Mochila Foguete","Mochila Dragão","Mochila Tubarão","Espada nas Costas","Katana Neon","Aura de Raios","Aura de Fogo","Aura de Gelo","Aura Cósmica","Rastro de Estrelas","Rastro de Chamas","Luvas Douradas","Luvas de Boxe","Bracelete Rubi","Bracelete Safira","Cachecol de Inverno","Cachecol Flamejante","Capa Real","Capa Sombria","Capa Galáctica","Ombreira Dourada","Ombreira Espinhosa","Asas Cyber","Coroa Pixel","Chapéu de Mago","Chapéu Pirata","Chapéu de Cowboy","Máscara de Raposa","Máscara de Lobo","Máscara de Dragão","Pet Mini Slime","Pet Mini Fantasma","Pet Mini Dragão","Pet Capivara","Pet Foguinho","Partículas Rosa","Partículas Azuis","Partículas Douradas","Partículas Arco-Íris","Capacete Cyber","Coroa de Cristal","Chapéu Samurai","Chapéu de Chef","Chapéu de Festa","Máscara Tech","Máscara de Caveira","Óculos VR","Óculos Coração","Óculos Estilo","Chifres Galácticos","Orelhas de Raposa","Orelhas de Urso","Aurora Boreal","Aura Elétrica","Aura Sombria","Aura Solar","Rastro de Neon","Rastro Congelante","Mochila Jetpack","Mochila Tática","Escudo nas Costas","Arco de Energia","Asas de Fênix","Asas de Cristal","Capa de Lenda","Capa de Fênix","Cachecol Neon","Gravata Dourada","Colar de Rubi","Luvas Neon","Luvas de Gelo","Manoplas Cyber","Ombreira Neon","Ombreira de Dragão","Pet Corujinha","Pet Raposinha","Pet Pinguim","Pet Robô","Pet Estrelinha"]
 DRIBBLES=["Pedalada","Elástico","Chapéu","Corte Seco","Caneta","Lambreta","Giro 360","Finta Relâmpago","Drible Fantasma","Corte Croqueta","Pedalada Dupla","Elástico Invertido","Finta Neon","Giro do Rei","Chapéu Duplo"]
 CELEBRATIONS=["Clássica","Salto do Craque","Deslizada","Coração","Dança Neon","Rei do Campo","Raio Vitorioso","Giro Cósmico","Pose de Lenda","Chuva de Estrelas","Dança Pixel","Soco no Ar","Congelou","Explosão Neon","Coração Dourado","Toque de Mágica"]
 EMOJI_ITEMS=[
  ("laugh","😂","RISADA","Raro",150),("cry","😭","CHORO","Raro",150),("love","😍","APAIXONADO","Épico",300),
  ("cool","😎","ESTILOSO","Raro",180),("fire","🔥","FOGO","Épico",320),("ball","⚽","CRAQUE","Raro",160),
  ("crown","👑","REI DO JOGO","Lendário",550),("skull","💀","SEM CHANCE","Épico",300),("clown","🤡","PALHAÇO","Raro",180),
  ("devil","😈","DIABINHO","Épico",350),("ice","🥶","GELOU","Épico",320),("mind","🤯","INSANO","Lendário",600),
  ("clap","👏","APLAUSOS","Raro",150),("strong","💪","FOCO","Raro",170),("heart","❤️","CORAÇÃO","Raro",160),
  ("broken","💔","QUEBROU","Épico",280),("handshake","🤝","RESPEITO","Raro",180),("target","🎯","NA MOSCA","Épico",300),
  ("rocket","🚀","DECOLANDO","Épico",350),("spark","✨","BRILHOU","Raro",190),("angry","😤","NA RAÇA","Raro",180),
  ("party","🥳","FESTA","Lendário",500),("monkey","🙈","NÃO VI","Raro",170),("salute","🫡","RESPEITO","Épico",300),
  ("goat","🐐","O GOAT","Lendário",650),("lightning","⚡","RELÂMPAGO","Épico",350),("hundred","💯","100 POR CENTO","Raro",220),
  ("glove","🧤","PAREDÃO","Épico",320),("wink","😉","PISCADINHA","Raro",160),("star","⭐","ESTRELA","Lendário",500)]
 EMOJI_STARTER=["laugh","cry","love","cool"]
 CELEBRATION_SYMBOLS={"Clássica":"✦","Salto do Craque":"⬆","Deslizada":"★","Coração":"♥","Dança Neon":"♫","Rei do Campo":"♛","Raio Vitorioso":"⚡","Giro Cósmico":"☄","Pose de Lenda":"♜","Chuva de Estrelas":"✧","Dança Pixel":"♪","Soco no Ar":"✊","Congelou":"❄","Explosão Neon":"✹","Coração Dourado":"♡","Toque de Mágica":"✧"}
 HAIRS=["Curto Preto","Moicano","Degradê","Cacheado","Espetado","Franja","Longo","Rosa Neon","Azul Neon","Loiro","Branco","Vermelho"]
 SHIRTS=["Padrão","Preta","Branca","Vermelha","Azul","Verde","Roxa","Dourada","Neon"]
 def profile(self):
  return self.profiles.setdefault(self.user,{})
 def default_profile(self):
  p=self.profile()
  p.setdefault("id","SC-"+uuid.uuid4().hex[:8].upper())
  for k,v in {"goals":0,"assists":0,"saves":0,"matches":0,"wins":0,"playtime_seconds":0,"coins":500,"rubies":0,"xp":0,"level":1,"claimed_pass":[],"inventory":["Sem acessório"],"owned_dribbles":["Pedalada"],"owned_hairs":["Curto Preto"],"hair":"Curto Preto","shirt":"Padrão","accessory":"Sem acessório","dribble":"Pedalada","badges":[],"owned_celebrations":["Clássica"],"celebration":"Clássica","owned_emojis":["laugh","cry","love","cool"],"equipped_emojis":["laugh","cry","love","cool"]}.items():p.setdefault(k,v)
  # Normaliza os níveis resgatados para evitar duplicidade entre perfil local e nuvem.
  try:p["claimed_pass"]=sorted({int(t) for t in p.get("claimed_pass",[]) if 1<=int(t)<=30})
  except (TypeError,ValueError):p["claimed_pass"]=[]
  if getattr(self,"is_owner",False):p["badges"]=list(self.BADGE_INFO.keys())
  self.save()
  return p
 def pass_rewards(self):
  return ["Boné Neon","Óculos Pixel","Bandana Vermelha","Orelhas de Gato","Luvas Douradas","Aura de Raios","Máscara Ninja","Fone Gamer","Coroa Esmeralda","Mochila Foguete","Asas de Anjo","Capuz Sombrio","Pet Mini Slime","Katana Neon","Capa Real","Chifres de Gelo","Óculos Estrela","Aura Cósmica","Mochila Dragão","Máscara Oni","Asas Cyber","Coroa Safira","Pet Mini Dragão","Rastro de Estrelas","Capa Galáctica","Coroa Rubi","Máscara de Dragão","Partículas Douradas","Asas Demoníacas","Coroa Dourada"]
 BADGE_INFO={
  "10G":("ARTILHEIRO","10 gols","gold"),"25G":("MATADOR","25 gols","gold"),"50G":("LENDÁRIO","50 gols","gold"),"100G":("GOLEADOR","100 gols","gold"),
  "10A":("GARÇOM","10 assistências","blue"),"25A":("MAESTRO","25 assistências","blue"),"50A":("PLAYMAKER","50 assistências","blue"),
  "10S":("MURALHA","10 defesas","cyan"),"25S":("PAREDÃO","25 defesas","cyan"),"50S":("GOLEIRO DE AÇO","50 defesas","cyan"),
  "10T":("DEDICADO","10 partidas","purple"),"25T":("VETERANO","25 partidas","purple"),"50T":("IMPARÁVEL","50 partidas","purple"),
  "10D":("DRIBLADOR","10 dribles","pink"),"25D":("MÁGICO","25 dribles","pink"),"50D":("REI DO DRIBLE","50 dribles","pink"),
  "1W":("PRIMEIRA VITÓRIA","vença 1 partida","green"),"10W":("CAMPEÃO","10 vitórias","green"),"25W":("DOMINANTE","25 vitórias","green"),
  "G150":('GOLEADOR PRO','150 gols','gold'),
  "G200":('MATADOR SUPREMO','200 gols','gold'),
  "G300":('LENDA DOS GOLS','300 gols','gold'),
  "G400":('CANHÃO','400 gols','gold'),
  "G500":('FENÔMENO','500 gols','gold'),
  "G650":('ÍCONE DA ÁREA','650 gols','gold'),
  "G800":('MÁQUINA DE GOLS','800 gols','gold'),
  "G1000":('MILENAR','1.000 gols','gold'),
  "G1250":('LENDÁRIO ABSOLUTO','1.250 gols','gold'),
  "G1500":('IMORTAL','1.500 gols','gold'),
  "A75":('GARÇOM DE ELITE','75 assistências','blue'),
  "A100":('CÉREBRO DO TIME','100 assistências','blue'),
  "A150":('MESTRE DAS ASSISTÊNCIAS','150 assistências','blue'),
  "A200":('ARQUITETO','200 assistências','blue'),
  "A300":('VISÃO DE JOGO','300 assistências','blue'),
  "A400":('MAESTRO SUPREMO','400 assistências','blue'),
  "A600":('LÍDER DE PASSES','600 assistências','blue'),
  "A800":('REI DA CRIAÇÃO','800 assistências','blue'),
  "S75":('DEFESA DE ELITE','75 defesas','cyan'),
  "S100":('PAREDE HUMANA','100 defesas','cyan'),
  "S150":('GUARDIÃO','150 defesas','cyan'),
  "S200":('MURALHA SUPREMA','200 defesas','cyan'),
  "S300":('INTRANSPONÍVEL','300 defesas','cyan'),
  "S500":('LENDA DO GOL','500 defesas','cyan'),
  "W50":('BICAMPEÃO','50 vitórias','green'),
  "W75":('TRICAMPEÃO','75 vitórias','green'),
  "W100":('CENTENÁRIO','100 vitórias','green'),
  "W150":('DOMÍNIO TOTAL','150 vitórias','green'),
  "W250":('CAMPEÃO ETERNO','250 vitórias','green'),
  "W500":('LENDAS DO CLUBE','500 vitórias','green'),
  "OWNER":("OWNER","criador do projeto","owner"),
  "OWNER_1V1":("DERRUBOU O DONO","vença do OWNER em uma ranqueada 1v1","owner"),
  "OWNER_SQUAD":("ELENCO DO DONO","faça parte do squad oficial do OWNER","owner"),
  "OWNER_FRIEND":("CONTATO VIP","tenha o OWNER na sua lista de amigos","owner")}
 BADGE_INFO={
  "10G":("ARTILHEIRO","10 gols","gold"),"25G":("MATADOR","25 gols","gold"),"50G":("LENDÁRIO","50 gols","gold"),"100G":("GOLEADOR","100 gols","gold"),
  "10A":("GARÇOM","10 assistências","blue"),"25A":("MAESTRO","25 assistências","blue"),"50A":("PLAYMAKER","50 assistências","blue"),
  "10S":("MURALHA","10 defesas","cyan"),"25S":("PAREDÃO","25 defesas","cyan"),"50S":("GOLEIRO DE AÇO","50 defesas","cyan"),
  "10T":("DEDICADO","10 partidas","purple"),"25T":("VETERANO","25 partidas","purple"),"50T":("IMPARÁVEL","50 partidas","purple"),
  "10D":("DRIBLADOR","10 dribles","pink"),"25D":("MÁGICO","25 dribles","pink"),"50D":("REI DO DRIBLE","50 dribles","pink"),
  "1W":("PRIMEIRA VITÓRIA","vença 1 partida","green"),"10W":("CAMPEÃO","10 vitórias","green"),"25W":("DOMINANTE","25 vitórias","green"),
  "G150":('GOLEADOR PRO','150 gols','gold'),
  "G200":('MATADOR SUPREMO','200 gols','gold'),
  "G300":('LENDA DOS GOLS','300 gols','gold'),
  "G400":('CANHÃO','400 gols','gold'),
  "G500":('FENÔMENO','500 gols','gold'),
  "G650":('ÍCONE DA ÁREA','650 gols','gold'),
  "G800":('MÁQUINA DE GOLS','800 gols','gold'),
  "G1000":('MILENAR','1.000 gols','gold'),
  "G1250":('LENDÁRIO ABSOLUTO','1.250 gols','gold'),
  "G1500":('IMORTAL','1.500 gols','gold'),
  "A75":('GARÇOM DE ELITE','75 assistências','blue'),
  "A100":('CÉREBRO DO TIME','100 assistências','blue'),
  "A150":('MESTRE DAS ASSISTÊNCIAS','150 assistências','blue'),
  "A200":('ARQUITETO','200 assistências','blue'),
  "A300":('VISÃO DE JOGO','300 assistências','blue'),
  "A400":('MAESTRO SUPREMO','400 assistências','blue'),
  "A600":('LÍDER DE PASSES','600 assistências','blue'),
  "A800":('REI DA CRIAÇÃO','800 assistências','blue'),
  "S75":('DEFESA DE ELITE','75 defesas','cyan'),
  "S100":('PAREDE HUMANA','100 defesas','cyan'),
  "S150":('GUARDIÃO','150 defesas','cyan'),
  "S200":('MURALHA SUPREMA','200 defesas','cyan'),
  "S300":('INTRANSPONÍVEL','300 defesas','cyan'),
  "S500":('LENDA DO GOL','500 defesas','cyan'),
  "W50":('BICAMPEÃO','50 vitórias','green'),
  "W75":('TRICAMPEÃO','75 vitórias','green'),
  "W100":('CENTENÁRIO','100 vitórias','green'),
  "W150":('DOMÍNIO TOTAL','150 vitórias','green'),
  "W250":('CAMPEÃO ETERNO','250 vitórias','green'),
  "W500":('LENDAS DO CLUBE','500 vitórias','green'),
  "OWNER":("OWNER","criador do projeto","owner"),
  "OWNER_1V1":("DERRUBOU O DONO","vença do OWNER em uma ranqueada 1v1","owner"),
  "OWNER_SQUAD":("ELENCO DO DONO","faça parte do squad oficial do OWNER","owner"),
  "OWNER_FRIEND":("CONTATO VIP","tenha o OWNER na sua lista de amigos","owner")}
 def update_badges(self):
  p=self.default_profile()
  checks=[("10G",p["goals"],10),("25G",p["goals"],25),("50G",p["goals"],50),("100G",p["goals"],100),
   ("10A",p["assists"],10),("25A",p["assists"],25),("50A",p["assists"],50),
   ("10S",p["saves"],10),("25S",p["saves"],25),("50S",p["saves"],50),
   ("10T",p["matches"],10),("25T",p["matches"],25),("50T",p["matches"],50),
   ("10D",p.get("dribbles_done",0),10),("25D",p.get("dribbles_done",0),25),("50D",p.get("dribbles_done",0),50),
   ("1W",p.get("wins",0),1),("10W",p.get("wins",0),10),("25W",p.get("wins",0),25)]
  checks += [(f"G{n}",p["goals"],n) for n in (150,200,300,400,500,650,800,1000,1250,1500)]
  checks += [(f"A{n}",p["assists"],n) for n in (75,100,150,200,300,400,600,800)]
  checks += [(f"S{n}",p["saves"],n) for n in (75,100,150,200,300,500)]
  checks += [(f"W{n}",p.get("wins",0),n) for n in (50,75,100,150,250,500)]
  earned={name for name,value,need in checks if value>=need}
  earned.update(b for b in p.get("badges",[]) if b in {"OWNER","OWNER_1V1","OWNER_FRIEND","OWNER_SQUAD"})
  if getattr(self,"is_owner",False):
   earned.update(self.BADGE_INFO.keys())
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
  if kind=="owner":c.create_text(x,y-r*.52,text="✦",font=("Arial",9,"bold"),fill="#ffffff")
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
 def cloud_async(self,method,path,data=None,callback=None):
  token=self.cloud_token
  def worker():
   try: result=self.cloud_request(method,path,data,token); error=None
   except Exception as e: result=None; error=e
   def finish():
    if callback:
     try: callback(result,error)
     except Exception as e: print("Cloud callback:",e)
   try:self.root.after(0,finish)
   except Exception:pass
  threading.Thread(target=worker,daemon=True).start()
 def rank_label(self,rank):
  return f"{rank.get('tier','Bronze')} {rank.get('division','I')}"
 def _social_window(self,title,subtitle,width=760,height=620):
  win=tk.Toplevel(self.root);win.title("Supercopa Pixel • "+title);win.geometry(f"{width}x{height}");win.minsize(620,480);win.configure(bg="#101426");win.transient(self.root)
  head=tk.Frame(win,bg="#202f55",height=88);head.pack(fill="x");head.pack_propagate(False)
  tk.Label(head,text=title.upper(),bg="#202f55",fg="#f4f7ff",font=("Arial",19,"bold")).pack(anchor="w",padx=22,pady=(15,2))
  tk.Label(head,text=subtitle,bg="#202f55",fg="#8feaff",font=("Arial",9,"bold")).pack(anchor="w",padx=23)
  body=tk.Frame(win,bg="#101426");body.pack(fill="both",expand=True,padx=14,pady=12)
  return win,body
 def _social_scroll_list(self,parent,bg="#151e36"):
  shell=tk.Frame(parent,bg=bg);shell.pack(fill="both",expand=True)
  cv=tk.Canvas(shell,bg=bg,highlightthickness=0,bd=0)
  bar=tk.Scrollbar(shell,orient="vertical",command=cv.yview)
  inner=tk.Frame(cv,bg=bg);window=cv.create_window((0,0),window=inner,anchor="nw")
  inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
  cv.bind("<Configure>",lambda e:cv.itemconfigure(window,width=e.width))
  cv.configure(yscrollcommand=bar.set)
  cv.pack(side="left",fill="both",expand=True);bar.pack(side="right",fill="y")
  return inner,cv
 def _bind_scroll_tree(self,widget,canvas):
  def wheel(e):
   if canvas.winfo_exists():
    canvas.yview_scroll(-1*int(e.delta/120 or (-1 if e.delta<0 else 1)),"units")
    return "break"
  try:widget.bind("<MouseWheel>",wheel,add="+")
  except Exception:pass
  for child in widget.winfo_children():self._bind_scroll_tree(child,canvas)
 def _social_button(self,parent,label,command,primary=False):
  return tk.Button(parent,text=label,command=command,bg="#70dfff" if primary else "#354978",fg="#101426" if primary else "white",activebackground="#9cecff",activeforeground="#101426",font=("Arial",9,"bold"),relief="flat",bd=0,cursor="hand2",padx=12,pady=8)
 def players_search_dialog(self,invite_to_squad=False):
  if not self.cloud_token:
   messagebox.showinfo("Central online","Entre na sua conta da nuvem primeiro.",parent=self.root);return
  title="CONVIDAR PARA O SQUAD" if invite_to_squad else "BUSCAR JOGADORES"
  win,body=self._social_window(title,"Pesquise pelo nick e abra o cartão completo do jogador",760,640)
  search_bar=tk.Frame(body,bg="#202849",padx=10,pady=10);search_bar.pack(fill="x",pady=(0,10))
  query=tk.StringVar()
  entry=tk.Entry(search_bar,textvariable=query,bg="#111a30",fg="white",insertbackground="white",font=("Arial",12),relief="flat")
  entry.pack(side="left",fill="x",expand=True,ipady=9,padx=(0,8))
  status=tk.Label(body,text="Digite pelo menos 2 letras para começar.",bg="#101426",fg="#9eafd8",font=("Arial",9,"bold"));status.pack(anchor="w",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  def run_search():
   q=query.get().strip()
   if len(q)<2:status.config(text="Digite pelo menos 2 letras.",fg="#ffbf78");return
   for child in inner.winfo_children():child.destroy()
   status.config(text="PROCURANDO JOGADORES...",fg="#8feaff")
   def done(rows,error):
    if not win.winfo_exists():return
    if error:status.config(text="Falha na busca: "+str(error)[:110],fg="#ff9b83");return
    if not rows:status.config(text="Nenhum jogador encontrado. Tente outro nick.",fg="#ffbf78");return
    status.config(text=f"{len(rows)} jogador(es) encontrado(s)",fg="#9ef2b0")
    for row in rows:
     name=row.get("username","Jogador");online=bool(row.get("online"))
     card=tk.Frame(inner,bg="#202849",highlightbackground="#3e5687",highlightthickness=1,padx=12,pady=10);card.pack(fill="x",padx=5,pady=5)
     left=tk.Frame(card,bg="#202849");left.pack(side="left",fill="x",expand=True)
     tk.Label(left,text=name[:1].upper(),bg="#354978",fg="#9deeff",font=("Arial",17,"bold"),width=3,height=2).pack(side="left",padx=(0,12))
     info=tk.Frame(left,bg="#202849");info.pack(side="left",fill="x",expand=True)
     tk.Label(info,text=name,bg="#202849",fg="white",font=("Arial",12,"bold")).pack(anchor="w")
     tk.Label(info,text=f"{'● ONLINE' if online else '○ OFFLINE'}  •  {self.rank_label(row.get('rank',{}))}  •  ID {row.get('player_id','--')}",bg="#202849",fg="#8feaff" if online else "#aebbd5",font=("Arial",8,"bold")).pack(anchor="w",pady=(3,0))
     actions=tk.Frame(card,bg="#202849");actions.pack(side="right",padx=(8,0))
     if invite_to_squad:
      self._social_button(actions,"CONVIDAR",lambda n=name:self.invite_player_to_squad(n),True).pack(pady=2)
     else:
      self._social_button(actions,"VER PERFIL",lambda n=name:self.show_player_profile(n),True).pack(pady=2)
      self._social_button(actions,"ADICIONAR",lambda n=name:self.add_friend_from_profile(n)).pack(pady=2)
     self._bind_scroll_tree(card,cv)
   self.cloud_async("GET","/players/search?q="+urllib.parse.quote(q),callback=done)
  self._social_button(search_bar,"PESQUISAR",run_search,True).pack(side="right")
  entry.bind("<Return>",lambda e:run_search())
  self._social_button(body,"FECHAR",win.destroy).pack(anchor="e",pady=(9,0))
  entry.focus_set()
 def owner_gift_dialog(self):
  if not self.cloud_token or not self.is_owner:
   messagebox.showerror("Acesso negado","Somente a conta OWNER pode abrir esta central.",parent=self.root);return
  win,body=self._social_window("CENTRAL OWNER • PRESENTES","Envie moedas, rubis, acessórios, comemorações, dribles e reações para qualquer jogador",760,690)
  win.minsize(650,600)
  tk.Label(body,text="DESTINATÁRIO",bg="#101426",fg="#8feaff",font=("Arial",9,"bold")).pack(anchor="w",pady=(8,4))
  target=tk.StringVar()
  target_box=ttk.Combobox(body,textvariable=target,state="readonly",font=("Arial",10))
  target_box.pack(fill="x",ipady=5)
  tk.Label(body,text="TIPO DE PRESENTE",bg="#101426",fg="#8feaff",font=("Arial",9,"bold")).pack(anchor="w",pady=(12,4))
  kinds={"Moedas (Hubi)":"coins","Rubis":"rubies","Acessório":"accessory","Comemoração / Emote":"celebration","Drible":"dribble","Reação / Emoji":"emoji"}
  kind=tk.StringVar(value="Moedas (Hubi)")
  kind_box=ttk.Combobox(body,textvariable=kind,values=list(kinds),state="readonly",font=("Arial",10));kind_box.pack(fill="x",ipady=5)
  item_label=tk.Label(body,text="ITEM",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"))
  item_label.pack(anchor="w",pady=(12,4))
  item=tk.StringVar()
  item_box=ttk.Combobox(body,textvariable=item,state="readonly",font=("Arial",10))
  item_box.pack(fill="x",ipady=5)
  amount_label=tk.Label(body,text="QUANTIDADE",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"))
  amount_label.pack(anchor="w",pady=(12,4))
  amount=tk.StringVar(value="1000")
  amount_entry=tk.Entry(body,textvariable=amount,bg="#202849",fg="white",insertbackground="white",font=("Arial",11),relief="flat")
  amount_entry.pack(fill="x",ipady=7)
  status=tk.Label(body,text="Carregando jogadores e histórico...",bg="#101426",fg="#aebbd5",font=("Arial",8,"bold"),wraplength=680,justify="left")
  status.pack(anchor="w",pady=(10,6))
  history=tk.Listbox(body,bg="#151e36",fg="#dce8ff",font=("Consolas",9),height=7,relief="flat",highlightthickness=1,highlightbackground="#40598c")
  history.pack(fill="both",expand=True,pady=(4,8))
  catalog={"accessory":self.ACCESSORIES,"celebration":self.CELEBRATIONS,"dribble":self.DRIBBLES,"emoji":[x[0] for x in self.EMOJI_ITEMS]}
  def update_kind(*_):
   k=kinds.get(kind.get(),"coins")
   if k in ("coins","rubies"):
    item_label.pack_forget();item_box.pack_forget();amount_label.pack(anchor="w",pady=(12,4));amount_entry.pack(fill="x",ipady=7);amount.set("1000" if k=="coins" else "100")
   else:
    amount_label.pack_forget();amount_entry.pack_forget();item_label.pack(anchor="w",pady=(12,4));item_box.pack(fill="x",ipady=5)
    item_box["values"]=catalog[k]
    item.set(catalog[k][0] if catalog[k] else "")
  kind_box.bind("<<ComboboxSelected>>",update_kind)
  def load():
   def players_done(rows,error):
    if not win.winfo_exists():return
    if error:status.config(text="Erro ao carregar jogadores: "+str(error)[:120],fg="#ff9b83");return
    names=[r.get("username","") for r in (rows or [])]
    target_box["values"]=names
    if names:target.set(names[0]);status.config(text=f"{len(names)} jogadores disponíveis para receber presentes.",fg="#9ef2b0")
    else:status.config(text="Nenhum outro jogador encontrado.",fg="#ffbf78")
   self.cloud_async("GET","/players?mode=all",callback=players_done)
   def history_done(rows,error):
    if not win.winfo_exists():return
    history.delete(0,"end")
    if error:history.insert("end","Histórico indisponível: "+str(error)[:90]);return
    labels={"coins":"MOEDAS","rubies":"RUBIS","accessory":"ACESSÓRIO","celebration":"EMOTE","dribble":"DRIBLE","emoji":"REAÇÃO"}
    for g in rows or []:
     desc=f"{g.get('amount',1):,} {labels.get(g.get('kind'),g.get('kind','PRESENTE')).replace(',','.')} " if g.get("kind") in ("coins","rubies") else f"{labels.get(g.get('kind'),g.get('kind','PRESENTE'))}: {g.get('item','')}"
     history.insert("end",f"#{g.get('id')}  {g.get('receiver')}  ←  {desc}")
    if not rows:history.insert("end","Nenhum presente enviado ainda.")
   self.cloud_async("GET","/owner/gifts",callback=history_done)
  def send():
   name=target.get()
   if not name:messagebox.showwarning("Presente","Escolha um jogador.",parent=win);return
   k=kinds.get(kind.get(),"coins")
   selected=item.get() if k not in ("coins","rubies") else ""
   try:qty=int(amount.get()) if k in ("coins","rubies") else 1
   except ValueError:messagebox.showwarning("Quantidade","Digite um número inteiro válido.",parent=win);return
   if qty<1 or qty>1000000000:messagebox.showwarning("Quantidade","Use um valor entre 1 e 1.000.000.000.",parent=win);return
   if k not in ("coins","rubies") and not selected:messagebox.showwarning("Presente","Escolha um item.",parent=win);return
   desc=f"{qty:,} "+("Hubi" if k=="coins" else "rubis") if k in ("coins","rubies") else selected
   if not messagebox.askyesno("Confirmar presente",f"Enviar {desc} para {name}?\n\nA entrega será registrada no histórico.",parent=win):return
   status.config(text="ENTREGANDO PRESENTE...",fg="#8feaff")
   def done(result,error):
    if not win.winfo_exists():return
    if error:status.config(text="Não foi possível entregar: "+str(error)[:150],fg="#ff9b83");return
    status.config(text=f" PRESENTE ENVIADO PARA {name.upper()} ? AGUARDANDO RESGATE!",fg="#9ef2b0")
    self.root.bell()
    load()
   self.cloud_async("POST","/owner/gift",{"username":name,"kind":k,"item":selected,"amount":qty},callback=done)
  actions=tk.Frame(body,bg="#101426");actions.pack(fill="x",pady=(4,0))
  self._social_button(actions,"ENVIAR PRESENTE",send,True).pack(side="left")
  self._social_button(actions,"ATUALIZAR",load).pack(side="left",padx=8)
  self._social_button(actions,"FECHAR",win.destroy).pack(side="right")
  update_kind();load()
 def players_directory_dialog(self):
  if not self.cloud_token:
   messagebox.showinfo("Jogadores","Entre na sua conta online primeiro.",parent=self.root);return
  win,body=self._social_window("JOGADORES","Explore a comunidade, encontre jogadores e abra qualquer perfil",790,680)
  top=tk.Frame(body,bg="#202849",padx=10,pady=10);top.pack(fill="x",pady=(0,9))
  query=tk.StringVar()
  entry=tk.Entry(top,textvariable=query,bg="#111a30",fg="white",insertbackground="white",font=("Arial",11),relief="flat")
  entry.pack(side="left",fill="x",expand=True,ipady=8,padx=(0,8))
  status=tk.Label(body,text="Carregando jogadores da comunidade...",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"));status.pack(anchor="w",pady=(0,8))
  filters=tk.Frame(body,bg="#101426");filters.pack(fill="x",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  mode={"value":"all"}
  def load(selected=None):
   if selected:mode["value"]=selected
   for child in inner.winfo_children():child.destroy()
   status.config(text="ATUALIZANDO LISTA...",fg="#8feaff")
   path="/players?mode="+mode["value"]+"&q="+urllib.parse.quote(query.get().strip())
   def done(rows,error):
    if not win.winfo_exists():return
    if error:status.config(text="Não foi possível carregar: "+str(error)[:100],fg="#ff9b83");return
    if not rows:status.config(text="Nenhum jogador encontrado com esse filtro.",fg="#ffbf78");return
    online_count=sum(1 for row in rows if row.get("online"))
    status.config(text=f"{len(rows)} JOGADOR(ES)  •  {online_count} ONLINE  •  ATUALIZADO AGORA",fg="#9ef2b0")
    for row in rows:
     name=row.get("username","Jogador");profile=row.get("profile") or {};rank=row.get("rank",{})
     card=tk.Frame(inner,bg="#202849",highlightbackground="#40598c",highlightthickness=1,padx=11,pady=9);card.pack(fill="x",padx=5,pady=5)
     avatar=None
     try:
      raw=profile.get("avatar","")
      if raw:avatar=ImageTk.PhotoImage(ImageOps.fit(Image.open(io.BytesIO(base64.b64decode(raw.split(",",1)[-1]))).convert("RGB"),(54,54),method=Image.Resampling.LANCZOS))
     except Exception:avatar=None
     pic=tk.Label(card,image=avatar if avatar else None,text="" if avatar else name[:1].upper(),bg="#354978",fg="#9deeff",font=("Arial",17,"bold"),width=54 if avatar else 3,height=54 if avatar else 2)
     pic.image=avatar;pic.pack(side="left",padx=(0,11))
     info=tk.Frame(card,bg="#202849");info.pack(side="left",fill="x",expand=True)
     tk.Label(info,text=name,bg="#202849",fg="white",font=("Arial",12,"bold")).pack(anchor="w")
     tk.Label(info,text=f"{'● ONLINE' if row.get('online') else '○ OFFLINE'}  •  {self.rank_label(rank)}  •  {rank.get('points',0)} pts  •  ♥ {row.get('likes',0)}",bg="#202849",fg="#8feaff" if row.get("online") else "#aebbd5",font=("Arial",8,"bold")).pack(anchor="w",pady=2)
     tk.Label(info,text=(profile.get("bio") or "Ainda não adicionou uma descrição.")[:76],bg="#202849",fg="#c5d1eb",font=("Arial",8),wraplength=360,anchor="w").pack(anchor="w")
     actions=tk.Frame(card,bg="#202849");actions.pack(side="right",padx=(8,0))
     self._social_button(actions,"VER PERFIL",lambda n=name:self.show_player_profile(n),True).pack(pady=2)
     self._social_button(actions,"ADICIONAR",lambda n=name:self.add_friend_from_profile(n)).pack(pady=2)
     self._bind_scroll_tree(card,cv)
   self.cloud_async("GET",path,callback=done)
  self._social_button(top,"BUSCAR",lambda:load(),True).pack(side="right")
  for label,key in [("TODOS","all"),("ONLINE","online"),("RANQUEADOS","ranked")]:
   self._social_button(filters,label,lambda k=key:load(k),mode["value"]==key).pack(side="left",padx=(0,6))
  entry.bind("<Return>",lambda e:load())
  self._social_button(body,"FECHAR",win.destroy).pack(anchor="e",pady=(8,0))
  load()
  entry.focus_set()
 def show_player_profile(self,name):
  def done(data,error):
   if error:
    messagebox.showerror("Perfil",str(error)[:140],parent=self.root);return
   if not self.root.winfo_exists():return
   v=data.get("profile") or {};rank=data.get("rank",{})
   win,body=self._social_window("PLAYER CARD",f"PERFIL DE {name.upper()}  •  CARTÃO DO JOGADOR",780,710)
   banner=None;avatar=None
   try:
    raw=v.get("banner","")
    if raw:banner=ImageTk.PhotoImage(ImageOps.fit(Image.open(io.BytesIO(base64.b64decode(raw.split(",",1)[-1]))).convert("RGB"),(720,125),method=Image.Resampling.LANCZOS))
   except Exception:pass
   cover=tk.Label(body,image=banner,bg="#202849",text="" if banner else "SUPER COPA PIXEL  •  PLAYER PROFILE",fg="#8feaff",font=("Arial",15,"bold"),compound="center")
   cover.image=banner;cover.pack(fill="x",pady=(0,10),ipady=8)
   hero=tk.Frame(body,bg="#202849",padx=16,pady=12);hero.pack(fill="x")
   try:
    raw=v.get("avatar","")
    if raw:avatar=ImageTk.PhotoImage(ImageOps.fit(Image.open(io.BytesIO(base64.b64decode(raw.split(",",1)[-1]))).convert("RGB"),(92,92),method=Image.Resampling.LANCZOS))
   except Exception:pass
   pic=tk.Label(hero,image=avatar if avatar else None,text="" if avatar else name[:1].upper(),bg="#354978",fg="#ffffff",font=("Arial",26,"bold"),width=92,height=92)
   pic.image=avatar;pic.pack(side="left",padx=(0,15))
   identity=tk.Frame(hero,bg="#202849");identity.pack(side="left",fill="x",expand=True)
   tk.Label(identity,text=name.upper(),bg="#202849",fg="white",font=("Arial",20,"bold")).pack(anchor="w")
   tk.Label(identity,text=f"ID {data.get('player_id','--')}  •  {self.rank_label(rank).upper()}  •  {rank.get('points',0)} PONTOS",bg="#202849",fg="#8feaff",font=("Arial",9,"bold")).pack(anchor="w",pady=4)
   tk.Label(identity,text=("● ONLINE AGORA" if data.get("online") else "○ OFFLINE"),bg="#202849",fg="#9ef2b0" if data.get("online") else "#aebbd5",font=("Arial",8,"bold")).pack(anchor="w")
   tk.Label(identity,text=f"❤️ {data.get('likes',0)} curtidas  •  Nível {v.get('level',1)}",bg="#202849",fg="#ffb5d5",font=("Arial",9,"bold")).pack(anchor="w")
   bio=tk.Label(body,text=v.get("bio","Ainda não escreveu uma bio."),bg="#17213b",fg="#e2eaff",font=("Arial",10),wraplength=690,justify="left",anchor="w",padx=14,pady=12);bio.pack(fill="x",pady=9)
   skin=tk.Label(body,text=f"VISUAL  •  Cabelo: {v.get('hair','Curto Preto')}  |  Camisa: {v.get('shirt','Padrão')}  |  Acessório: {v.get('accessory','Sem acessório')}",bg="#17213b",fg="#ffe28a",font=("Arial",9,"bold"),wraplength=690,padx=12,pady=10);skin.pack(fill="x",pady=4)
   stats=tk.Frame(body,bg="#101426");stats.pack(fill="x",pady=10)
   for value,label in [(v.get("goals",0),"GOLS"),(v.get("assists",0),"ASSIST."),(v.get("saves",0),"DEFESAS"),(v.get("matches",0),"PARTIDAS"),(v.get("wins",0),"VITÓRIAS")]:
    box=tk.Frame(stats,bg="#202849",padx=9,pady=10);box.pack(side="left",fill="x",expand=True,padx=3)
    tk.Label(box,text=str(value),bg="#202849",fg="#8feaff",font=("Arial",15,"bold")).pack()
    tk.Label(box,text=label,bg="#202849",fg="#c5d1eb",font=("Arial",7,"bold")).pack()
   tk.Label(body,text=f"CARREIRA  •  {v.get('dribbles_done',0)} dribles  •  {int(v.get('playtime_seconds',0)//3600)}h jogadas  •  {v.get('xp',0)} XP",bg="#17213b",fg="#a7f2bd",font=("Arial",9,"bold"),padx=12,pady=8).pack(fill="x",pady=3)
   badges=", ".join(v.get("badges",[])[:18]) or "Ainda sem insígnias"
   tk.Label(body,text="INSÍGNIAS  •  "+badges,bg="#101426",fg="#ffabd6",font=("Arial",8,"bold"),wraplength=690,justify="left").pack(anchor="w",pady=5)
   actions=tk.Frame(body,bg="#101426");actions.pack(fill="x",pady=(8,0))
   self._social_button(actions,"＋ ADICIONAR AMIGO",lambda:self.add_friend_from_profile(name),True).pack(side="left",expand=True,fill="x",padx=4)
   self._social_button(actions,"❤️ CURTIR PERFIL",lambda:self.like_player_profile(name,win),False).pack(side="left",expand=True,fill="x",padx=4)
   self._social_button(actions,"CONVIDAR PARA SQUAD",lambda:self.invite_player_to_squad(name),False).pack(side="left",expand=True,fill="x",padx=4)
  self.cloud_async("GET","/profile/"+urllib.parse.quote(name,safe=""),callback=done)
 def like_player_profile(self,name,parent=None):
  self.cloud_async("POST","/profile/"+urllib.parse.quote(name,safe="")+"/like",callback=lambda r,e:messagebox.showinfo("Curtida","Você curtiu esse perfil!" if not e and not r.get("already_liked") else ("Você já curtiu esse perfil." if not e else str(e)),parent=parent or self.root))
 def invite_player_to_squad(self,name):
  if not self.cloud_token:return
  self.cloud_async("POST","/squad/invite",{"username":name},callback=lambda r,e:messagebox.showinfo("Convite de squad","Convite enviado para "+name+"!" if not e else str(e),parent=self.root))
 def squad_create_dialog(self):
  if not self.cloud_token:messagebox.showinfo("Squad","Entre na conta online primeiro.",parent=self.root);return
  win,body=self._social_window("CRIAR SQUAD","Monte seu grupo e convide até 4 jogadores",520,330)
  tk.Label(body,text="NOME DO SQUAD",bg="#101426",fg="#8feaff",font=("Arial",9,"bold")).pack(anchor="w",pady=(18,6))
  value=tk.StringVar()
  entry=tk.Entry(body,textvariable=value,bg="#202849",fg="white",insertbackground="white",font=("Arial",14,"bold"),relief="flat")
  entry.pack(fill="x",ipady=10)
  status=tk.Label(body,text="Escolha um nome curto e fácil de encontrar.",bg="#101426",fg="#aebbd5",font=("Arial",9));status.pack(anchor="w",pady=12)
  def create():
   name=value.get().strip()
   if len(name)<3 or len(name)>24:status.config(text="Use de 3 a 24 caracteres.",fg="#ff9b83");return
   status.config(text="CRIANDO SQUAD...",fg="#8feaff")
   def done(result,error):
    if error:status.config(text=str(error),fg="#ff9b83");return
    status.config(text=f"SQUAD {result.get('name',name)} CRIADO! ID {result.get('squad_id','')}",fg="#9ef2b0")
    self.online_refresh()
    self.root.after(1200,win.destroy)
   self.cloud_async("POST","/squad/create",{"name":name},callback=done)
  self._social_button(body,"CRIAR SQUAD",create,True).pack(fill="x",pady=10)
  entry.focus_set()
 def squad_invite_dialog(self):
  self.players_search_dialog(invite_to_squad=True)
 def squad_search_dialog(self):
  if not self.cloud_token:messagebox.showinfo("Buscar squad","Entre na conta online primeiro.",parent=self.root);return
  win,body=self._social_window("ENCONTRAR SQUAD","Veja grupos com vagas e envie um pedido para entrar",740,620)
  top=tk.Frame(body,bg="#202849",padx=10,pady=10);top.pack(fill="x",pady=(0,10))
  value=tk.StringVar();entry=tk.Entry(top,textvariable=value,bg="#111a30",fg="white",insertbackground="white",font=("Arial",11),relief="flat")
  entry.pack(side="left",fill="x",expand=True,ipady=8,padx=(0,8))
  status=tk.Label(body,text="Pesquise pelo nome do squad ou pelo líder.",bg="#101426",fg="#9eafd8",font=("Arial",9,"bold"));status.pack(anchor="w",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  def load():
   for child in inner.winfo_children():child.destroy()
   status.config(text="PROCURANDO SQUADS...",fg="#8feaff")
   def done(rows,error):
    if not win.winfo_exists():return
    if error:status.config(text=str(error),fg="#ff9b83");return
    if not rows:status.config(text="Nenhum squad com vaga encontrado.",fg="#ffbf78");return
    status.config(text=f"{len(rows)} squad(s) disponível(is)",fg="#9ef2b0")
    for row in rows:
     card=tk.Frame(inner,bg="#202849",highlightbackground="#40598c",highlightthickness=1,padx=14,pady=12);card.pack(fill="x",padx=5,pady=5)
     tk.Label(card,text="♛",bg="#354978",fg="#ffe28a",font=("Arial",21,"bold"),width=3,height=2).pack(side="left",padx=(0,12))
     info=tk.Frame(card,bg="#202849");info.pack(side="left",fill="x",expand=True)
     tk.Label(info,text=row["name"],bg="#202849",fg="white",font=("Arial",13,"bold")).pack(anchor="w")
     tk.Label(info,text=f"Líder: {row['leader']}  •  {row['members']}/5 membros  •  {'● LÍDER ONLINE' if row['leader_online'] else '○ LÍDER OFFLINE'}",bg="#202849",fg="#8feaff",font=("Arial",8,"bold")).pack(anchor="w",pady=4)
     self._social_button(card,"PEDIR PARA ENTRAR",lambda sid=row["id"],nm=row["name"]:self.request_squad_join(sid,nm),True).pack(side="right",padx=6)
     self._bind_scroll_tree(card,cv)
   self.cloud_async("GET","/squads/search?q="+urllib.parse.quote(value.get().strip()),callback=done)
  self._social_button(top,"BUSCAR",load,True).pack(side="right")
  entry.bind("<Return>",lambda e:load())
  load()
 def request_squad_join(self,squad_id,name):
  self.cloud_async("POST","/squad/request",{"squad_id":squad_id},callback=lambda r,e:messagebox.showinfo("Pedido de entrada","Pedido enviado ao líder de "+name+"!" if not e else str(e),parent=self.root))
 def squad_requests_dialog(self):
  if not self.cloud_token:messagebox.showinfo("Pedidos","Entre na conta online primeiro.",parent=self.root);return
  win,body=self._social_window("PEDIDOS PARA SEU SQUAD","Aceite jogadores que querem entrar no seu grupo",650,540)
  status=tk.Label(body,text="CARREGANDO PEDIDOS...",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"));status.pack(anchor="w",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  def done(rows,error):
   if error:status.config(text=str(error),fg="#ff9b83");return
   if not rows:status.config(text="Nenhum pedido pendente.",fg="#aebbd5");return
   status.config(text=f"{len(rows)} pedido(s) aguardando",fg="#9ef2b0")
   for row in rows:
    card=tk.Frame(inner,bg="#202849",padx=12,pady=10);card.pack(fill="x",padx=5,pady=5)
    tk.Label(card,text=f"{row['sender']} quer entrar em {row['name']}",bg="#202849",fg="white",font=("Arial",10,"bold")).pack(side="left",fill="x",expand=True)
    def accept(n=row["sender"],c=card):
     self.cloud_async("POST","/squad/request/accept",{"username":n},callback=lambda r,e:(messagebox.showinfo("Squad","Jogador adicionado!" if not e else str(e),parent=win),c.destroy() if not e else None,self.online_refresh()))
    self._social_button(card,"ACEITAR",accept,True).pack(side="right")
    self._bind_scroll_tree(card,cv)
  self.cloud_async("GET","/squad/requests",callback=done)
  self._social_button(body,"FECHAR",win.destroy).pack(anchor="e",pady=(8,0))
 def squad_accept_dialog(self):
  if not self.cloud_token:messagebox.showinfo("Convites","Entre na conta online primeiro.",parent=self.root);return
  win,body=self._social_window("CONVITES DE SQUAD","Convites recebidos de outros jogadores",650,540)
  status=tk.Label(body,text="CARREGANDO CONVITES...",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"));status.pack(anchor="w",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  def done(rows,error):
   if error:status.config(text=str(error),fg="#ff9b83");return
   if not rows:status.config(text="Você não tem convites pendentes.",fg="#aebbd5");return
   status.config(text=f"{len(rows)} convite(s) recebido(s)",fg="#9ef2b0")
   for row in rows:
    card=tk.Frame(inner,bg="#202849",padx=12,pady=12);card.pack(fill="x",padx=5,pady=5)
    tk.Label(card,text=row["name"],bg="#202849",fg="white",font=("Arial",12,"bold")).pack(anchor="w")
    tk.Label(card,text=f"Convite enviado por {row['sender']}  •  ID {row['id']}",bg="#202849",fg="#8feaff",font=("Arial",8,"bold")).pack(anchor="w",pady=4)
    def accept(iid=row["id"],c=card):
     self.cloud_async("POST","/squad/accept",{"invite_id":iid},callback=lambda r,e:(messagebox.showinfo("Squad","Você entrou no squad!" if not e else str(e),parent=win),c.destroy() if not e else None,self.online_refresh()))
    self._social_button(card,"ACEITAR CONVITE",accept,True).pack(anchor="e")
    self._bind_scroll_tree(card,cv)
  self.cloud_async("GET","/squad/invites",callback=done)
  self._social_button(body,"FECHAR",win.destroy).pack(anchor="e",pady=(8,0))
 def friends_list_dialog(self):
  if not self.cloud_token:messagebox.showinfo("Amigos","Entre na conta online primeiro.",parent=self.root);return
  win,body=self._social_window("MEUS AMIGOS","Veja quem está online e abra o perfil dos seus amigos",680,560)
  status=tk.Label(body,text="CARREGANDO SUA LISTA...",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"));status.pack(anchor="w",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  def done(rows,error):
   if not win.winfo_exists():return
   if error:status.config(text=str(error),fg="#ff9b83");return
   if not rows:status.config(text="Sua lista ainda está vazia. Busque jogadores e adicione amigos.",fg="#aebbd5");return
   status.config(text=f"{len(rows)} AMIGO(S)",fg="#9ef2b0")
   for row in rows:
    name=row.get("username","Jogador");online=bool(row.get("online"))
    card=tk.Frame(inner,bg="#202849",padx=12,pady=10,highlightbackground="#40598c",highlightthickness=1);card.pack(fill="x",padx=5,pady=5)
    tk.Label(card,text=name[:1].upper(),bg="#354978",fg="#9deeff",font=("Arial",16,"bold"),width=3,height=2).pack(side="left",padx=(0,12))
    info=tk.Frame(card,bg="#202849");info.pack(side="left",fill="x",expand=True)
    tk.Label(info,text=name,bg="#202849",fg="white",font=("Arial",11,"bold")).pack(anchor="w")
    tk.Label(info,text=f"{'● ONLINE' if online else '○ OFFLINE'}  •  {self.rank_label(row.get('rank',{}))}",bg="#202849",fg="#8feaff" if online else "#aebbd5",font=("Arial",8,"bold")).pack(anchor="w",pady=3)
    actions=tk.Frame(card,bg="#202849");actions.pack(side="right")
    self._social_button(actions,"PERFIL",lambda n=name:self.show_player_profile(n),True).pack(pady=2)
    self._social_button(actions,"CONVIDAR",lambda n=name:self.invite_player_to_squad(n)).pack(pady=2)
    self._bind_scroll_tree(card,cv)
  self.cloud_async("GET","/friends",callback=done)
  self._social_button(body,"FECHAR",win.destroy).pack(anchor="e",pady=(8,0))
 def friend_accept_dialog(self):
  if not self.cloud_token:messagebox.showinfo("Amizades","Entre na conta online primeiro.",parent=self.root);return
  win,body=self._social_window("PEDIDOS DE AMIZADE","Aceite e organize sua lista de amigos",650,540)
  status=tk.Label(body,text="CARREGANDO PEDIDOS...",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"));status.pack(anchor="w",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  def done(rows,error):
   if error:status.config(text=str(error),fg="#ff9b83");return
   if not rows:status.config(text="Nenhum pedido de amizade pendente.",fg="#aebbd5");return
   status.config(text=f"{len(rows)} pedido(s) de amizade",fg="#9ef2b0")
   for row in rows:
    card=tk.Frame(inner,bg="#202849",padx=12,pady=12);card.pack(fill="x",padx=5,pady=5)
    tk.Label(card,text=row["username"],bg="#202849",fg="white",font=("Arial",12,"bold")).pack(side="left",fill="x",expand=True)
    def accept(n=row["username"],c=card):
     self.cloud_async("POST","/friends/accept",{"username":n},callback=lambda r,e:(messagebox.showinfo("Amizade","Agora vocês são amigos!" if not e else str(e),parent=win),c.destroy() if not e else None,self.online_refresh()))
    self._social_button(card,"ACEITAR",accept,True).pack(side="right")
    self._bind_scroll_tree(card,cv)
  self.cloud_async("GET","/friends/requests",callback=done)
  self._social_button(body,"FECHAR",win.destroy).pack(anchor="e",pady=(8,0))

 def _draw_card_face(self,cv,card,stats=None,owner=False):
  stats=stats or self.stats();w=196;h=292;rarity="OWNER" if owner else card.get("rarity","Raro")
  palette={"Raro":("#243c63","#b8d9ff","#5fa9e8"),"Épico":("#40205f","#edc5ff","#a45be0"),"Lendário":("#5a3b12","#fff0a8","#f4bd45"),"OWNER":("#55162e","#ffe7a2","#ff426f")}
  bg,edge,accent=palette.get(rarity,palette["Raro"]);cv.delete("all")
  cv.create_rectangle(7,8,w+7,h+8,fill="#050914",outline="#050914",width=2);cv.create_rectangle(2,2,w,h,fill=bg,outline=edge,width=4);cv.create_rectangle(8,8,w-6,h-6,outline=accent,width=2)
  cv.create_polygon(10,10,184,10,105,120,10,168,fill=accent,outline="");cv.create_polygon(10,10,65,10,10,82,fill="#ffffff",outline="")
  for x in (18,178):
   for y in (30,48,66):cv.create_oval(x-2,y-2,x+2,y+2,fill=edge,outline="")
  cv.create_text(w/2,20,text="\\u2726  SUPERCOPA PIXEL  \\u2726",fill="#101426",font=("Arial",8,"bold"));cv.create_text(w/2,37,text="OWNER EDITION" if owner else str(card.get("edition","CARD")).upper(),fill=edge,font=("Arial",8,"bold"))
  cv.create_oval(39,48,157,166,fill="#0c1425",outline=edge,width=4);cv.create_oval(45,54,151,160,fill="#172d4a",outline="#ffffff",width=1)
  cv.create_polygon(48,145,60,112,83,101,113,101,137,112,149,145,fill=accent,outline="");cv.create_oval(76,68,120,112,fill="#d89b72",outline="#ffe2c1",width=2);cv.create_arc(74,63,122,105,start=180,extent=180,style="pieslice",fill="#20202b",outline="#11131c");cv.create_rectangle(92,104,104,121,fill="#bd805f",outline="")
  team=str(card.get("name",self.user))
  kits={
   "flamengo":("#c8102e","#111111"),"palmeiras":("#087a45","#ffffff"),"corinthians":("#f5f5f5","#111111"),"santos":("#ffffff","#111111"),"sao paulo":("#ffffff","#d71920"),"vasco":("#111111","#ffffff"),"botafogo":("#111111","#ffffff"),"fluminense":("#7a1530","#16834a"),"gremio":("#1595d3","#111111"),"internacional":("#d71920","#ffffff"),"atletico-mg":("#111111","#ffffff"),"cruzeiro":("#0755a5","#ffffff"),"bahia":("#0755a5","#d71920"),"fortaleza":("#0755a5","#d71920"),"sport":("#d71920","#111111"),"ceara":("#111111","#ffffff"),"vitoria":("#d71920","#111111"),"athletico-pr":("#111111","#d71920"),"bragantino":("#d71920","#ffffff"),"goias":("#087a45","#ffffff"),
   "brasil":("#168a50","#f4d13d"),"argentina":("#79c9ef","#ffffff"),"portugal":("#087b46","#d51f37"),"franca":("#17418b","#ffffff"),"espanha":("#d71920","#f4c542"),"alemanha":("#111111","#d71920"),"italia":("#168a50","#ffffff"),"inglaterra":("#ffffff","#d71920"),"uruguai":("#79c9ef","#ffffff"),"colombia":("#f4d13d","#17418b"),"marrocos":("#c51e35","#087b46"),"japao":("#ffffff","#d71920"),"coreia do sul":("#ffffff","#d71920"),"mexico":("#087b46","#ffffff"),"estados unidos":("#17418b","#d71920"),"holanda":("#d71920","#ffffff"),"croacia":("#ffffff","#d71920"),"senegal":("#087b46","#f4d13d"),"cabo verde":("#17418b","#ffffff"),"nigeria":("#087b46","#ffffff")}
  normalized_team=unicodedata.normalize("NFKD",team).encode("ascii","ignore").decode("ascii").lower()
  kit,trim=kits.get(normalized_team,(accent,"#ffffff"))
  cv.create_polygon(58,143,78,119,98,130,120,119,140,143,fill=kit,outline=edge,width=2);cv.create_polygon(83,125,98,130,113,125,108,149,98,157,88,149,fill=trim,outline="");cv.create_oval(88,132,108,152,fill="#101426",outline=edge,width=2);cv.create_text(98,142,text="SC" if owner else team[:3].upper(),fill="white" if kit!="#ffffff" else "#101426",font=("Arial",7,"bold"));cv.create_text(w/2,178,text=team.upper()[:22],fill="white",font=("Arial",12,"bold"));cv.create_text(w/2,194,text=str(card.get("group","PLAYER")).upper(),fill=edge,font=("Arial",8,"bold"))
  cv.create_oval(12,204,66,258,fill="#101a2d",outline=edge,width=3);cv.create_text(39,220,text="OVR",fill=edge,font=("Arial",7,"bold"));cv.create_text(39,240,text=str(card.get("overall",99 if owner else 80)),fill="white",font=("Arial",18,"bold"));cv.create_polygon(75,207,184,207,174,230,75,230,fill=accent,outline=edge,width=1);cv.create_text(127,218,text="OWNER EXCLUSIVE" if owner else rarity.upper(),fill="#101426",font=("Arial",8,"bold"))
  for i,(label,key) in enumerate((("GOLS","goals"),("ASS","assists"),("SAV","saves"))):
   x=12+i*59;cv.create_rectangle(x,240,x+54,279,fill="#101a2d",outline=edge,width=1);cv.create_text(x+27,251,text=str(stats.get(key,0)),fill="white",font=("Arial",12,"bold"));cv.create_text(x+27,267,text=label,fill=edge,font=("Arial",7,"bold"))
  cv.create_text(w/2,286,text="?  SC ? PLAYER COLLECTION  ?",fill=edge,font=("Arial",7,"bold"))

 def _draw_inventory_avatar(self,cv,angle,profile):
  cv.delete("all");cv.configure(bg="#111a30");cx=105;front=math.cos(math.radians(angle%360))>=0;sx=max(.28,abs(math.cos(math.radians(angle%360))))
  cv.create_oval(35,300,175,326,fill="#0a1020",outline="#40557d",width=2);cv.create_oval(52,304,158,318,fill="#263a5b",outline="");cv.create_text(105,18,text="PROVADOR ? ARRASTE PARA GIRAR",fill="#9fb8e8",font=("Arial",8,"bold"))
  shirt={"Padrão":"#e8edf7","Preta":"#222733","Branca":"#f3f5fa","Vermelha":"#c6283d","Azul":"#1768bd","Verde":"#138052","Roxa":"#7044a8","Dourada":"#c49a32","Neon":"#17b8c5"}.get(profile.get("shirt","Padrão"),"#e8edf7");skin="#d69a72";hair=profile.get("hair","Curto Preto");acc=profile.get("accessory","Sem acessório")
  def X(v):return cx+(v-cx)*sx
  def poly(points,fill,outline="#101426",width=2):cv.create_polygon(*[v for x,y in points for v in (X(x),y)],fill=fill,outline=outline,width=width)
  poly([(87,210),(104,210),(101,278),(82,278)],"#263b5a");poly([(106,210),(123,210),(130,278),(109,278)],"#263b5a");poly([(82,271),(102,271),(103,286),(73,286)],"#111722","#7186a8");poly([(109,271),(130,271),(139,286),(110,286)],"#111722","#7186a8")
  if acc not in ("Sem acessório","") and any(k in acc.lower() for k in ("asa","aura","fênix","anjo","demon")):
   poly([(93,132),(60,91),(43,117),(75,158)],"#6574cf","#c3d1ff");poly([(117,132),(150,91),(167,117),(135,158)],"#6574cf","#c3d1ff")
  elif acc not in ("Sem acessório","") and any(k in acc.lower() for k in ("mochila","espada","katana","escudo","arco","pet")):cv.create_rectangle(X(83),132,X(127),197,fill="#8a5b35",outline="#e6c28a",width=2)
  poly([(75,126),(135,126),(145,209),(66,209)],shirt,"#d9e7ff",3)
  if front:cv.create_text(X(105),164,text="SC",fill="white",font=("Arial",19,"bold"));cv.create_line(X(74),139,X(136),139,fill="white",width=3)
  else:cv.create_text(X(105),164,text="10",fill="white",font=("Arial",22,"bold"));cv.create_text(X(105),187,text=str(self.user or "PLAYER")[:10].upper(),fill="white",font=("Arial",6,"bold"))
  poly([(69,133),(83,135),(77,193),(62,190)],shirt);poly([(127,135),(141,133),(148,190),(133,193)],shirt)
  cv.create_oval(X(89),65,X(121),111,fill=skin,outline="#f5d0ad",width=2);cv.create_rectangle(X(95),104,X(115),127,fill=skin,outline="")
  hc="#171923" if ("preto" in hair.lower() or "degrad" in hair.lower()) else "#b17b4b" if "loiro" in hair.lower() else "#e6e6ed" if "branco" in hair.lower() else "#b52d7a" if "rosa" in hair.lower() else "#258bd1" if "azul" in hair.lower() else "#28202a"
  if front:
   if "moicano" in hair.lower():poly([(91,76),(99,48),(108,42),(117,76)],hc)
   elif "longo" in hair.lower():cv.create_oval(X(85),54,X(125),123,fill=hc,outline="#0c101a")
   else:cv.create_arc(X(86),54,X(124),94,start=0,extent=180,style="pieslice",fill=hc,outline=hc)
  if acc not in ("Sem acessório","") and any(k in acc.lower() for k in ("boné","coroa","chapéu","chifres","halo","capacete","máscara","óculos")):
   if "coroa" in acc.lower():poly([(88,65),(91,47),(100,58),(106,43),(114,58),(123,47),(124,67)],"#f1c64e","#fff0a8")
   elif "halo" in acc.lower():cv.create_oval(X(83),42,X(127),53,outline="#ffe17b",width=3)
   elif "chifre" in acc.lower():poly([(89,68),(78,45),(97,59),(105,67),(114,59),(132,45),(121,69)],"#b9d8f3")
   else:cv.create_rectangle(X(85),62,X(125),72,fill="#c53b50",outline="#ffe0a0",width=2)
  if acc not in ("Sem acessório","") and any(k in acc.lower() for k in ("óculos","mascara","máscara")):cv.create_rectangle(X(88),79,X(122),91,fill="#101a2d",outline="#9deaff",width=2)
  cv.create_text(105,337,text=("FRENTE" if front else "COSTAS")+f" ? {int(angle)%360}?",fill="#ffe17b",font=("Arial",9,"bold"))

 def open_inventory(self):
  self.default_profile();win,body=self._social_window("MEU INVENTÁRIO","Visualize seu jogador, equipe itens e gire para conferir todos os lados",960,720)
  tabs=tk.Frame(body,bg="#101426");tabs.pack(fill="x",pady=(0,8));area=tk.Frame(body,bg="#101426");area.pack(fill="both",expand=True);preview=tk.Frame(area,bg="#202849",width=240);preview.pack(side="right",fill="y",padx=(10,0));preview.pack_propagate(False)
  tk.Label(preview,text="SEU JOGADOR",bg="#202849",fg="#ffe17b",font=("Arial",11,"bold")).pack(pady=(10,2));avatar=tk.Canvas(preview,width=210,height=355,bg="#111a30",highlightthickness=0);avatar.pack(padx=10,pady=5)
  state={"category":"Acessórios","angle":0,"drag_x":None}
  def draw_preview():self._draw_inventory_avatar(avatar,state["angle"],self.default_profile())
  def rotate(delta):state.update(angle=(state["angle"]+delta)%360);draw_preview()
  def drag_start(event):state["drag_x"]=event.x
  def drag_move(event):
   if state["drag_x"] is not None:
    dx=event.x-state["drag_x"]
    if abs(dx)>=2:state["angle"]=(state["angle"]+dx*1.4)%360;state["drag_x"]=event.x;draw_preview()
  avatar.bind("<ButtonPress-1>",drag_start);avatar.bind("<B1-Motion>",drag_move);avatar.bind("<ButtonRelease-1>",lambda e:state.update(drag_x=None))
  controls=tk.Frame(preview,bg="#202849");controls.pack(fill="x",padx=8,pady=3);self._social_button(controls,"? GIRAR",lambda:rotate(-35)).pack(side="left",expand=True,fill="x",padx=2);self._social_button(controls,"GIRAR ?",lambda:rotate(35)).pack(side="left",expand=True,fill="x",padx=2);self._social_button(preview,"VOLTAR À FRENTE",lambda:(state.update(angle=0),draw_preview())).pack(fill="x",padx=10,pady=3);tk.Label(preview,text="Arraste o boneco ou use os botões",bg="#202849",fg="#aebbd5",font=("Arial",8)).pack(pady=3)
  listing,cv=self._social_scroll_list(area);fields={"Acessórios":("inventory","accessory"),"Dribles":("owned_dribbles","dribble"),"Cabelos":("owned_hairs","hair"),"Emotes":("owned_celebrations","celebration"),"Reações":("owned_emojis","equipped_emojis")}
  def render():
   for child in listing.winfo_children():child.destroy()
   p=self.default_profile();field,key=fields[state["category"]];equipped=p.get(key,[] if state["category"]=="Reações" else "");tk.Label(listing,text="ITENS DESBLOQUEADOS",bg="#151e36",fg="#9deaff",font=("Arial",9,"bold")).pack(anchor="w",padx=8,pady=5)
   for item in p.get(field,[]):
    row=tk.Frame(listing,bg="#202849",highlightbackground="#40598c",highlightthickness=1,padx=12,pady=9);row.pack(fill="x",padx=4,pady=4);tk.Label(row,text=str(item),bg="#202849",fg="white",font=("Arial",10,"bold")).pack(side="left",fill="x",expand=True)
    if state["category"]=="Reações":
     if item in p.get("equipped_emojis",[]):tk.Label(row,text="EQUIPADO",bg="#315e48",fg="#a7f19a",font=("Arial",8,"bold"),padx=8,pady=5).pack(side="right")
     else:self._social_button(row,"EQUIPAR",lambda v=item:self.equip_emoji(v)).pack(side="right")
    elif item==equipped:tk.Label(row,text="EQUIPADO",bg="#315e48",fg="#a7f19a",font=("Arial",8,"bold"),padx=8,pady=5).pack(side="right")
    else:self._social_button(row,"EQUIPAR",lambda v=item,k=key:(self.set_cosmetic(k,v),draw_preview(),render())).pack(side="right")
    self._bind_scroll_tree(row,cv)
   if not p.get(field):tk.Label(listing,text="Nenhum item nesta categoria ainda.",bg="#151e36",fg="#aebbd5").pack(pady=20)
  for cat in fields:self._social_button(tabs,cat.upper(),lambda c=cat:(state.update(category=c),render())).pack(side="left",padx=3)
  self._social_button(body,"LOJA DE CARTAS",lambda:(win.destroy(),self.open_card_shop())).pack(side="left",pady=(8,0));self._social_button(body,"FECHAR",win.destroy).pack(side="right",pady=(8,0));draw_preview();render()
 def open_card_shop(self):
  if not self.cloud_token:messagebox.showinfo("Cartas","Entre na conta online para abrir o Card Market.",parent=self.root);return
  win,body=self._social_window("CARD MARKET","120 cartas de clubes e seleções ? Base, Elite e Lenda",940,700);status=tk.Label(body,text="CARREGANDO CARTAS...",bg="#101426",fg="#8feaff",font=("Arial",10,"bold"));status.pack(anchor="w",pady=(0,8));tabs=tk.Frame(body,bg="#101426");tabs.pack(fill="x",pady=5);listing,cv=self._social_scroll_list(body);state={"cards":[],"owned":[],"filter":"Todas"}
  def load():self.cloud_async("GET","/cards",callback=loaded)
  def loaded(data,error):
   if not win.winfo_exists():return
   if error:status.config(text="Erro ao carregar: "+str(error)[:100],fg="#ff9b83");return
   state.update(cards=data.get("cards",[]),owned=data.get("owned",[]));status.config(text=f"{len(state['cards'])} CARTAS • {len(state['owned'])} NA COLEÇÃO"+(" • OWNER CARD INCLUSA" if data.get("owner_card") else ""),fg="#9ef2b0");render()
  def render():
   for w in listing.winfo_children():w.destroy()
   for entry in [x for x in state["cards"] if state["filter"]=="Todas" or x["group"]==state["filter"]]:
    row=tk.Frame(listing,bg="#202849",highlightbackground="#52658e",highlightthickness=1,padx=8,pady=7);row.pack(fill="x",padx=4,pady=4);mini=tk.Canvas(row,width=205,height=300,bg="#111a30",highlightthickness=0);mini.pack(side="left",padx=(0,10));self._draw_card_face(mini,entry,{"goals":0,"assists":0,"saves":0});info=tk.Frame(row,bg="#202849");info.pack(side="left",fill="x",expand=True);tk.Label(info,text=f"{entry['name']} ? {entry['edition']}",bg="#202849",fg="white",font=("Arial",12,"bold")).pack(anchor="w");tk.Label(info,text=f"{entry['group']} ? {entry['rarity']} ? OVR {entry['overall']}",bg="#202849",fg="#c7d7f5",font=("Arial",9)).pack(anchor="w",pady=5)
    if entry["id"] in state["owned"]:tk.Label(row,text="NA COLEÇÃO",bg="#315e48",fg="#a7f19a",font=("Arial",9,"bold"),padx=8,pady=6).pack(side="right")
    else:self._social_button(row,f"{entry['price']} {'RUBIS' if entry['currency']=='rubies' else 'MOEDAS'}",lambda e=entry:self.buy_card(e,win,load)).pack(side="right")
    self._bind_scroll_tree(row,cv)
  for cat in ("Todas","Clube","Seleção"):self._social_button(tabs,cat,lambda c=cat:(state.update(filter=c),render())).pack(side="left",padx=4)
  self._social_button(body,"FECHAR",win.destroy).pack(side="right",pady=(8,0));load()
 def buy_card(self,entry,win,reload_cards):
  if not messagebox.askyesno("Comprar carta",f"Comprar {entry['name']} ? {entry['edition']} por {entry['price']} {'rubis' if entry['currency']=='rubies' else 'moedas'}?",parent=win):return
  def done(data,error):
   if not win.winfo_exists():return
   if error:messagebox.showwarning("Card Market",str(error),parent=win);return
   self.profiles[self.user]=dict(data.get("profile") or self.default_profile());self.save();messagebox.showinfo("Carta adquirida",f"{entry['name']} entrou na sua coleção!",parent=win);reload_cards()
  self.cloud_async("POST","/cards/purchase",{"card_id":entry["id"]},callback=done)
 def show_goal_card(self):
  if not self.user:return
  p=self.default_profile();card={"name":self.user,"group":"PLAYER","edition":"MATCH CARD","rarity":"Lendário","overall":min(99,80+int(p.get("level",1))//3)};owner=bool(self.is_owner)
  if owner:card.update(group="CREATOR",edition="OWNER EDITION",rarity="OWNER",overall=99)
  overlay=tk.Toplevel(self.root);overlay.overrideredirect(True);overlay.attributes("-topmost",True);overlay.configure(bg="#101426");overlay.geometry(f"230x330+{self.root.winfo_rootx()+self.root.winfo_width()-260}+{self.root.winfo_rooty()+85}");cv=tk.Canvas(overlay,width=210,height=310,bg="#101426",highlightthickness=0);cv.pack(padx=10,pady=10);self._draw_card_face(cv,card,p,owner);overlay.after(2600,overlay.destroy);self.goal_card_window=overlay

 def open_rotating_shop(self):
  if not self.cloud_token:
   messagebox.showinfo("Loja rotativa","Entre na conta online para carregar a loja e comprar com segurança.",parent=self.root);return
  win,body=self._social_window("LOJA ROTATIVA","100 cosméticos • vitrine renovada a cada 2 horas • estoque ilimitado",900,700)
  wallet=tk.Label(body,text="CARREGANDO CARTEIRA...",bg="#101426",fg="#ffe28a",font=("Arial",11,"bold"));wallet.pack(anchor="w",pady=(0,8))
  timer=tk.Label(body,text="PRÓXIMA VITRINE: --:--:--",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"));timer.pack(anchor="e")
  tabs=tk.Frame(body,bg="#101426");tabs.pack(fill="x",pady=6)
  listing,cv=self._social_scroll_list(body)
  state={"items":[],"rotation":0,"category":"Todos","next":0}
  def load():
   self.cloud_async("GET","/shop",callback=loaded)
  def loaded(data,error):
   if not win.winfo_exists():return
   if error:wallet.config(text="Não foi possível carregar a loja: "+str(error),fg="#ff9b83");return
   state.update(items=data.get("items",[]),rotation=data.get("rotation",0),next=data.get("next_rotation",0))
   p=self.default_profile();wallet.config(text=f"CARTEIRA  •  {p.get('coins',0):,} MOEDAS  •  {p.get('rubies',0)} RUBIS".replace(",","."),fg="#ffe28a")
   render()
  def render():
   for w in listing.winfo_children():w.destroy()
   p=self.default_profile()
   chosen=[x for x in state["items"] if state["category"]=="Todos" or x["category"]==state["category"]]
   if not chosen:tk.Label(listing,text="Nenhum item nesta categoria nesta rotação.",bg="#151e36",fg="#aebbd5").pack(pady=20)
   for entry in chosen:
    card=tk.Frame(listing,bg="#202849",highlightbackground="#425b91",highlightthickness=1,padx=12,pady=10);card.pack(fill="x",padx=5,pady=5)
    info=tk.Frame(card,bg="#202849");info.pack(side="left",fill="x",expand=True)
    tk.Label(info,text=entry["item"],bg="#202849",fg="white",font=("Arial",11,"bold")).pack(anchor="w")
    rare=entry.get("currency")=="rubies"
    price=int(entry.get("price",0));currency="RUBIS" if rare else "MOEDAS"
    tk.Label(info,text=f'{entry["category"]}  •  {price} {currency}  •  SEM LIMITE DE ESTOQUE',bg="#202849",fg="#d7b8ff" if rare else "#aebbd5",font=("Arial",8,"bold")).pack(anchor="w",pady=(3,0))
    owned=p
    field={"accessory":"inventory","dribble":"owned_dribbles","celebration":"owned_celebrations","hair":"owned_hairs","emoji":"owned_emojis"}[entry["kind"]]
    if entry["item"] in owned.get(field,[]):
     tk.Label(card,text="ADQUIRIDO",bg="#315e48",fg="#a7f19a",font=("Arial",9,"bold"),padx=10,pady=6).pack(side="right")
    else:
     tk.Button(card,text="COMPRAR",command=lambda e=entry:self.buy_rotating_item(e,win,load),bg="#8d4e8c" if rare else "#425b91",fg="white",font=("Arial",9,"bold"),relief="flat",cursor="hand2").pack(side="right")
    self._bind_scroll_tree(card,cv)
  for cat in ("Todos","Dribles","Acessórios","Cabelos","Emotes","Reações"):
   tk.Button(tabs,text=cat,command=lambda c=cat:(state.update(category=c),render()),bg="#303b65",fg="white",relief="flat",font=("Arial",8,"bold"),padx=9,pady=6).pack(side="left",padx=3)
  def tick():
   if not win.winfo_exists():return
   remaining=max(0,int(state["next"]-time.time()))
   timer.config(text=f"PRÓXIMA VITRINE: {remaining//3600:02d}:{(remaining%3600)//60:02d}:{remaining%60:02d}")
   if remaining<=0:load()
   win.after(1000,tick)
  self._social_button(body,"PACOTES DE RUBIS",lambda:messagebox.showinfo("Pacotes de rubis","Pacotes disponiveis: 25, 60, 140 e 320 rubis. O checkout por Pix/cartao ainda precisa ser conectado a um provedor de pagamento; nenhuma cobranca sera feita nesta versao.",parent=win)).pack(side="left",pady=(8,0))
  self._social_button(body,"ATUALIZAR VITRINE",load).pack(side="left",padx=8,pady=(8,0))
  self._social_button(body,"FECHAR",win.destroy).pack(side="right",pady=(8,0))
  load();tick()
 def buy_rotating_item(self,entry,win,reload_shop):
  if not messagebox.askyesno("Confirmar compra",f"Comprar {entry['item']}? O servidor vai validar seu saldo.",parent=win):return
  def done(data,error):
   if not win.winfo_exists():return
   if error:messagebox.showwarning("Loja",str(error),parent=win);return
   self.profiles[self.user]=dict(data.get("profile") or self.default_profile())
   self.save()
   messagebox.showinfo("Compra concluída",f"{entry['item']} foi adicionado à sua coleção!",parent=win)
   reload_shop()
  self.cloud_async("POST","/shop/purchase",{"item_id":entry["id"]},callback=done)

 def render_scroll_store(self,kind):
  p=self.default_profile();is_celebration=kind=="celebrations"
  title="LOJA DE COMEMORAÇÕES" if is_celebration else "LOJA DE DRIBLES"
  subtitle="Desbloqueie movimentos de comemoração e equipe seu favorito" if is_celebration else "Adquira novos dribles para mudar o estilo dentro de campo"
  self.c.create_text(65,125,text=title,anchor="w",font=("Arial",19,"bold"),fill="#f2f6ff")
  self.c.create_text(65,155,text=subtitle,anchor="w",font=("Arial",9,"bold"),fill="#8feaff")
  shell=tk.Frame(self.root,bg="#17213b",highlightbackground="#5d70a8",highlightthickness=2)
  shell.place(x=48,y=180,width=904,height=365)
  cv=tk.Canvas(shell,bg="#17213b",highlightthickness=0)
  bar=tk.Scrollbar(shell,orient="vertical",command=cv.yview)
  inner=tk.Frame(cv,bg="#17213b");window=cv.create_window((0,0),window=inner,anchor="nw")
  inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
  cv.bind("<Configure>",lambda e:cv.itemconfigure(window,width=e.width))
  cv.configure(yscrollcommand=bar.set)
  cv.pack(side="left",fill="both",expand=True,padx=(8,0),pady=8);bar.pack(side="right",fill="y",padx=5,pady=8)
  inner.grid_columnconfigure(0,weight=1);inner.grid_columnconfigure(1,weight=1);inner.grid_columnconfigure(2,weight=1)
  items=self.CELEBRATIONS if is_celebration else self.DRIBBLES
  owned=p.setdefault("owned_celebrations",["Clássica"]) if is_celebration else p.setdefault("owned_dribbles",["Pedalada"])
  if is_celebration:p.setdefault("celebration","Clássica")
  for i,name in enumerate(items):
   card=tk.Frame(inner,bg="#202849",highlightbackground="#425b91",highlightthickness=1,width=276,height=112,padx=9,pady=7)
   card.grid(row=i//3,column=i%3,padx=5,pady=5,sticky="nsew");card.grid_propagate(False)
   if is_celebration:
    symbol=self.CELEBRATION_SYMBOLS.get(name,"✦")
    tk.Label(card,text=symbol,bg="#354978",fg="#ffe28a",font=("Arial",17,"bold"),width=3,height=1).pack(side="left",padx=(0,8))
   content=tk.Frame(card,bg="#202849");content.pack(side="left",fill="both",expand=True)
   tk.Label(content,text=name,bg="#202849",fg="white",font=("Arial",9,"bold"),anchor="w").pack(fill="x")
   if name in owned:
    status="EQUIPADA" if is_celebration and p.get("celebration")==name else "ADQUIRIDO"
    tk.Label(content,text=status,bg="#202849",fg="#9ef2b0",font=("Arial",8,"bold")).pack(anchor="w",pady=(2,3))
    if is_celebration and p.get("celebration")!=name:
     tk.Button(content,text="EQUIPAR",command=lambda n=name:self.equip_celebration(n),bg="#70dfff",fg="#101426",font=("Arial",8,"bold"),relief="flat",cursor="hand2").pack(anchor="w")
   elif is_celebration:
    row=tk.Frame(content,bg="#202849");row.pack(anchor="w",pady=(4,0))
    tk.Button(row,text="300 MOEDAS",command=lambda n=name:self.buy_celebration(n,"coins"),bg="#425b91",fg="white",font=("Arial",7,"bold"),relief="flat",cursor="hand2").pack(side="left",padx=(0,4))
    tk.Button(row,text="2 RUBIS",command=lambda n=name:self.buy_celebration(n,"rubies"),bg="#8d4e8c",fg="white",font=("Arial",7,"bold"),relief="flat",cursor="hand2").pack(side="left")
   else:
    tk.Label(content,text="500 moedas  •  3 rubis",bg="#202849",fg="#aebbd5",font=("Arial",7,"bold")).pack(anchor="w",pady=(2,3))
    row=tk.Frame(content,bg="#202849");row.pack(anchor="w")
    tk.Button(row,text="500 MOEDAS",command=lambda n=name:self.buy_dribble(n,"coins"),bg="#425b91",fg="white",font=("Arial",7,"bold"),relief="flat",cursor="hand2").pack(side="left",padx=(0,4))
    tk.Button(row,text="3 RUBIS",command=lambda n=name:self.buy_dribble(n,"rubies"),bg="#8d4e8c",fg="white",font=("Arial",7,"bold"),relief="flat",cursor="hand2").pack(side="left")
   self._bind_scroll_tree(card,cv)
  wallet=f"CARTEIRA  •  {p['coins']:,} MOEDAS  •  {p['rubies']} RUBIS".replace(",","." )
  self.c.create_text(500,562,text=wallet,anchor="center",font=("Arial",10,"bold"),fill="#ffe28a")
  self.c.create_window(500,605,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=34)
 def leave_squad(self):
  if not self.cloud_token:messagebox.showinfo("Squad","Entre na conta online primeiro.",parent=self.root);return
  if not messagebox.askyesno("Sair do squad","Quer sair do squad atual? Se você for o líder, o squad será encerrado.",parent=self.root):return
  self.cloud_async("POST","/squad/leave",callback=lambda r,e:(messagebox.showinfo("Squad","Você saiu do squad." if not e else str(e),parent=self.root),self.online_refresh()))
 def load_global_tops(self):
  if not getattr(self,"tops_panels",None):return
  if not self.cloud_token:
   self.c.itemconfigure(self.tops_status,text="Entre na conta online para consultar os tops globais.",fill="#ffb08a")
   for key,unit,item in self.tops_panels:self.c.itemconfigure(item,text="Faça login para ver o ranking global.")
   return
  self.c.itemconfigure(self.tops_status,text="Atualizando rankings globais...",fill="#ffe58a")
  def done(data,error):
   if getattr(self,"screen","")!="tops":return
   if error:
    self.c.itemconfigure(self.tops_status,text="Não foi possível carregar os rankings: "+str(error)[:75],fill="#ff9b83");return
   for key,unit,item in self.tops_panels:
    rows=data.get(key,[]);out=[]
    for i,row in enumerate(rows[:5],1):
     value=row.get("value",0)
     if key=="playtime_seconds":
      mins=int(value)//60;hours=mins//60;out.append(f"{i}. {row.get('username','?')}  ?  {hours}h {mins%60:02d}m")
     else:out.append(f"{i}. {row.get('username','?')}  ?  {int(value):,} {unit.lower()}")
    self.c.itemconfigure(item,text="\n".join(out) if out else "Ainda não há estatísticas registradas.")
   self.c.itemconfigure(self.tops_status,text="RANKINGS GLOBAIS ? ATUALIZADOS AGORA",fill="#9ef2b0")
  self.cloud_async("GET","/leaderboard/stats",callback=done)

 def online_refresh(self):
  if not self.cloud_url or not self.cloud_token:
   self.c.itemconfigure(self.online_status,text="Entre em uma conta da nuvem para ver jogadores e squads.")
   self.c.itemconfigure(self.online_rank,text="CONTA LOCAL / OFFLINE")
   self.c.itemconfigure(self.online_squad,text="SEU SQUAD: faça login para carregar.")
   return
  self.c.itemconfigure(self.online_status,text="Atualizando jogadores, amigos e convites...")
  token=self.cloud_token
  def worker():
   try:
    self.cloud_request("POST","/heartbeat",token=token)
    online=self.cloud_request("GET","/online",token=token)
    me=self.cloud_request("GET","/me",token=token)
    squad=self.cloud_request("GET","/squad",token=token)
    invites=self.cloud_request("GET","/squad/invites",token=token)
    requests=self.cloud_request("GET","/friends/requests",token=token)
    friends=self.cloud_request("GET","/friends",token=token)
    join_requests=self.cloud_request("GET","/squad/requests",token=token)
    err=None
   except Exception as e:err=e
   def finish():
    if getattr(self,"screen","")!="online":return
    if err:
     self.c.itemconfigure(self.online_status,text="Falha ao consultar servidor: "+str(err)[:100])
     self.c.itemconfigure(self.online_rank,text="SEM CONEXÃO")
     self.c.itemconfigure(self.online_squad,text="Não foi possível carregar seu squad.")
     return
    self.c.itemconfigure(self.online_status,text=f"● {len(online)} JOGADORES ONLINE   •   {len(friends)} AMIGOS   •   {len(invites)} CONVITES   •   {len(requests)} PEDIDOS DE AMIZADE")
    rank=me.get("rank",{})
    self.c.itemconfigure(self.online_rank,text=self.rank_label(rank).upper()+f"  •  {rank.get('points',0)} PONTOS")
    current=squad.get("squad")
    if current:
     members=squad.get("members",[])
     names=", ".join(m.get("username","?") for m in members)
     label=f"SQUAD: {current.get('name')}  •  LÍDER: {current.get('leader')}  •  {len(members)}/5 MEMBROS  •  {names}"
    else:label="SEU SQUAD: você ainda não faz parte de um grupo. Crie um ou encontre um com vagas."
    if join_requests:label+=f"  •  {len(join_requests)} PEDIDO(S) PARA SEU SQUAD"
    self.c.itemconfigure(self.online_squad,text=label)
   try:self.root.after(0,finish)
   except Exception:pass
  threading.Thread(target=worker,daemon=True).start()
 def notifications_dialog(self):
  if not self.cloud_token:
   messagebox.showinfo("Notificações","Entre na conta online primeiro.",parent=self.root);return
  win,body=self._social_window("✉ CENTRAL DE NOTIFICAÇÕES","Presentes, amizades e convites • tudo organizado em um só lugar",720,620)
  summary=tk.Label(body,text="CARREGANDO NOTIFICAÇÕES...",bg="#101426",fg="#8feaff",font=("Arial",9,"bold"))
  summary.pack(anchor="w",pady=(0,8))
  inner,cv=self._social_scroll_list(body)
  def load():
   for child in inner.winfo_children():child.destroy()
   summary.config(text="SINCRONIZANDO COM A NUVEM...",fg="#8feaff")
   pending={"gifts":None,"friends":None,"invites":None,"squad":None}
   errors=[]
   def collect(key,rows,error):
    if not win.winfo_exists():return
    pending[key]=rows or []
    if error:errors.append(str(error))
    if any(v is None for v in pending.values()):return
    count=sum(len(v) for v in pending.values())
    summary.config(text=f"{count} NOTIFICAÇÃO(ÕES) PENDENTE(S)",fg="#9ef2b0" if count else "#aebbd5")
    def card(title,desc,buttons):
     box=tk.Frame(inner,bg="#202849",highlightbackground="#40598c",highlightthickness=1,padx=12,pady=10);box.pack(fill="x",padx=5,pady=5)
     tk.Label(box,text=title,bg="#202849",fg="#f2f6ff",font=("Arial",10,"bold")).pack(anchor="w")
     tk.Label(box,text=desc,bg="#202849",fg="#b9c9e8",font=("Arial",9),wraplength=570,justify="left").pack(anchor="w",pady=(4,7))
     row=tk.Frame(box,bg="#202849");row.pack(anchor="w")
     for label,fn in buttons:self._social_button(row,label,fn,True).pack(side="left",padx=(0,6))
     self._bind_scroll_tree(box,cv)
    for gift in pending["gifts"]:
     labels={"coins":"Hubi/moedas","rubies":"rubis","accessory":"acessório","celebration":"emote","dribble":"drible","emoji":"reação"}
     desc=(f"{int(gift.get('amount',1)):,} {labels.get(gift.get('kind'),'presente')}".replace(",",".")) if gift.get("kind") in ("coins","rubies") else f"{labels.get(gift.get('kind'),'presente')}: {gift.get('item','')}"
     card("🎁 PRESENTE DO OWNER",f"{gift.get('sender','OWNER')} enviou: {desc}",[("RESGATAR",lambda gid=gift.get("id"):claim(gid))])
    for req in pending["friends"]:
     name=req.get("username","Jogador")
     card("👤 PEDIDO DE AMIZADE",f"{name} quer adicionar você.",[("ACEITAR",lambda n=name:friend_accept(n))])
    for inv in pending["invites"]:
     name=inv.get("name","Squad");sender=inv.get("sender","Jogador");iid=inv.get("id")
     card("🛡 CONVITE PARA SQUAD",f"{sender} convidou você para {name}.",[("ACEITAR CONVITE",lambda v=iid:invite_accept(v))])
    for req in pending["squad"]:
     name=req.get("sender","Jogador");squad_name=req.get("name","seu squad")
     card("⚽ PEDIDO PARA ENTRAR NO SEU SQUAD",f"{name} quer entrar em {squad_name}.",[("ACEITAR JOGADOR",lambda n=name:squad_accept(n))])
    if not count:
     tk.Label(inner,text="✦ TUDO EM DIA!\nVocê não tem notificações pendentes.",bg="#151e36",fg="#9ef2b0",font=("Arial",13,"bold"),padx=25,pady=45).pack(fill="x",padx=8,pady=12)
    if errors:summary.config(text=f"{count} PENDENTE(S) • alguns dados não carregaram",fg="#ffbf78")
   self.cloud_async("GET","/gifts/inbox",callback=lambda r,e:collect("gifts",r.get("gifts",[]) if isinstance(r,dict) else [],e))
   self.cloud_async("GET","/friends/requests",callback=lambda r,e:collect("friends",r,e))
   self.cloud_async("GET","/squad/invites",callback=lambda r,e:collect("invites",r,e))
   self.cloud_async("GET","/squad/requests",callback=lambda r,e:collect("squad",r,e))
  def claim(gid):
   def done(result,error):
    if error:messagebox.showwarning("Presente",str(error),parent=win);return
    profile=result.get("profile") or {}
    p=self.default_profile()
    for key,value in profile.items():p[key]=value
    self.save()
    messagebox.showinfo("Presente","Presente resgatado com sucesso!\nSua carteira e inventário foram atualizados.",parent=win)
    load()
   self.cloud_async("POST",f"/gifts/claim/{gid}",callback=done)
  def friend_accept(name):
   self.cloud_async("POST","/friends/accept",{"username":name},callback=lambda r,e:(messagebox.showinfo("Amizade",f"{name} foi adicionado à sua lista!",parent=win) if not e else messagebox.showwarning("Amizade",str(e),parent=win),load() if not e else None))
  def invite_accept(iid):
   self.cloud_async("POST","/squad/accept",{"invite_id":iid},callback=lambda r,e:(messagebox.showinfo("Squad","Você entrou no squad!",parent=win) if not e else messagebox.showwarning("Squad",str(e),parent=win),load() if not e else None))
  def squad_accept(name):
   self.cloud_async("POST","/squad/request/accept",{"username":name},callback=lambda r,e:(messagebox.showinfo("Squad",f"{name} entrou no seu squad!",parent=win) if not e else messagebox.showwarning("Squad",str(e),parent=win),load() if not e else None))
  actions=tk.Frame(body,bg="#101426");actions.pack(fill="x",pady=(8,0))
  self._social_button(actions,"ATUALIZAR",load,True).pack(side="left")
  self._social_button(actions,"FECHAR",win.destroy).pack(side="right")
  load()
 def check_gift_inbox(self):
  # Presentes permanecem pendentes até o jogador tocar em RESGATAR na central.
  return
 def start_presence(self):
  if getattr(self,"presence_started",False):return
  self.presence_started=True
  def pulse():
   if not self.cloud_token:
    self.presence_started=False;return
   token=self.cloud_token
   def worker():
    try:self.cloud_request("POST","/heartbeat",token=token)
    except Exception as e:print("Cloud presence:",e)
   threading.Thread(target=worker,daemon=True).start()
   self.root.after(30000,pulse)
  pulse()
 def online_heartbeat(self):
  if getattr(self,"screen","")!="online" or not self.cloud_token:return
  token=self.cloud_token
  def worker():
   try:self.cloud_request("POST","/heartbeat",token=token)
   except Exception as e:print("Online heartbeat:",e)
  threading.Thread(target=worker,daemon=True).start()
  self.root.after(30000,self.online_heartbeat)
 def ranked_queue(self):
  if getattr(self,"ranked_searching",False) or getattr(self,"ranked_queue_request_busy",False):return
  if not self.cloud_token:
   self.c.itemconfigure(self.online_status,text="Entre na conta online primeiro.");return
  self.ranked_searching=True;self.ranked_queue_request_busy=True
  self.c.itemconfigure(self.online_status,text="Buscando adversario real para 1v1...")
  def done(r,e):
   self.ranked_queue_request_busy=False
   if e:
    self.ranked_searching=False;self.c.itemconfigure(self.online_status,text="Erro na fila: "+str(e)[:90]);return
   if r.get("match_found"):self.start_ranked_match(r)
   else:
    self.c.itemconfigure(self.online_status,text=r.get("message","Na fila 1v1..."))
    self.root.after(1800,self.ranked_poll)
  self.cloud_async("POST","/ranked/queue",callback=done)
 def ranked_poll(self):
  if not getattr(self,"ranked_searching",False) or not self.cloud_token or getattr(self,"ranked_poll_busy",False):return
  self.ranked_poll_busy=True
  def done(r,e):
   self.ranked_poll_busy=False
   if e:
    self.c.itemconfigure(self.online_status,text="Reconectando a fila...")
    self.root.after(2500,self.ranked_poll);return
   if r.get("match_found"):self.start_ranked_match(r)
   elif r.get("queued"):
    self.c.itemconfigure(self.online_status,text="Na fila ranqueada 1v1 • aguardando jogador...")
    self.root.after(1800,self.ranked_poll)
   else:self.ranked_searching=False;self.c.itemconfigure(self.online_status,text="Voce saiu da fila.")
  self.cloud_async("GET","/ranked/status",callback=done)
 def start_ranked_match(self,info):
  match_id=info.get("match_id")
  if not match_id:return
  if getattr(self,"ranked_game",False) and getattr(self,"ranked_match_id",None)==match_id:return
  if getattr(self,"ranked_starting_match_id",None)==match_id:return
  self.ranked_starting_match_id=match_id
  self.ranked_searching=False;self.ranked_queue_request_busy=False;self.ranked_poll_busy=False;self.ranked_result_screen=False;self.ranked_game=True;self.ranked_match_id=match_id;self.ranked_side=info.get("side","a");self.ranked_opponent=info.get("opponent","Adversario")
  self._ranked_ping_samples=[];self._ranked_ping_probe_busy=False;self._ranked_ping_probe_at=0.0;self._ranked_sync_ms=None
  self.clear_widgets();self.c.delete("all");self.running=True;self.paused=False;self.score=[0,0];self.clock=180.;self.charge=0.;self.charging=False;self.toast="";self.toast_t=0.;self.tackle_cd=0.;self.dribble_cd=0.;self.slide_t=0.;self.dribble_t=0.;self.slide_dir=(1.,0.);self.anim_t=0.;self.goal_t=0.;self.goal_team=0;self.goal_scorer="";self.playtime_save_t=0.;self.setpiece_t=0.;self.setpiece_kind="";self.gk_action_t=0.;self.gk_action="";self.emote_t=0.;self.sprint_toggle=False;self.user_is_goalkeeper=False;self.is_goalkeeper=False;self.temporary_goalkeeper=False;self.mercy_pending=False;self.match_result_shown=False
  if not hasattr(self,"blue"):self.blue=tk.StringVar(value="Flamengo")
  if not hasattr(self,"red"):self.red=tk.StringVar(value="Palmeiras")
  # Motor normal: f?sica, colis?es, stamina, chute, carrinho, drible, escanteios e visual.
  # Online: 1 humano por lado + 1 goleiro autom?tico por lado. Sem atletas de linha bot.
  self.ps=[Player(0,190,325,1),Player(1,810,325,1),Player(0,105,325,0),Player(1,895,325,0)]
  for q in self.ps:q.vx=0.;q.vy=0.;q.leap_t=0.;q.dive_dir=(0.,0.)
  self.ps[0].gk=False;self.ps[1].gk=False;self.ps[2].gk=True;self.ps[3].gk=True
  self.active=0 if self.ranked_side=="a" else 1
  self.ball={"x":500.,"y":325.,"vx":0.,"vy":0.,"o":None};self.lasttouch=None;self.lastpass=None
  self.ranked_last_touch_side="a";self.ranked_setpiece=None;self.ranked_last_setpiece_at=0.;self.ranked_last_sync=0.;self.ranked_sync_busy=False;self.ranked_done=False;self.ranked_status="AO VIVO";self.ranked_finish_sent=False;self.ranked_pending_kick=None;self.ranked_last_kick=0.;self.ranked_last_kick_seq=0;self.ranked_result=None;self.ranked_mercy_pending=False
  self.last=time.perf_counter();self.keys.clear();self.screen="ranked_match";self.root.focus_force();self.c.focus_set()
 def ranked_ping_probe(self):
  if not getattr(self,"ranked_game",False) or not self.cloud_token or getattr(self,"_ranked_ping_probe_busy",False):return
  now=time.perf_counter()
  if now-getattr(self,"_ranked_ping_probe_at",0.0)<1.5:return
  self._ranked_ping_probe_at=now;self._ranked_ping_probe_busy=True;token=self.cloud_token
  def worker():
   started=time.perf_counter()
   try:
    self.cloud_request("GET","/ranked/ping",token=token)
    sample=(time.perf_counter()-started)*1000.0
    samples=getattr(self,"_ranked_ping_samples",[]);samples.append(sample);del samples[:-7]
    self._ranked_ping_samples=samples
    ordered=sorted(samples);self.ping_ms=ordered[len(ordered)//2]
   except Exception as e:print("Ranked ping probe:",e)
   finally:
    self._ranked_ping_probe_busy=False
  threading.Thread(target=worker,daemon=True).start()
 def ranked_sync(self):
  if not getattr(self,"ranked_game",False) or self.ranked_sync_busy or not self.cloud_token:return
  self.ranked_sync_busy=True;token=self.cloud_token;mid=self.ranked_match_id;side=self.ranked_side;p=self.ps[self.active];b=self.ball
  owner=b.get("o")
  owner_side=("a" if owner.t==0 else "b") if owner is not None else None
  payload={"x":p.x,"y":p.y,"ball_x":b["x"],"ball_y":b["y"],"ball_vx":b["vx"],"ball_vy":b["vy"],"score_a":self.score[0],"score_b":self.score[1],"remaining":self.clock,"last_touch_side":getattr(self,"ranked_last_touch_side","a"),"ball_owner_side":owner_side}
  if side=="a" and getattr(self,"ranked_setpiece",None):payload["setpiece"]=self.ranked_setpiece
  pending_kick=self.ranked_pending_kick if side=="b" else None
  if pending_kick:payload.update({"kick_dx":pending_kick[0],"kick_dy":pending_kick[1],"kick_power":pending_kick[2]})
  def worker():
   try:
    started=time.perf_counter()
    state=self.cloud_request("POST","/ranked/state/"+mid,payload,token)
    self._ranked_sync_ms=(time.perf_counter()-started)*1000.0
    # O lado A e o árbitro da partida: finalize usando o placar local recém-enviado.
    # Não dependa do estado devolvido pelo servidor, que pode chegar defasado.
    if side=="a" and (abs(int(payload.get("score_a",0))-int(payload.get("score_b",0)))>=7 or float(payload.get("remaining",180))<=0):
     finish_result=self.cloud_request("POST","/ranked/finish/"+mid,{},token)
     state["finish_result"]=finish_result
     state["status"]="completed"
     state["result"]={"points_delta":finish_result.get("points_delta",0),"rank":finish_result.get("rank",{})}
    err=None
   except Exception as e:state=None;err=e
   def finish():
    self.ranked_sync_busy=False
    if not getattr(self,"ranked_game",False):return
    if err:self.ranked_status="RECONNECTING..."
    else:
     if pending_kick and self.ranked_pending_kick==pending_kick:self.ranked_pending_kick=None
     st=state.get("state") or {};opp="b" if side=="a" else "a";remote=st.get(opp,{})
     if remote:
      q=self.ps[1 if side=="a" else 0]
      target_x=float(remote.get("x",q.x));target_y=float(remote.get("y",q.y))
      q.x+=max(-90.,min(90.,target_x-q.x));q.y+=max(-90.,min(90.,target_y-q.y))
     self.ranked_last_touch_side=st.get("last_touch_side",getattr(self,"ranked_last_touch_side","a"))
     ball=st.get("ball",{})
     owner_side=st.get("ball_owner_side")
     # A autoridade continua com quem chutou, mesmo quando a bola est? livre.
     # Isso impede o lado A de apagar um chute do lado B com um snapshot antigo.
     ball_authority=st.get("ball_authority_side",owner_side or "a")
     if ball and ball_authority!=side:
      owner_index=0 if owner_side=="a" else 1 if owner_side=="b" else None
      owner_player=self.ps[owner_index] if owner_index is not None else None
      if owner_player is not None:self.lasttouch=owner_player
      self.ball.update(x=float(ball.get("x",self.ball["x"])),y=float(ball.get("y",self.ball["y"])),vx=float(ball.get("vx",0)),vy=float(ball.get("vy",0)),o=owner_player)
     if side!="a":
      self.score=list(st.get("score",[0,0]));server_remaining=float(st.get("time",180));server_updated=float(st.get("last_update",time.time()));self.clock=max(0.,server_remaining-max(0.,time.time()-server_updated))
      kick=st.get("kick") or {}
      if kick and float(kick.get("at",0))>self.ranked_last_kick:
       self.ranked_last_kick=float(kick["at"]);q=self.ps[1];self.ranked_last_touch_side="b";self.lasttouch=q
       self.ball.update(x=q.x,y=q.y,vx=float(kick.get("dx",0))*float(kick.get("power",430)),vy=float(kick.get("dy",0))*float(kick.get("power",430)),o=None)
     setpiece=st.get("setpiece") or {}
     setpiece_at=float(setpiece.get("at",0) or 0)
     if setpiece_at>getattr(self,"ranked_last_setpiece_at",0):
      self.ranked_last_setpiece_at=setpiece_at
      team=int(setpiece.get("team",-1))
      local_team=0 if side=="a" else 1
      if str(setpiece.get("kind","")).upper()=="SAIDA":
       for actor in self.ps:
        actor.vx=0.;actor.vy=0.
        if actor.gk:actor.x=105 if actor.t==0 else 895;actor.y=325.
        elif actor.t==team:actor.x=500.;actor.y=325.
        else:actor.x=300. if actor.t==0 else 700.;actor.y=325.
       receiver=self.ps[self.active] if team==local_team else None
      elif team!=local_team:receiver=None
      elif str(setpiece.get("kind","")).upper()=="TIRO DE META":
       receiver=next((q for q in self.ps if q.gk and q.t==team),None)
      else:receiver=self.ps[self.active]
      self.ball.update(x=float(setpiece.get("x",500)),y=float(setpiece.get("y",325)),vx=0.,vy=0.,o=receiver)
      self.ranked_setpiece=setpiece
      self.ranked_status=str(setpiece.get("kind","BOLA PARADA"))
     if state.get("status")=="completed":
      self.ranked_done=True;self.ranked_status="RESULTADO SALVO"
      self.ranked_result=state.get("result") or state.get("finish_result") or {}
      self.root.after(0,lambda:self.show_ranked_result(self.ranked_result))
   try:self.root.after(0,finish)
   except Exception:pass
  threading.Thread(target=worker,daemon=True).start()
 def update_ranked(self,dt):
  if not getattr(self,"ranked_game",False):return
  self.ranked_ping_probe()
  if self.ranked_done:
   now=time.perf_counter()
   if now-self.ranked_last_sync>1.0:self.ranked_last_sync=now;self.ranked_sync()
   return
  self.update(dt)
  now=time.perf_counter()
  if self.ranked_game and now-self.ranked_last_sync>.18:
   self.ranked_last_sync=now;self.ranked_sync()
 def draw_ranked(self):
  c=self.c;c.delete("all")
  if "pitch" in self.img:c.create_image(0,0,image=self.img["pitch"],anchor="nw")
  else:c.create_rectangle(0,0,W,H,fill="#287b45",outline="")
  if getattr(self,"field_texture_img",None):c.create_image(0,0,image=self.field_texture_img,anchor="nw")
  if getattr(self,"crowd_img",None):c.create_image(0,0,image=self.crowd_img,anchor="nw")
  if getattr(self,"goal_img",None):c.create_image(0,0,image=self.goal_img,anchor="nw")
  for i,q in enumerate(sorted(self.ps,key=lambda a:a.y)):
   original_index=self.ps.index(q)
   self.draw_match_avatar(q,self.profile() if original_index==self.active else {},self.anim_t*13+i*2)
   c.create_oval(q.x-18,q.y-25,q.x+18,q.y+25,outline="#f3ff83" if original_index==self.active else ("#ffe17b" if q.gk else "#ffffff"),width=2)
   c.create_text(q.x,q.y-36,text=("GK" if q.gk else (self.user if original_index==self.active else self.ranked_opponent)),font=("Arial",9,"bold"),fill="#ffe17b" if q.gk else "white")
   if q.gk and getattr(q,"leap_t",0)>0:
    c.create_oval(q.x-29,q.y-25,q.x+29,q.y+25,outline="#8cecff",width=3)
  reaction=getattr(self,"ranked_reaction",None)
  if reaction and time.perf_counter()-reaction[2]<2.4:
   target=self.ps[self.active] if reaction[0]==self.user else self.ps[1-self.active]
   ry=max(82,target.y-78);c.create_oval(target.x-29,ry-25,target.x+29,ry+25,fill="#f4f7ff",outline="#70dfff",width=3)
   c.create_polygon(target.x-8,ry+21,target.x+5,ry+21,target.x,ry+34,fill="#f4f7ff",outline="#70dfff")
   c.create_text(target.x,ry,text=self._emoji_glyph(reaction[1]),font=("Segoe UI Emoji",23))
  b=self.ball;c.create_oval(b["x"]-9,b["y"]-9,b["x"]+9,b["y"]+9,fill="#fff4d0",outline="#1b2434",width=2)
  c.create_rectangle(0,0,W,67,fill="#101a2b",outline="#6fe8ff",width=2)
  c.create_text(500,24,text=f"RANQUEADA  •  {self.score[0]} x {self.score[1]}  •  {int(self.clock//60):02d}:{int(self.clock%60):02d}",font=("Arial",15,"bold"),fill="white")
  c.create_text(500,48,text=f"VOCÊ: {self.user}     ADVERSÁRIO: {self.ranked_opponent}     ESC: MENU",font=("Arial",9,"bold"),fill="#a9d9ef")
  if self.paused:self.draw_pause_menu()
  c.create_rectangle(350,12,650,66,fill="#101426",outline="#7ce7ff",width=2)
  c.create_text(500,27,text=f"{self.score[0]}  x  {self.score[1]}",font=("Arial",22,"bold"),fill="white")
  ping_label=f"PING {self.ping_ms:.0f} ms" if self.ping_ms is not None else "PING --"
  sync_value=getattr(self,"_ranked_sync_ms",None)
  sync_label=f"SYNC {sync_value:.0f} ms" if sync_value is not None else "SYNC --"
  c.create_text(500,8,text=ping_label+"  |  "+sync_label,font=("Arial",8,"bold"),fill="#9fffd0")
  if self.settings.get("show_fps",True):c.create_text(78,50,text=f"FPS {self.fps:.0f}",font=("Arial",9,"bold"),fill="#9fffd0")
  c.create_text(500,51,text=f"{int(self.clock//60):02d}:{int(self.clock%60):02d}   •   RANQUEADA 1V1",font=("Arial",9,"bold"),fill="#ffe17b")
  c.create_text(500,615,text="WASD/SETAS MOVER  •  CLIQUE CHUTAR  •  E DESARMAR  •  ESC SAIR",font=("Arial",10,"bold"),fill="white")
  c.create_text(500,590,text=self.ranked_status,font=("Arial",10,"bold"),fill="#7ce7ff")
  c.create_rectangle(838,563,978,605,fill="#354978",outline="#7ce7ff",width=2)
  c.create_text(908,584,text="CHAT / EMOJIS",font=("Arial",9,"bold"),fill="white")
 def buy_emoji(self,key,price):
  p=self.default_profile();owned=p.setdefault("owned_emojis",list(self.EMOJI_STARTER))
  if key in owned:return
  if p.get("coins",0)<price:
   messagebox.showinfo("Emoji Store","Moedas insuficientes para comprar essa reação.",parent=self.root);return
  p["coins"]-=price;owned.append(key)
  self.save();self.menu("emojis")
 def equip_emoji(self,key):
  p=self.default_profile();items=p.setdefault("equipped_emojis",list(self.EMOJI_STARTER))
  if key not in p.setdefault("owned_emojis",list(self.EMOJI_STARTER)):return
  if key in items:return
  if len(items)>=4:
   messagebox.showinfo("Emojis","Você só pode equipar 4 emojis. Remova um primeiro.",parent=self.root);return
  items.append(key);self.save();self.menu("emojis")
 def unequip_emoji(self,key):
  p=self.default_profile();items=p.setdefault("equipped_emojis",list(self.EMOJI_STARTER))
  if key in items and len(items)>1:items.remove(key);self.save();self.menu("emojis")
 def _emoji_glyph(self,key):
  return next((g for k,g,_,_,_ in self.EMOJI_ITEMS if k==key),"")
 def open_match_chat(self):
  if not self.cloud_token or not getattr(self,"ranked_match_id",None):return
  self._open_chat_window("CHAT DA RANQUEADA","/ranked/chat/"+self.ranked_match_id)
 def open_squad_chat(self):
  if not self.cloud_token:
   messagebox.showinfo("Chat do squad","Entre na sua conta online primeiro.",parent=self.root);return
  self._open_chat_window("CHAT DO SQUAD","/squad/chat")
 def _open_chat_window(self,title,endpoint):
  if getattr(self,"chat_window",None) is not None:
   try:
    if self.chat_window.winfo_exists():
     if getattr(self,"chat_endpoint",None)==endpoint:self.chat_window.lift();return
     self.chat_window.destroy()
   except Exception:pass
  win,body=self._social_window(title,"Mensagens e reações em tempo real • respeite os outros jogadores",520,560)
  self.chat_window=win;self.chat_endpoint=endpoint;win.protocol("WM_DELETE_WINDOW",lambda:(setattr(self,"chat_window",None),win.destroy()))
  log=tk.Frame(body,bg="#151e36");log.pack(fill="both",expand=True)
  txt=tk.Text(log,bg="#151e36",fg="#edf3ff",insertbackground="white",font=("Arial",10),wrap="word",state="disabled",relief="flat",padx=10,pady=10)
  bar=tk.Scrollbar(log,command=txt.yview);txt.configure(yscrollcommand=bar.set);txt.pack(side="left",fill="both",expand=True);bar.pack(side="right",fill="y")
  row=tk.Frame(body,bg="#101426");row.pack(fill="x",pady=(8,4))
  value=tk.StringVar();entry=tk.Entry(row,textvariable=value,bg="#202849",fg="white",insertbackground="white",font=("Arial",11),relief="flat")
  entry.pack(side="left",fill="x",expand=True,ipady=9,padx=(0,6))
  status=tk.Label(body,text="Conectando ao chat...",bg="#101426",fg="#8feaff",font=("Arial",8,"bold"));status.pack(anchor="w")
  after_id=0;alive={"value":True}
  def append_message(item):
   nonlocal after_id
   after_id=max(after_id,int(item.get("id",0)))
   sender=item.get("sender","Jogador");body_text=item.get("body","");emoji=item.get("emoji","");glyph=self._emoji_glyph(emoji)
   if emoji and endpoint.startswith("/ranked/chat/"):self.ranked_reaction=(sender,emoji,time.perf_counter())
   txt.configure(state="normal");txt.insert("end",f"{sender}: {body_text} {glyph}\n");txt.see("end");txt.configure(state="disabled")
  def poll():
   nonlocal after_id
   if not alive["value"] or not win.winfo_exists():return
   def done(rows,error):
    if not alive["value"] or not win.winfo_exists():return
    if error:status.config(text="Reconectando... "+str(error)[:65],fg="#ff9b83")
    else:
     for item in rows or []:append_message(item)
     status.config(text="● CHAT CONECTADO",fg="#9ef2b0")
    win.after(1600,poll)
   self.cloud_async("GET",endpoint+"?after_id="+str(after_id),callback=done)
  def send(body="",emoji=""):
   body=body.strip()
   if not body and not emoji:return
   self.cloud_async("POST",endpoint,{"body":body,"emoji":emoji},callback=lambda r,e:status.config(text=("Mensagem enviada" if not e else str(e)[:90]),fg="#9ef2b0" if not e else "#ff9b83"))
   if body:value.set("")
  def submit(event=None):
   send(value.get());return "break"
  entry.bind("<Return>",submit)
  tk.Button(row,text="ENVIAR",command=submit,bg="#70dfff",fg="#101426",font=("Arial",9,"bold"),relief="flat",padx=12).pack(side="right")
  quick=tk.Frame(body,bg="#101426");quick.pack(fill="x",pady=(5,0))
  p=self.default_profile();equipped=p.setdefault("equipped_emojis",list(self.EMOJI_STARTER))
  for key in equipped[:4]:
   tk.Button(quick,text=self._emoji_glyph(key),command=lambda k=key:send("",k),bg="#354978",fg="white",font=("Segoe UI Emoji",17),relief="flat",width=3).pack(side="left",padx=4)
  win.bind("<Destroy>",lambda e:alive.update(value=False) if e.widget is win else None)
  poll()
 def ranked_leave(self):
  self.ranked_searching=False
  if not self.cloud_token:
   self.c.itemconfigure(self.online_status,text="Entre com uma conta da nuvem primeiro.");return
  self.cloud_async("POST","/ranked/leave",callback=lambda r,e:self.c.itemconfigure(self.online_status,text=("Você saiu da fila." if not e else "Erro: "+str(e)[:90])))
 def friend_add_dialog(self):
  self.players_search_dialog()
 def player_profile_dialog(self):
  self.players_search_dialog()

 def _dpapi_crypt(self,data,decrypt=False):
  import ctypes
  from ctypes import wintypes
  class DATA_BLOB(ctypes.Structure):
   _fields_=[("cbData",wintypes.DWORD),("pbData",ctypes.POINTER(ctypes.c_ubyte))]
  raw=bytes(data);buf=(ctypes.c_ubyte*len(raw)).from_buffer_copy(raw)
  source=DATA_BLOB(len(raw),ctypes.cast(buf,ctypes.POINTER(ctypes.c_ubyte)))
  output=DATA_BLOB()
  if decrypt:
   ok=ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(source),None,None,None,None,0,ctypes.byref(output))
  else:
   ok=ctypes.windll.crypt32.CryptProtectData(ctypes.byref(source),"Supercopa Pixel login",None,None,None,0,ctypes.byref(output))
  if not ok:raise OSError("Windows nao conseguiu proteger as credenciais")
  try:return ctypes.string_at(output.pbData,output.cbData)
  finally:ctypes.windll.kernel32.LocalFree(output.pbData)
 def load_saved_login(self):
  try:
   import base64
   data=json.loads(self.login_store_path.read_text(encoding="utf-8"))
   encrypted=base64.b64decode(data["password"])
   password=self._dpapi_crypt(encrypted,True).decode("utf-8")
   return data.get("username",""),password
  except Exception:return "",""
 def save_login_credentials(self,username,password):
  try:
   import base64
   encrypted=self._dpapi_crypt(password.encode("utf-8"))
   self.login_store_path.write_text(json.dumps({"username":username,"password":base64.b64encode(encrypted).decode("ascii")},ensure_ascii=False),encoding="utf-8")
   try:os.chmod(self.login_store_path,0o600)
   except Exception:pass
  except Exception as e:print("Remember login:",e)
 def clear_saved_login(self):
  try:self.login_store_path.unlink(missing_ok=True)
  except Exception:pass

 def login_account(self,create=False):
  raw_name=self.auth_name.get().strip()
  # Converte letras Unicode de largura/estilo compat?vel para ASCII antes da API.
  name=unicodedata.normalize("NFKC",raw_name).strip()[:16]
  password=self.auth_pass.get()
  if not name.isascii() or not name.replace("_","").isalnum():
   self.auth_msg.config(text="Use no nick apenas letras sem acento, números ou _.",fg="#ff9b83");return
  if len(name)<3 or len(password)<4:
   self.auth_msg.config(text="Use nome com 3+ letras e senha com 4+ caracteres",fg="#ff9b83");return
  if self.cloud_url:
   if len(password)<6:
    self.auth_msg.config(text="Na conta da nuvem, a senha precisa ter pelo menos 6 caracteres.",fg="#ff9b83");return
   try:
    endpoint="/register" if create else "/login"
    result=self.cloud_request("POST",endpoint,{"username":name,"password":password})
    self.cloud_token=result["token"]
    self.start_presence()
    cloud_me=self.cloud_request("GET","/me",token=self.cloud_token)
    local_profile=self.profiles.get(name,{})
    cloud_profile=dict(cloud_me.get("profile") or {})
    # Recupera resgates antigos que ficaram apenas no arquivo local quando a API ignorava claimed_pass.
    try:
     merged_claims={int(t) for t in cloud_profile.get("claimed_pass",[])+local_profile.get("claimed_pass",[]) if 1<=int(t)<=30}
     cloud_profile["claimed_pass"]=sorted(merged_claims)
    except (TypeError,ValueError):cloud_profile["claimed_pass"]=[]
    if create and local_profile:
     local_profile=dict(local_profile);local_profile["claimed_pass"]=cloud_profile["claimed_pass"]
     self.profiles[name]=local_profile
    else:self.profiles[name]=cloud_profile
    # Use the server-issued immutable player ID, not a PC-local random ID.
    self.profiles[name]["id"]=cloud_me.get("player_id",result.get("player_id",self.profiles[name].get("id","--")))
    self.is_owner=cloud_me.get("role")=="owner"
    if self.is_owner:
     badges=self.profiles[name].setdefault("badges",[])
     if "OWNER" not in badges:badges.append("OWNER")
    self.user=name;self.default_profile()
    if getattr(self,"remember_login",None) and self.remember_login.get():self.save_login_credentials(name,password)
    else:self.clear_saved_login()
    self.menu("lobby");return
   except Exception as e:
    self.auth_msg.config(text="Nuvem: "+str(e)[:90],fg="#ff9b83");return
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
  self.user=name;self.default_profile()
  if getattr(self,"remember_login",None) and self.remember_login.get():self.save_login_credentials(name,password)
  else:self.clear_saved_login()
  self.menu("lobby")
 def panel(self,x1,y1,x2,y2,fill="#172326",outline="#55777a"):
  self.c.create_rectangle(x1,y1,x2,y2,fill=fill,outline=outline,width=2)
 def clear_widgets(self):
  for w in self.root.winfo_children():
   if w is not self.c:w.destroy()
 def menu(self,screen):
  self.clear_widgets();self.running=False;self.screen=screen;c=self.c;c.delete("all")
  c.create_rectangle(0,0,W,H,fill="#10191d",outline="")
  for yy in range(88,650,44):c.create_rectangle(0,yy,W,yy+21,fill="#172326" if (yy//44)%2 else "#121e22",outline="")
  c.create_rectangle(0,0,W,78,fill="#1b292d",outline="#55777a",width=2)
  c.create_text(28,38,text="SUPER COPA",anchor="w",font=("Arial",25,"bold"),fill="#b8d96b")
  if self.img.get("brand"):c.create_image(500,39,image=self.img["brand"])
  c.create_text(865,38,text=screen.upper()+"  /  PIXEL FOOTBALL",anchor="e",font=("Arial",10,"bold"),fill="#c2cdeb")
  c.create_window(940,38,window=self.btn("⚙",self.open_settings),width=42,height=32)
  if screen=="login":
   self.panel(285,105,715,620,"#101c17","#7ce7ff")
   c.create_text(500,153,text="CRIE SUA CONTA OU ENTRE",font=("Arial",19,"bold"),fill="#e9f7d1")
   c.create_text(500,188,text="Sua conta e progresso podem ser sincronizados com a nuvem" ,font=("Arial",9),fill="#aebcdd")
   c.create_text(500,238,text="NOME DO JOGADOR",font=("Arial",10,"bold"),fill="#9b8cff")
   saved_name,saved_password=self.load_saved_login()
   self.auth_name=tk.StringVar(value=saved_name);self.auth_pass=tk.StringVar(value=saved_password)
   self.remember_login=tk.BooleanVar(value=bool(saved_name and saved_password))
   self.name_entry=tk.Entry(self.root,textvariable=self.auth_name,font=("Arial",16,"bold"),justify="center",bg="#252e50",fg="white",insertbackground="white",relief="flat")
   c.create_window(500,272,window=self.name_entry,width=300,height=38)
   c.create_text(500,322,text="SENHA",font=("Arial",10,"bold"),fill="#9b8cff")
   self.pass_entry=tk.Entry(self.root,textvariable=self.auth_pass,show="●",font=("Arial",16),justify="center",bg="#252e50",fg="white",insertbackground="white",relief="flat")
   c.create_window(500,356,window=self.pass_entry,width=300,height=38)
   remember=tk.Checkbutton(self.root,text="Lembrar meu login neste PC",variable=self.remember_login,bg="#101c17",fg="#d8e6ff",activebackground="#101c17",activeforeground="white",selectcolor="#252e50",font=("Arial",9,"bold"))
   c.create_window(500,393,window=remember)
   c.create_window(500,420,window=self.btn("ENTRAR NA CONTA",lambda:self.login_account(False)),width=240,height=42)
   c.create_window(500,470,window=self.btn("＋ CRIAR CONTA",lambda:self.login_account(True)),width=240,height=42)
   c.create_text(500,520,text="☁ SERVIDOR ONLINE AUTOMÁTICO",font=("Arial",10,"bold"),fill="#7ce7ff")
   self.auth_msg=tk.Label(self.root,text="Conectando ao servidor...",bg="#101c17",fg="#9eafd8",font=("Arial",8))
   c.create_window(500,545,window=self.auth_msg)
   c.create_text(500,570,text="Conta na nuvem: senha com 6+ caracteres",font=("Arial",8,"bold"),fill="#cbd8f4")
   c.create_window(500,600,window=self.btn("TROCAR SERVIDOR  •  FLY / RENDER",self.configure_cloud),width=285,height=34)
   self.name_entry.focus_set()
   if saved_name and saved_password:
    self.auth_msg.config(text="Login salvo neste PC. Entrando automaticamente...",fg="#9ef2b0")
    self.root.after(900,lambda:self.login_account(False))
  elif screen=="lobby":
   p=self.default_profile()
   # Lobby renovado: grafite, azul-petroleo e verde-lima
   c.create_rectangle(0,78,W,H,fill="#10191d",outline="")
   for yy in range(90,650,48):
    c.create_line(0,yy,W,yy,fill="#1b2a2e",width=1)
   c.create_text(820,85,text="SEASON 01  •  SUPER UPDATE 4.1",anchor="e",font=("Arial",8,"bold"),fill="#7ce7ff")
   c.create_window(940,85,window=self.btn("✉  NOTIFICAÇÕES",self.notifications_dialog),width=168,height=30)
   # Cartao do jogador
   self.panel(22,96,365,220,"#1b292d","#42636a")
   c.create_text(42,119,text="BEM-VINDO DE VOLTA",anchor="w",font=("Arial",9,"bold"),fill="#a8c5c3")
   c.create_text(42,151,text=self.user.upper(),anchor="w",font=("Arial",20,"bold"),fill="#f1f7f4")
   c.create_text(42,178,text=f"ID  {p['id']}   \u2022   N\u00cdVEL {p['level']}",anchor="w",font=("Arial",9,"bold"),fill="#b4d0ce")
   self.lobby_ping=c.create_text(42,202,text="PING: MEDINDO...",anchor="w",font=("Arial",9,"bold"),fill="#b8d96b")
   c.create_window(285,196,window=self.btn("MEU PERFIL",lambda:self.menu("profile")),width=112,height=30)
   # Carteira separada, sem sobrepor nome/ID/ping
   self.panel(22,234,365,316,"#202f32","#78934c")
   c.create_text(43,258,text="SUA CARTEIRA",anchor="w",font=("Arial",9,"bold"),fill="#b6c8b8")
   c.create_text(43,286,text=f"{p['coins']:,}  MOEDAS".replace(",","."),anchor="w",font=("Arial",15,"bold"),fill="#d7f078")
   c.create_text(43,305,text=f"{p['rubies']}  RUBIS",anchor="w",font=("Arial",10,"bold"),fill="#e6a5a0")
   c.create_window(310,282,window=self.btn("+",lambda:self.unavailable("Compra de rubis")),width=35,height=29)
   # Passe de temporada
   self.panel(385,96,978,220,"#1b292d","#42636a")
   c.create_text(410,122,text="PASSE DA TEMPORADA 01",anchor="w",font=("Arial",15,"bold"),fill="#f1f7f4")
   c.create_text(410,153,text=f"N\u00cdVEL {p['level']}   \u2022   {p['xp']} XP",anchor="w",font=("Arial",10,"bold"),fill="#b8d96b")
   c.create_rectangle(410,174,950,190,fill="#293b3b",outline="#526b60")
   c.create_rectangle(412,176,412+min(536,max(0,p["xp"]%3000)/3000*536),188,fill="#b8d96b",outline="")
   c.create_text(410,205,text="JOGUE PARTIDAS E DESBLOQUEIE RECOMPENSAS",anchor="w",font=("Arial",8,"bold"),fill="#a8c5c3")
   # Resumo de carreira
   self.panel(385,234,978,316,"#202f32","#42636a")
   c.create_text(410,258,text="RESUMO DA CARREIRA",anchor="w",font=("Arial",10,"bold"),fill="#b8d96b")
   c.create_text(410,287,text=f"{p['goals']} GOLS     {p['assists']} ASSIST.     {p['saves']} DEFESAS     {p['matches']} PARTIDAS     {len(p['badges'])} INS\u00cdGNIAS",anchor="w",font=("Arial",10,"bold"),fill="#e2ece8")
   c.create_text(410,305,text="SEU CLUBE  \u2022  SUA SKIN  \u2022  SUA HIST\u00d3RIA",anchor="w",font=("Arial",8,"bold"),fill="#a8c5c3")
   # Navega\u00e7\u00e3o em cart\u00f5es
   c.create_text(30,350,text="CENTRAL DO JOGADOR",anchor="w",font=("Arial",14,"bold"),fill="#edf5f1")
   buttons=[("\u25b6  JOGAR PARTIDA",self.choose_match),("PERSONALIZAR",lambda:self.menu("customize")),("PASSE DA TEMPORADA",lambda:self.menu("pass")),("ROLETA DA SORTE",lambda:self.menu("roulette")),("LOJA ROTATIVA",self.open_rotating_shop),("INVENTÁRIO",self.open_inventory),("CARD MARKET",self.open_card_shop),("COMEMORA\u00c7\u00d5ES",lambda:self.menu("celebrations")),("MEU PERFIL",lambda:self.menu("profile")),("JOGADORES / AMIGOS",lambda:self.menu("online")),("MINHA RANQUEADA",lambda:self.menu("ranked")),("TOPS GLOBAIS",lambda:self.menu("tops")),("LOJA DE EMOJIS",lambda:self.menu("emojis")),("CHAT DO SQUAD",self.open_squad_chat),("VER ATUALIZAÇÕES",self.open_update_history)]
   for i,(label,fn) in enumerate(buttons):
    col=i%5;row=i//5;x=120+col*190;y=415+row*72
    c.create_window(x,y,window=self.btn(label,fn),width=178,height=46)
   if self.is_owner and self.cloud_token:
    c.create_window(500,620,window=self.btn("OWNER  •  PRESENTEAR JOGADOR",self.owner_gift_dialog),width=300,height=34)
   c.create_window(880,620,window=self.btn("SAIR DA CONTA",self.logout),width=180,height=30)
   self.root.after(250,self.lobby_ping_refresh)
  elif screen=="emojis":
   p=self.default_profile();owned=p.setdefault("owned_emojis",list(self.EMOJI_STARTER));equipped=p.setdefault("equipped_emojis",list(self.EMOJI_STARTER))
   self.panel(28,94,972,612,"#151e36","#566da5")
   c.create_text(58,122,text="EMOJI STORE",anchor="w",font=("Arial",22,"bold"),fill="#f4f7ff")
   c.create_text(60,151,text="30 REAÇÕES • EQUIPAR ATÉ 4 • USE DURANTE O RANQUEADO",anchor="w",font=("Arial",9,"bold"),fill="#8feaff")
   c.create_text(900,130,text=f"{p['coins']:,} MOEDAS".replace(",","."),anchor="e",font=("Arial",11,"bold"),fill="#ffe17b")
   shell=tk.Frame(self.root,bg="#151e36");shell.place(x=48,y=175,width=904,height=385)
   cv=tk.Canvas(shell,bg="#151e36",highlightthickness=0);bar=tk.Scrollbar(shell,orient="vertical",command=cv.yview)
   inner=tk.Frame(cv,bg="#151e36");window=cv.create_window((0,0),window=inner,anchor="nw")
   inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")));cv.bind("<Configure>",lambda e:cv.itemconfigure(window,width=e.width));cv.configure(yscrollcommand=bar.set)
   cv.pack(side="left",fill="both",expand=True);bar.pack(side="right",fill="y")
   inner.grid_columnconfigure(0,weight=1);inner.grid_columnconfigure(1,weight=1);inner.grid_columnconfigure(2,weight=1)
   for i,(key,glyph,label,rarity,price) in enumerate(self.EMOJI_ITEMS):
    card=tk.Frame(inner,bg="#202849",highlightbackground="#4c6096",highlightthickness=1,padx=9,pady=7)
    card.grid(row=i//3,column=i%3,padx=6,pady=6,sticky="nsew")
    tk.Label(card,text=glyph,bg="#354978",fg="white",font=("Segoe UI Emoji",24),width=3).pack(side="left",padx=(0,9))
    info=tk.Frame(card,bg="#202849");info.pack(side="left",fill="both",expand=True)
    tk.Label(info,text=label,bg="#202849",fg="white",font=("Arial",9,"bold")).pack(anchor="w")
    tk.Label(info,text=rarity.upper(),bg="#202849",fg="#f5d47a" if rarity=="Lendário" else "#c49cff" if rarity=="Épico" else "#8feaff",font=("Arial",7,"bold")).pack(anchor="w")
    if key in owned:
     if key in equipped:status="EQUIPADO"
     else:status="DESBLOQUEADO"
     tk.Label(info,text=status,bg="#202849",fg="#9ef2b0",font=("Arial",8,"bold")).pack(anchor="w",pady=2)
     if key not in equipped and len(equipped)<4:
      tk.Button(info,text="EQUIPAR",command=lambda k=key:self.equip_emoji(k),bg="#70dfff",fg="#101426",relief="flat",font=("Arial",8,"bold")).pack(anchor="w")
     elif key in equipped:
      tk.Button(info,text="REMOVER",command=lambda k=key:self.unequip_emoji(k),bg="#425b91",fg="white",relief="flat",font=("Arial",8,"bold")).pack(anchor="w")
    else:
     tk.Button(info,text=f"COMPRAR • {price} 🪙",command=lambda k=key,v=price:self.buy_emoji(k,v),bg="#425b91",fg="white",relief="flat",font=("Arial",8,"bold")).pack(anchor="w",pady=4)
    self._bind_scroll_tree(card,cv)
   equipped_text="  ".join(dict((k,(g+" "+n)) for k,g,n,_,_ in self.EMOJI_ITEMS).get(k,k) for k in equipped)
   c.create_text(500,576,text=f"EQUIPADOS ({len(equipped)}/4): {equipped_text}",font=("Arial",9,"bold"),fill="#9ef2b0")
   c.create_window(500,603,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=210,height=30)
  elif screen=="tops":
   self.panel(35,95,965,615,"#1b2340","#786df0")
   c.create_text(65,125,text="TOPS GLOBAIS",anchor="w",font=("Arial",21,"bold"),fill="#7ce7ff")
   c.create_text(65,151,text="OS MAIORES JOGADORES DA SUPER COPA PIXEL",anchor="w",font=("Arial",9,"bold"),fill="#b8c6e8")
   self.tops_status=c.create_text(500,181,text="Carregando rankings da nuvem...",font=("Arial",9,"bold"),fill="#ffe58a")
   self.tops_panels=[]
   categories=[("goals","ARTILHEIROS","GOLS"),("assists","GARCONS","ASSISTENCIAS"),("saves","MURALHAS","DEFESAS"),("dribbles_done","REIS DO DRIBLE","DRIBLES"),("playtime_seconds","MAIS TEMPO JOGADO","TEMPO"),("wins","MAIS VITORIAS","VITORIAS")]
   for i,(key,title,unit) in enumerate(categories):
    col=i%3;row=i//3;x=55+col*300;y=205+row*185
    self.panel(x,y,x+280,y+165,"#202849","#485b91")
    c.create_text(x+14,y+17,text=title,anchor="w",font=("Arial",10,"bold"),fill="#7ce7ff")
    item=c.create_text(x+14,y+43,text="Aguardando dados...",anchor="nw",justify="left",font=("Arial",9),fill="#edf3ff",width=250)
    self.tops_panels.append((key,unit,item))
   c.create_window(500,585,window=self.btn("ATUALIZAR TOPS",self.load_global_tops),width=190,height=34)
   c.create_window(820,585,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=190,height=34)
   self.load_global_tops()
  elif screen=="online":
   self.panel(45,94,955,612,"#17213b","#5d7bb0")
   c.create_text(78,128,text="CENTRAL SOCIAL",anchor="w",font=("Arial",21,"bold"),fill="#f2f6ff")
   c.create_text(78,157,text="JOGADORES  •  AMIGOS  •  SQUADS  •  CONVITES",anchor="w",font=("Arial",9,"bold"),fill="#8feaff")
   self.online_status=c.create_text(500,205,text="Conectando à comunidade...",font=("Arial",10,"bold"),fill="#dce7ff",width=820)
   self.online_rank=c.create_text(500,245,text="PATENTE: --",font=("Arial",15,"bold"),fill="#ffe17b")
   self.online_squad=c.create_text(500,292,text="SEU SQUAD: carregando...",font=("Arial",10,"bold"),fill="#a7f2bd",width=850)
   cards=[
    ("＋ CRIAR SQUAD",self.squad_create_dialog,165,370),
    ("⌕ BUSCAR SQUAD",self.squad_search_dialog,385,370),
    ("CONVIDAR JOGADOR",self.squad_invite_dialog,605,370),
    ("CONVITES RECEBIDOS",self.squad_accept_dialog,825,370),
    ("PEDIDOS DO SQUAD",self.squad_requests_dialog,165,445),
    ("PEDIDOS DE AMIZADE",self.friend_accept_dialog,385,445),
    ("BUSCAR PERFIL",self.players_search_dialog,605,445),
    ("SAIR DO SQUAD",self.leave_squad,825,445)]
   for label,fn,x,y in cards:c.create_window(x,y,window=self.btn(label,fn),width=190,height=44)
   c.create_window(180,515,window=self.btn("MEUS AMIGOS",self.friends_list_dialog),width=190,height=38)
   c.create_window(500,515,window=self.btn("ATUALIZAR CENTRAL",self.online_refresh),width=220,height=38)
   c.create_window(820,515,window=self.btn("🏆 MINHA RANQUEADA",lambda:self.menu("ranked")),width=190,height=38)
   c.create_window(500,580,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=210,height=34)
   self.online_refresh()
  elif screen=="ranked":
   self.panel(90,105,910,585,"#1b2340","#786df0")
   c.create_text(500,155,text="SUA RANQUEADA",font=("Arial",22,"bold"),fill="#edf3ff")
   self.rank_label_text=c.create_text(500,235,text="BRONZE I • 0 PONTOS",font=("Arial",26,"bold"),fill="#d9b06b")
   self.draw_badge(500,330,"BRZ",False)
   c.create_text(500,390,text="RANQUEADA 1V1 • 2 JOGADORES • SEM BOTS",font=("Arial",11,"bold"),fill="#b8c6e8")
   self.online_status=c.create_text(500,430,text="Entre na fila para encontrar um adversario real.",font=("Arial",9,"bold"),fill="#7ce7ff",width=700)
   c.create_window(500,475,window=self.btn("🏆 BUSCAR RANQUEADA",self.ranked_queue),width=260,height=44)
   c.create_window(500,520,window=self.btn("← VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=36)
   if self.cloud_token:
    self.cloud_async("GET","/me",callback=lambda data,err:self.c.itemconfigure(self.rank_label_text,text=(self.rank_label(data.get("rank",{})).upper()+f" • {data.get('rank',{}).get('points',0)} PONTOS") if not err else "SEM CONEXÃO"))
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
   hair_menu=tk.OptionMenu(self.root,self.hair_var,*list(dict.fromkeys(list(self.HAIRS)+list(p.get("owned_hairs",[])))),command=lambda v:self.set_cosmetic("hair",v))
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
   icon=self.accessory_image(selected,"icon")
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
     icon=self.accessory_image(item,"icon")
     if icon:
      small=icon.subsample(3,3);self.pass_icon_refs.append(small);c.create_image(x,y,image=small)
     else:c.create_text(x,y,text="★",font=("Arial",18,"bold"),fill="#ffe17b")
     c.create_text(x,y+29,text=f"{i+1:02d}",font=("Arial",8,"bold"),fill="#ffffff")
     c.create_text(x,y+40,text="✓" if claimed else (f"{(i+1)*100} XP" if not available else "LIBERADO"),font=("Arial",7,"bold"),fill="#a7f19a" if claimed else ("#ffe17b" if available else "#aebcdd"))
    c.create_text(500,555,text=("PRÓXIMA RECOMPENSA: NÍVEL "+str(next_tier)) if next_tier else "Jogue partidas e ganhe XP para avançar na trilha",font=("Arial",9,"bold"),fill="#ffdb8b")
    c.create_window(500,585,window=self.btn("RESGATAR PRÓXIMA RECOMPENSA",self.claim_pass),width=300,height=34)
    c.create_window(880,585,window=self.btn("VOLTAR",lambda:self.menu("lobby")),width=120,height=34)
  elif screen=="shop":
   self.open_rotating_shop()
  elif screen=="celebrations":
   self.render_scroll_store("celebrations")
  elif screen=="roulette":
   p=self.default_profile();self.panel(110,105,890,600,"#1b2340","#786df0")
   c.create_text(500,145,text="🎰 ROLETA DA SORTE",font=("Arial",22,"bold"),fill="#edf3ff")
   c.create_text(500,185,text="Gire e tente ganhar acessórios raros, épicos e lendários!",font=("Arial",11),fill="#b8c6e8")
   c.create_text(500,265,text="✦  •  ✦",font=("Arial",58,"bold"),fill="#f5df7a")
   self.roulette_result=c.create_text(500,350,text="Sua próxima recompensa pode ser lendária...",font=("Arial",13,"bold"),fill="#7ce7ff")
   c.create_text(500,405,text=f"Saldo: {p['coins']} moedas  |  {p['rubies']} rubis",font=("Arial",11,"bold"),fill="white")
   c.create_window(390,470,window=self.btn("GIRAR • 250 MOEDAS",lambda:self.spin_roulette("coins")),width=220,height=42)
   c.create_window(620,470,window=self.btn("GIRAR • 1 RUBI",lambda:self.spin_roulette("rubies")),width=190,height=42)
   c.create_window(500,550,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=36)
  elif screen=="profile":
   self.render_profile()
 def profile_image_data(self,key):
  raw=self.default_profile().get(key,"")
  if not raw:return None
  try:
   data=base64.b64decode(raw.split(",",1)[-1])
   im=Image.open(io.BytesIO(data)).convert("RGB")
   target=(92,92) if key=="avatar" else (890,118)
   im=ImageOps.fit(im,target,method=Image.Resampling.LANCZOS,centering=(.5,.5))
   return ImageTk.PhotoImage(im)
  except Exception:return None
 def choose_profile_image(self,key):
  path=filedialog.askopenfilename(parent=self.root,title="Escolher imagem",filetypes=[("Imagens","*.png *.jpg *.jpeg *.webp *.bmp")])
  if not path:return
  try:
   with Image.open(path) as opened:
    source=ImageOps.exif_transpose(opened).convert("RGB")
   source.thumbnail((2400,2400),Image.Resampling.LANCZOS)
   target=(512,512) if key=="avatar" else (1600,212)
   final=ImageOps.fit(source,target,method=Image.Resampling.LANCZOS,centering=(.5,.5))
   out=io.BytesIO();quality=82
   final.save(out,format="JPEG",quality=quality,optimize=True,progressive=True)
   while out.tell()>260000 and quality>62:
    quality-=5;out=io.BytesIO()
    final.save(out,format="JPEG",quality=quality,optimize=True,progressive=True)
   self.default_profile()[key]="data:image/jpeg;base64,"+base64.b64encode(out.getvalue()).decode("ascii")
   self.save();self.menu("profile")
   messagebox.showinfo("Imagem atualizada","Imagem recortada e encaixada automaticamente.",parent=self.root)
  except Exception as e:
   messagebox.showerror("Imagem","Nao foi possivel processar essa imagem: "+str(e)[:120],parent=self.root)
 def edit_profile(self):
  p=self.default_profile()
  bio=simpledialog.askstring("Sua bio","Escreva uma bio (até 180 caracteres):",initialvalue=p.get("bio",""),parent=self.root)
  if bio is None:return
  p["bio"]=bio.strip()[:180]
  self.save();self.menu("profile")
 def render_profile(self,remote=None):
  c=self.c;p=self.default_profile() if remote is None else (remote.get("profile") or {})
  username=self.user if remote is None else remote.get("username","Jogador")
  pid=p.get("id",remote.get("player_id","--") if remote else "--")
  self.panel(35,88,965,615,"#151d36","#ff79c6")
  banner=None
  if remote is None:banner=self.profile_image_data("banner")
  else:
   try:
    raw=p.get("banner","")
    if raw:banner=ImageTk.PhotoImage(ImageOps.fit(Image.open(io.BytesIO(base64.b64decode(raw.split(",",1)[-1]))).convert("RGB"),(890,118),method=Image.Resampling.LANCZOS))
   except Exception:banner=None
  if banner:
   self.profile_banner_ref=banner;c.create_image(500,157,image=banner)
  else:
   c.create_rectangle(55,105,945,210,fill="#28366b",outline="#7ce7ff",width=2)
   for i,col in enumerate(["#ff70d6","#7ce7ff","#ffe17b","#9eff9a"]):
    c.create_oval(90+i*205,125,155+i*205,190,fill=col,outline="")
   c.create_text(500,157,text="SUPER COPA PIXEL  •  PLAYER CARD",font=("Arial",17,"bold"),fill="#ffffff")
  avatar=None
  if remote is None:avatar=self.profile_image_data("avatar")
  else:
   try:
    raw=p.get("avatar","")
    if raw:avatar=ImageTk.PhotoImage(ImageOps.fit(Image.open(io.BytesIO(base64.b64decode(raw.split(",",1)[-1]))).convert("RGB"),(92,92),method=Image.Resampling.LANCZOS))
   except Exception:avatar=None
  if avatar:
   self.profile_avatar_ref=avatar;c.create_image(112,235,image=avatar)
  else:
   c.create_oval(65,188,159,282,fill="#354a7b",outline="#7ce7ff",width=4)
   c.create_text(112,235,text=username[:1].upper(),font=("Arial",30,"bold"),fill="#ffffff")
  c.create_text(180,225,text=username.upper(),anchor="w",font=("Arial",21,"bold"),fill="#ffffff")
  c.create_text(180,253,text=f"ID EXCLUSIVO: {pid}   •   NÍVEL {p.get('level',1)}   •   {p.get('xp',0)} XP",anchor="w",font=("Arial",10,"bold"),fill="#7ce7ff")
  bio=p.get("bio","Ainda não escreveu uma bio.")
  c.create_text(180,279,text=bio,anchor="w",font=("Arial",10),fill="#e2d8ff",width=720)
  if remote is None:
   try:self.draw_avatar(820,260,p,0)
   except Exception:pass
  else:
   c.create_text(820,248,text="SKIN DO JOGADOR",font=("Arial",9,"bold"),fill="#ffe17b")
  stats=[(p.get("goals",0),"GOLS"),(p.get("assists",0),"ASSIST."),(p.get("saves",0),"DEFESAS"),(p.get("matches",0),"JOGOS"),(p.get("wins",0),"VITÓRIAS"),(remote.get("likes",0) if remote else "★","CURTIDAS")]
  for i,(v,label) in enumerate(stats):
   x=115+i*150;c.create_rectangle(x-48,315,x+48,371,fill="#252e50",outline=["#ff79c6","#7ce7ff","#ffe17b","#9eff9a","#b99aff","#ff9bb6"][i],width=2)
   c.create_text(x,335,text=str(v),font=("Arial",15,"bold"),fill="#ffffff")
   c.create_text(x,356,text=label,font=("Arial",7,"bold"),fill="#b9c9e8")
  c.create_text(80,410,text="SKIN EQUIPADA",anchor="w",font=("Arial",11,"bold"),fill="#ffdf79")
  c.create_text(80,438,text=f"Cabelo: {p.get('hair','Curto Preto')}   •   Camisa: {p.get('shirt','Padrão')}   •   Acessório: {p.get('accessory','Sem acessório')}",anchor="w",font=("Arial",9),fill="#e4ebff")
  c.create_text(80,470,text="GALERIA DE INS\u00cdGNIAS",anchor="w",font=("Arial",10,"bold"),fill="#7ce7ff")
  badge_codes=[b for b in p.get("badges",[]) if b in self.BADGE_INFO]
  if badge_codes:
   for i,code in enumerate(badge_codes[:50]):
    col=i%20;row=i//20
    self.draw_badge(92+col*40,505+row*26,code,True)
   c.create_text(930,505,text=f"{len(badge_codes)} / {len(self.BADGE_INFO)}",anchor="e",font=("Arial",8,"bold"),fill="#c4d2ef")
  else:
   c.create_text(80,505,text="Continue jogando para desbloquear conquistas",anchor="w",font=("Arial",8),fill="#c4d2ef")
  if remote is None:
   c.create_window(185,580,window=self.btn("✎ EDITAR BIO",self.edit_profile),width=145,height=34)
   c.create_window(365,580,window=self.btn("FOTO DE PERFIL",lambda:self.choose_profile_image("avatar")),width=155,height=34)
   c.create_window(545,580,window=self.btn("TROCAR BANNER",lambda:self.choose_profile_image("banner")),width=155,height=34)
   c.create_window(790,580,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=190,height=34)
  else:
   c.create_window(340,580,window=self.btn("＋ ADICIONAR AMIGO",lambda:self.add_friend_from_profile(username)),width=210,height=34)
   c.create_window(700,580,window=self.btn("VOLTAR",lambda:self.menu("online")),width=160,height=34)

 def add_friend_from_profile(self,name):
  def done(result,error):
   if error:messagebox.showerror("Amizade",str(error),parent=self.root);return
   if result.get("already_friends"):messagebox.showinfo("Amizade",name+" já está na sua lista de amigos.",parent=self.root)
   elif result.get("already_pending"):messagebox.showinfo("Amizade","Você já enviou um pedido para "+name+".",parent=self.root)
   elif result.get("accepted"):messagebox.showinfo("Amizade","Pedido recíproco! Você e "+name+" agora são amigos.",parent=self.root)
   else:messagebox.showinfo("Amizade","Pedido enviado para "+name+"!",parent=self.root)
  self.cloud_async("POST","/friends/add",{"username":name},callback=done)
 def lobby_ping_refresh(self):
  if getattr(self,"screen","")!="lobby" or not self.cloud_url:return
  def worker():
   try:
    host=urllib.parse.urlparse(self.cloud_url).hostname
    if not host:raise RuntimeError("URL inválida")
    started=time.perf_counter()
    with socket.create_connection((host,443),timeout=5):pass
    ms=(time.perf_counter()-started)*1000
    label=f"PING REDE: {ms:.0f} ms"
    color="#9eff9a" if ms<100 else "#ffe17b" if ms<220 else "#ff9b83"
   except Exception:
    ms=None;label="SERVIDOR: SEM RESPOSTA";color="#ff9b83"
   def done():
    if getattr(self,"screen","")=="lobby" and hasattr(self,"lobby_ping"):
     self.ping_ms=ms;self.c.itemconfigure(self.lobby_ping,text=label,fill=color)
     self.root.after(10000,self.lobby_ping_refresh)
   try:self.root.after(0,done)
   except Exception:pass
  threading.Thread(target=worker,daemon=True,name="LobbyPing").start()
 def update_team_badges(self):
  if not hasattr(self,"blue_badge"):return
  self.c.itemconfigure(self.blue_badge,image=self.team_imgs.get(self.blue.get(),""))
  self.c.itemconfigure(self.red_badge,image=self.team_imgs.get(self.red.get(),""))
 def save_settings(self):
  self.settings["keybinds"]=dict(self.keybinds)
  try:self.settings_path.write_text(json.dumps(self.settings,ensure_ascii=False,indent=2),encoding="utf8")
  except Exception as e:print("Settings save:",e)
 def init_controller(self):
  self.xinput=None;self.pad_actions=set();self.pad_buttons=0;self.pad_move=(0.0,0.0);self.pad_sprint_toggle=False;self.pad_name="Nenhum controle conectado"
  class Gamepad(ctypes.Structure):
   _fields_=[("buttons",ctypes.c_ushort),("left_trigger",ctypes.c_ubyte),("right_trigger",ctypes.c_ubyte),("lx",ctypes.c_short),("ly",ctypes.c_short),("rx",ctypes.c_short),("ry",ctypes.c_short)]
  class State(ctypes.Structure):
   _fields_=[("packet",ctypes.c_ulong),("gamepad",Gamepad)]
  self._XState=State
  for dll in ("xinput1_4.dll","xinput1_3.dll","xinput9_1_0.dll"):
   try:
    lib=ctypes.WinDLL(dll);fn=lib.XInputGetState;fn.argtypes=[ctypes.c_uint,ctypes.POINTER(State)];fn.restype=ctypes.c_uint
    self.xinput=fn;break
   except Exception:pass
 def controller_poll(self):
  if not self.xinput:return
  state=self._XState()
  if self.xinput(0,ctypes.byref(state))!=0:
   self.pad_actions.clear();self.pad_buttons=0;self.pad_move=(0.0,0.0);self.pad_sprint_toggle=False;self.pad_name="Nenhum controle conectado";return
  g=state.gamepad;b=int(g.buttons);old=self.pad_buttons;self.pad_buttons=b
  pressed=lambda mask: bool(b&mask) and not bool(old&mask)
  released=lambda mask: bool(old&mask) and not bool(b&mask)
  self.pad_name="Controle conectado (XInput)"
  # Deadzone radial: preserva a direcao diagonal e a intensidade real do analógico.
  raw_x=max(-1.,min(1.,g.lx/32767.));raw_y=max(-1.,min(1.,-g.ly/32767.))
  magnitude=min(1.,math.hypot(raw_x,raw_y));deadzone=.16
  if magnitude<=deadzone:mx=my=0.
  else:
   scaled=((magnitude-deadzone)/(1.-deadzone))**1.12
   mx=raw_x/magnitude*scaled;my=raw_y/magnitude*scaled
  # D-pad complementa o analógico sem roubar a movimentacao gradual.
  if b&0x0004:mx=-1.
  elif b&0x0008:mx=1.
  if b&0x0001:my=-1.
  elif b&0x0002:my=1.
  self.pad_move=(mx,my)
  if pressed(0x0040):self.pad_sprint_toggle=not getattr(self,"pad_sprint_toggle",False)
  self.pad_actions={"sprint"} if self.pad_sprint_toggle else set()  # L3 alterna corrida a cada clique
  # Analógico direito mira com zona morta independente.
  rx=g.rx/32767.;ry=-g.ry/32767.;rmag=math.hypot(rx,ry)
  if rmag>.18:
   scale=min(1.,(rmag-.18)/.82);rx=rx/rmag*scale;ry=ry/rmag*scale
   self.mouse=(max(0,min(W,int(500+rx*470))),max(0,min(H,int(325-ry*285))))
  rt_pressed=g.right_trigger>40 and not getattr(self,"pad_rt_pressed",False)
  self.pad_rt_pressed=g.right_trigger>40
  # X: chutar (segurar carrega, soltar finaliza).
  if pressed(0x4000) and self.running and not self.paused:
   self.charging=True;self.charge=0.
  if released(0x4000) and self.running and self.charging and not self.paused:
   self.charging=False
   self.shoot()
  # A passe; Y drible; B troca jogador.
  if pressed(0x1000) and self.running and not self.paused:self.passing(None)
  if pressed(0x8000) and self.running and not self.paused:
   self.goalkeeper_action("rush") if self.is_goalkeeper else self.dribble()
  if pressed(0x2000) and self.running:self.switch()
  # RT carrinho/defesa, LB pede a bola, RB comemora.
  if rt_pressed and self.running and not self.paused:
   self.goalkeeper_action("dive") if self.is_goalkeeper else self.tackle()
  if pressed(0x0100) and self.running and not self.paused:self.request_ball()
  if pressed(0x0200) and self.running and not self.paused:
   if self.goal_t>0:self.celebration_name=self.default_profile().get("celebration","Classica");self.celebration_t=10.
   else:self.emote_t=.85
  if pressed(0x0010) and self.running and not getattr(self,"ranked_game",False):
   self.paused=not self.paused;self.last=time.perf_counter()
 def movement_vector(self):
  # Teclado continua funcionando; o gamepad entrega movimento analógico 0..100%.
  x=(int(self.key_down("right"))-int(self.key_down("left")))
  y=(int(self.key_down("down"))-int(self.key_down("up")))
  if x or y:
   n=math.hypot(x,y);return x/n,y/n,1.0
  x,y=getattr(self,"pad_move",(0.,0.));return x,y,min(1.,math.hypot(x,y))
 def key_down(self,action):
  key=self.keybinds.get(action,{"up":"w","down":"s","left":"a","right":"d"}.get(action,action))
  if action=="sprint":return bool(getattr(self,"sprint_toggle",False)) or "sprint" in self.pad_actions
  return key in self.keys or action in self.pad_actions
 def start_music(self):
  if not winsound or not self.settings.get("music_enabled",True) or not self.music_path.exists():return
  try:
   volume=max(0,min(100,int(self.settings.get("music_volume",45))))
   with wave.open(str(self.music_path),"rb") as src:
    params=src.getparams();samples=array.array("h");samples.frombytes(src.readframes(src.getnframes()))
   samples=array.array("h",(max(-32768,min(32767,int(v*volume/100))) for v in samples))
   volume_path=Path.home()/"supercopa_pixel_music_volume.wav"
   with wave.open(str(volume_path),"wb") as out:
    out.setparams(params);out.writeframes(samples.tobytes())
   winsound.PlaySound(str(volume_path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_LOOP)
   self.music_playing=True
  except Exception as e:print("Music:",e)
 def stop_music(self):
  if winsound:
   try:winsound.PlaySound(None,0)
   except Exception:pass
  self.music_playing=False
 def shutdown(self):
  self.stop_music()
  rpc=getattr(self,"discord_presence",None)
  if rpc:
   try:rpc.close()
   except Exception:pass
 def apply_audio(self):
  if self.settings.get("music_enabled",True):self.start_music()
  else:self.stop_music()
 def spawn_particles(self,x,y,count=48):
  if not self.settings.get("particles",True) or self.settings.get("reduce_motion",False):return
  # Evita picos: gols antigos pediam até 500 partículas de uma só vez.
  quality=str(self.settings.get("graphics_quality","Alta")).lower()
  limits={"baixa":12,"media":24,"alta":42,"maxima":60}
  particle_limit=limits.get(quality,42)
  count=max(0,min(particle_limit,int(count)))
  colors=["#7ce7ff","#fff49a","#ff70d6","#9eff9a","#ffffff","#ff9c65"]
  for _ in range(count):
   a=random.random()*math.tau;speed=random.uniform(45,260);life=random.uniform(.45,1.35)
   self.particles.append([x,y,math.cos(a)*speed,math.sin(a)*speed,life,life,random.choice(colors),random.randint(2,5)])
  self.particles=self.particles[-particle_limit:]
 def update_particles(self,dt):
  alive=[]
  for q in self.particles:
   q[0]+=q[2]*dt;q[1]+=q[3]*dt;q[3]+=115*dt;q[4]-=dt
   if q[4]>0:alive.append(q)
  self.particles=alive
 def draw_particles(self):
  if not self.settings.get("particles",True):return
  for x,y,vx,vy,life,total,color,size in self.particles:
   r=max(1,size*life/total)
   self.c.create_oval(x-r,y-r,x+r,y+r,fill=color,outline="")
 def check_cloud_health(self):
  # A API gratuita do Render pode levar alguns segundos para acordar.
  # Não marcar como indisponível por uma única tentativa lenta.
  if getattr(self,"cloud_health_check_running",False):return
  self.cloud_health_check_running=True
  def worker():
   msg="● CONECTANDO AO SERVIDOR..."
   color="#f5d778"
   ok=False
   for attempt in range(2):
    try:
     separator="&" if "?" in self.cloud_url else "?"
     req=urllib.request.Request(self.cloud_url+"/health"+separator+"check="+str(int(time.time())),headers={"User-Agent":"SupercopaPixel/"+GAME_VERSION,"Cache-Control":"no-cache"})
     with urllib.request.urlopen(req,timeout=18) as r:
      data=json.loads(r.read().decode("utf8"))
      if r.status==200 and data.get("ok") is True:
       ok=True
       break
    except Exception:
     if attempt==0:time.sleep(2)
   if ok:
    msg="● SERVIDOR ONLINE • conexão ativa"
    color="#9ef2b0"
   else:
    msg="● SERVIDOR SEM RESPOSTA • reconectando automaticamente"
    color="#ffb18e"
   def finish():
    self.cloud_health_check_running=False
    self.cloud_health_ok=ok
    if getattr(self,"auth_msg",None) and self.auth_msg.winfo_exists():
     try:self.auth_msg.config(text=msg,fg=color)
     except Exception:pass
    if not ok:
     try:self.root.after(12000,self.check_cloud_health)
     except Exception:pass
   try:self.root.after(0,finish)
   except Exception:self.cloud_health_check_running=False
  threading.Thread(target=worker,daemon=True,name="CloudHealthCheck").start()
 def open_settings(self):
  win=tk.Toplevel(self.root);win.title("Supercopa Pixel - Configurações")
  sw=max(700,self.root.winfo_screenwidth()-100);sh=max(560,self.root.winfo_screenheight()-100)
  win.geometry(f"{min(850,sw)}x{min(720,sh)}");win.minsize(min(700,sw),min(540,sh));win.configure(bg="#101426");win.transient(self.root);win.lift()
  head=tk.Frame(win,bg="#202849");head.pack(fill="x")
  tk.Label(head,text="CENTRAL DE CONFIGURAÇÕES",bg="#202849",fg="#7ce7ff",font=("Arial",17,"bold")).pack(side="left",padx=18,pady=15)
  tk.Label(head,text="Ajuste o jogo do seu jeito",bg="#202849",fg="#c2cdeb",font=("Arial",9)).pack(side="right",padx=18)
  style=ttk.Style(win);style.theme_use("clam");style.configure("TNotebook",background="#101426",borderwidth=0);style.configure("TNotebook.Tab",background="#252e50",foreground="#eaf1ff",padding=(12,9),font=("Arial",9,"bold"));style.map("TNotebook.Tab",background=[("selected","#6258bd")],foreground=[("selected","white")])
  book=ttk.Notebook(win);book.pack(fill="both",expand=True,padx=14,pady=(12,96))
  pages={}
  for key,title in [("interface","Interface"),("audio","Música"),("graphics","Gráficos"),("vision","Visão"),("controls","Controles"),("updates","Atualizações"),("online","Online"),("access","Acessibilidade")]:
   f=tk.Frame(book,bg="#171f38");book.add(f,text=title);pages[key]=f
  def section(f,title,desc):
   tk.Label(f,text=title,bg="#171f38",fg="#7ce7ff",font=("Arial",14,"bold")).pack(anchor="w",padx=22,pady=(16,3))
   tk.Label(f,text=desc,bg="#171f38",fg="#b8c6e8",font=("Arial",9),wraplength=680,justify="left").pack(anchor="w",padx=22,pady=(0,10))
  def choice(f,label,key,values):
   row=tk.Frame(f,bg="#171f38");row.pack(fill="x",padx=24,pady=6)
   tk.Label(row,text=label,bg="#171f38",fg="white",font=("Arial",10,"bold")).pack(side="left")
   v=tk.StringVar(value=str(self.settings.get(key,values[0])))
   ttk.Combobox(row,textvariable=v,values=values,state="readonly",width=20).pack(side="right")
   v.trace_add("write",lambda *_ ,k=key,var=v:self.settings.__setitem__(k,var.get()))
   return v
  def check(f,label,key):
   v=tk.BooleanVar(value=bool(self.settings.get(key,False)))
   tk.Checkbutton(f,text=label,variable=v,command=lambda k=key,var=v:self.settings.__setitem__(k,var.get()),bg="#171f38",fg="white",selectcolor="#252e50",activebackground="#171f38",activeforeground="#7ce7ff",font=("Arial",10),anchor="w").pack(fill="x",padx=24,pady=5)
   return v
  def slider(f,label,key,lo,hi):
   row=tk.Frame(f,bg="#171f38");row.pack(fill="x",padx=24,pady=5)
   tk.Label(row,text=label,bg="#171f38",fg="white",font=("Arial",10,"bold")).pack(anchor="w")
   v=tk.IntVar(value=int(self.settings.get(key,lo)))
   tk.Scale(row,from_=lo,to=hi,orient="horizontal",variable=v,bg="#171f38",fg="white",troughcolor="#35436d",highlightthickness=0,command=lambda x,k=key,var=v:self.settings.__setitem__(k,int(float(x)))).pack(fill="x")
   return v
  section(pages["interface"],"Interface da partida","Indicadores que aparecem durante o jogo.")
  check(pages["interface"],"Mostrar FPS durante a partida","show_fps")
  tk.Label(pages["interface"],text="O indicador de FPS aparece no placar da partida e na ranqueada.",bg="#171f38",fg="#b8c6e8",font=("Arial",9),wraplength=680,justify="left").pack(anchor="w",padx=24,pady=6)
  section(pages["audio"],"Trilha sonora original","Musica chiptune criada para o Supercopa Pixel, sem samples ou melodias comerciais.")
  check(pages["audio"],"Tocar musica de fundo","music_enabled")
  slider(pages["audio"],"Volume da musica (%)","music_volume",0,100)
  def test_music():
   self.apply_audio()
   audio_msg.config(text="Trilha original tocando." if self.music_playing else "Musica pausada ou indisponivel.")
  tk.Button(pages["audio"],text="TESTAR / APLICAR AUDIO",command=test_music,bg="#7ce7ff",fg="#101426",relief="flat",font=("Arial",10,"bold"),padx=12,pady=8).pack(anchor="w",padx=24,pady=10)
  audio_msg=tk.Label(pages["audio"],text="Arquivo: supercopa_original.wav",bg="#171f38",fg="#c2cdeb");audio_msg.pack(anchor="w",padx=24)
  section(pages["graphics"],"Desempenho e efeitos","Particulas, qualidade e limite de quadros.")
  choice(pages["graphics"],"Qualidade grafica","graphics_quality",["Baixa","Media","Alta","Maxima"])
  choice(pages["graphics"],"Limite de FPS","target_fps",["30","60","90","120","144","165","240","Ilimitado"])
  check(pages["graphics"],"Particulas e efeitos visuais","particles")
  tk.Label(pages["graphics"],text="Ilimitado usa o máximo que o PC conseguir renderizar. O limite escolhido é aplicado no próximo frame.",bg="#171f38",fg="#b8c6e8",font=("Arial",9),wraplength=680,justify="left").pack(anchor="w",padx=24,pady=6)
  section(pages["vision"],"Tela","Escolha como a janela do jogo será exibida.")
  choice(pages["vision"],"Modo de tela","display_mode",["Janela","Maximizada","Tela cheia"])
  section(pages["controls"],"Editor de controles","Teclado configuravel + controle USB/Bluetooth compativel com XInput.")
  pad_info=tk.Label(pages["controls"],text="CONTROLE: analógico esquerdo move suavemente | clique no analógico esquerdo (L3) corre | X chuta (segure para carregar) | A passe | Y drible | B troca jogador | RT carrinho/defesa | LB pede bola | RB comemora | START pausa | analógico direito mira",bg="#202b49",fg="#b8eaff",font=("Arial",9,"bold"),wraplength=720,justify="left",padx=10,pady=8)
  pad_info.pack(fill="x",padx=22,pady=(5,8))
  names=[("up","Mover para cima"),("down","Mover para baixo"),("left","Mover para esquerda"),("right","Mover para direita"),("shoot","Chutar"),("pass","Passe"),("tackle","Carrinho / defesa"),("dribble","Drible / goleiro sair"),("celebrate","Comemorar"),("request","Pedir a bola"),("switch","Trocar jogador"),("sprint","Corrida")]
  bind_labels={}
  def capture(action,button):
   button.config(text="Pressione uma tecla...")
   def got(event):
    key=event.keysym.lower()
    if key in ("escape","tab","return"):
     button.config(text="Alterar");win.unbind("<KeyPress>");return "break"
    self.keybinds[action]=key;bind_labels[action].config(text=key.upper())
    button.config(text="Alterar")
    win.unbind("<KeyPress>")
    return "break"
   win.bind("<KeyPress>",got);win.focus_force()
  bind_buttons={}
  for action,label in names:
   row=tk.Frame(pages["controls"],bg="#171f38");row.pack(fill="x",padx=22,pady=3)
   tk.Label(row,text=label,bg="#171f38",fg="white",font=("Arial",9,"bold")).pack(side="left")
   bind_labels[action]=tk.Label(row,text=self.keybinds.get(action,"?").upper(),bg="#252e50",fg="#7ce7ff",width=10);bind_labels[action].pack(side="right",padx=8)
   b=tk.Button(row,text="Alterar",command=lambda a=action: capture(a,bind_buttons[a]),bg="#35436d",fg="white",relief="flat",width=12)
   b.pack(side="right");bind_buttons[action]=b
  section(pages["updates"],"Histórico oficial de atualizações","Todas as mudanças registradas no projeto, desde o primeiro commit.")
  version_card=tk.Frame(pages["updates"],bg="#202b49",highlightbackground="#70dfff",highlightthickness=1)
  version_card.pack(fill="x",padx=22,pady=8)
  tk.Label(version_card,text="SUPER UPDATE 4.0  •  VERSÃO "+GAME_VERSION,bg="#202b49",fg="#7ce7ff",font=("Arial",15,"bold")).pack(anchor="w",padx=14,pady=(10,3))
  tk.Label(version_card,text="Gramado texturizado • sombras dinâmicas • rastro de bola • lobby com identificação da temporada",bg="#202b49",fg="#e8efff",font=("Arial",9),wraplength=650,justify="left").pack(anchor="w",padx=14,pady=(0,10))
  tk.Label(pages["updates"],text=f"{len(UPDATE_HISTORY)} registros anteriores + esta versão",bg="#171f38",fg="#b8c6e8",font=("Arial",9,"bold")).pack(anchor="w",padx=24,pady=5)
  tk.Button(pages["updates"],text="ABRIR HISTÓRICO COMPLETO",command=self.open_update_history,bg="#7ce7ff",fg="#101426",relief="flat",font=("Arial",10,"bold"),padx=14,pady=9).pack(anchor="w",padx=24,pady=8)
  update_status=tk.Label(pages["updates"],text="Servidor: pronto para verificar.",bg="#171f38",fg="#c2cdeb",font=("Arial",9));update_status.pack(anchor="w",padx=24,pady=5)
  def verify():
   update_status.config(text="Verificando servidor...",fg="#ffe58a")
   def task():
    try:
     req=urllib.request.Request(self.cloud_url+"/health",headers={"User-Agent":"SupercopaPixel/"+GAME_VERSION})
     with urllib.request.urlopen(req,timeout=20) as r:
      data=json.loads(r.read().decode("utf-8"))
      msg="Servidor online e respondendo." if r.status==200 and data.get("ok") else "Servidor respondeu, mas não confirmou saúde."
      color="#9ef2b0" if r.status==200 and data.get("ok") else "#ffcf83"
    except Exception as e:msg="Falha na conexão: "+str(e)[:100];color="#ffb18e"
    try:win.after(0,lambda:update_status.config(text=msg,fg=color))
    except Exception:pass
   threading.Thread(target=task,daemon=True).start()
  tk.Button(pages["updates"],text="TESTAR CONEXÃO DO SERVIDOR",command=verify,bg="#35436d",fg="white",relief="flat",padx=12,pady=8).pack(anchor="w",padx=24,pady=5)
  section(pages["online"],"Conexao automatica","O jogo conecta ao servidor oficial ao iniciar.")
  tk.Label(pages["online"],text=self.cloud_url,bg="#252e50",fg="#9ef2b0",font=("Consolas",10),padx=10,pady=10).pack(fill="x",padx=24,pady=8)
  section(pages["access"],"Acessibilidade","Reduza os efeitos visuais animados para uma experiência mais confortável.")
  check(pages["access"],"Reduzir animações e partículas","reduce_motion")
  footer=tk.Frame(win,bg="#101a32",highlightbackground="#526b9e",highlightthickness=1)
  footer.place(relx=0,rely=1.0,anchor="sw",relwidth=1.0,height=82)
  save_status=tk.Label(footer,text="ALTERAÇÕES PENDENTES — SALVE PARA APLICAR",bg="#101a32",fg="#b8c6e8",font=("Arial",8,"bold"))
  save_status.pack(side="top",pady=(5,2))
  actions=tk.Frame(footer,bg="#101a32");actions.pack(fill="x",padx=14,pady=3)
  tk.Button(actions,text="RESTAURAR AO NORMAL",command=lambda:self.reset_settings(win),bg="#303b5f",fg="white",relief="flat",font=("Arial",9,"bold"),padx=14,pady=9).pack(side="left")
  def save_and_apply():
   self.save_settings();self.apply_settings();self.apply_audio()
   save_status.config(text="✓ CONFIGURAÇÕES SALVAS E APLICADAS",fg="#9ef2b0")
  tk.Button(actions,text="SALVAR E APLICAR",command=save_and_apply,bg="#7ce7ff",fg="#11182d",font=("Arial",10,"bold"),relief="flat",padx=22,pady=9).pack(side="right")
 def reset_settings(self,win=None):
  defaults={"show_fps":True,"music_enabled":True,"music_volume":45,"graphics_quality":"Alta","target_fps":"Ilimitado","particles":True,"reduce_motion":False,"display_mode":"Janela"}
  self.settings.update(defaults)
  self.keybinds={"up":"w","down":"s","left":"a","right":"d","shoot":"f","pass":"v","tackle":"e","dribble":"q","celebrate":"x","request":"c","switch":"tab","sprint":"shift_l"}
  self.save_settings();self.apply_settings();self.apply_audio()
  if win is not None:
   try:win.destroy()
   except Exception:pass
   self.open_settings()
 def open_update_history(self):
  win=tk.Toplevel(self.root);win.title("Supercopa Pixel • Histórico de atualizações");win.geometry("780x650");win.minsize(650,500);win.configure(bg="#101426");win.transient(self.root)
  header=tk.Frame(win,bg="#182746",highlightbackground="#70dfff",highlightthickness=1);header.pack(fill="x",padx=14,pady=(14,9))
  tk.Label(header,text="SUPER COPA PIXEL",bg="#182746",fg="#8feaff",font=("Arial",10,"bold")).pack(anchor="w",padx=18,pady=(12,2))
  tk.Label(header,text="HISTÓRICO DE UPDATES",bg="#182746",fg="white",font=("Arial",21,"bold")).pack(anchor="w",padx=18)
  tk.Label(header,text=f"VERSÃO ATUAL {GAME_VERSION}   •   {len(UPDATE_HISTORY)+1} REGISTROS   •   DESDE O PRIMEIRO COMMIT",bg="#182746",fg="#b8c6e8",font=("Arial",9,"bold")).pack(anchor="w",padx=18,pady=(4,12))
  shell=tk.Frame(win,bg="#101426");shell.pack(fill="both",expand=True,padx=14,pady=(0,14))
  cv=tk.Canvas(shell,bg="#101426",highlightthickness=0);bar=tk.Scrollbar(shell,orient="vertical",command=cv.yview)
  inner=tk.Frame(cv,bg="#101426");window=cv.create_window((0,0),window=inner,anchor="nw")
  inner.bind("<Configure>",lambda e:cv.configure(scrollregion=cv.bbox("all")))
  cv.bind("<Configure>",lambda e:cv.itemconfigure(window,width=e.width))
  cv.configure(yscrollcommand=bar.set);cv.pack(side="left",fill="both",expand=True);bar.pack(side="right",fill="y")
  current=tk.Frame(inner,bg="#202b49",highlightbackground="#70dfff",highlightthickness=2,padx=14,pady=12)
  current.pack(fill="x",padx=5,pady=(4,10))
  tk.Label(current,text="● VERSÃO ATUAL  •  "+GAME_VERSION,bg="#202b49",fg="#8feaff",font=("Arial",12,"bold")).pack(anchor="w")
  tk.Label(current,text="SUPER UPDATE 4.0: gramado com textura leve, sombras dinâmicas, lobby atualizado e melhorias de estabilidade mantendo os recursos sociais e a jogabilidade.",bg="#202b49",fg="#f0f4ff",font=("Arial",10),wraplength=650,justify="left").pack(anchor="w",pady=(6,0))
  for index,(commit,date,title) in enumerate(reversed(UPDATE_HISTORY)):
   card=tk.Frame(inner,bg="#18213a",highlightbackground="#354b79",highlightthickness=1,padx=12,pady=9)
   card.pack(fill="x",padx=5,pady=4)
   top=tk.Frame(card,bg="#18213a");top.pack(fill="x")
   tk.Label(top,text=date,bg="#18213a",fg="#8feaff",font=("Arial",8,"bold")).pack(side="left")
   tk.Label(top,text=commit,bg="#18213a",fg="#8292b7",font=("Consolas",8)).pack(side="right")
   tk.Label(card,text=title,bg="#18213a",fg="#f1f5ff",font=("Arial",10,"bold"),wraplength=660,justify="left").pack(anchor="w",pady=(4,0))
  def wheel(event):
   try:cv.yview_scroll(int(-1*(event.delta/120)),"units")
   except Exception:pass
  win.bind("<MouseWheel>",wheel)
  tk.Button(win,text="FECHAR",command=win.destroy,bg="#35436d",fg="white",relief="flat",padx=18,pady=8).pack(pady=(0,12))
 def apply_settings(self):
  mode=self.settings.get("display_mode","Janela")
  self.set_display_mode({"Janela":"window","Maximizada":"bordered","Tela cheia":"fullscreen"}.get(mode,"window"))
 def btn(self,t,fn):return tk.Button(self.root,text=t,command=fn,font=("Arial",10,"bold"),bg="#b8d96b",fg="#142024",activebackground="#d6ed91",activeforeground="#10191d",relief="flat",bd=0,cursor="hand2",padx=10,pady=7)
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
    "Máscara de Lobo":"face","Máscara de Dragão":"face",
    "Capacete Cyber":"head",
    "Coroa de Cristal":"head",
    "Chapéu Samurai":"head",
    "Chapéu de Chef":"head",
    "Chapéu de Festa":"head",
    "Máscara Tech":"face",
    "Máscara de Caveira":"face",
    "Óculos VR":"face",
    "Óculos Coração":"face",
    "Óculos Estilo":"face",
    "Chifres Galácticos":"head",
    "Orelhas de Raposa":"head",
    "Orelhas de Urso":"head",
    "Aurora Boreal":"effect",
    "Aura Elétrica":"effect",
    "Aura Sombria":"effect",
    "Aura Solar":"effect",
    "Rastro de Neon":"effect",
    "Rastro Congelante":"effect",
    "Mochila Jetpack":"back",
    "Mochila Tática":"back",
    "Escudo nas Costas":"back",
    "Arco de Energia":"back",
    "Asas de Fênix":"back",
    "Asas de Cristal":"back",
    "Capa de Lenda":"back",
    "Capa de Fênix":"back",
    "Cachecol Neon":"neck",
    "Gravata Dourada":"neck",
    "Colar de Rubi":"neck",
    "Luvas Neon":"hands",
    "Luvas de Gelo":"hands",
    "Manoplas Cyber":"hands",
    "Ombreira Neon":"shoulder",
    "Ombreira de Dragão":"shoulder",
    "Pet Corujinha":"pet",
    "Pet Raposinha":"pet",
    "Pet Pinguim":"pet",
    "Pet Robô":"pet",
    "Pet Estrelinha":"pet",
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
  acc_icon=self.accessory_image(acc,"preview")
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
 def draw_match_accessory(self,q,icon,name,angle,bob=0):
  if not icon or name=="Sem acessório":return
  c=self.c;slot=self.accessory_slot(name);x,y=q.x,q.y
  side=1 if angle==1 else -1 if angle==3 else 0
  if slot=="back":
   c.create_image(x-(9 if angle!=1 else -9),y-1,image=icon)
  elif slot=="head":c.create_image(x,y-23-bob,image=icon)
  elif slot=="face":c.create_image(x,y-13-bob,image=icon)
  elif slot=="neck":c.create_image(x,y+1,image=icon)
  elif slot=="shoulder":c.create_image(x+(8 if side>=0 else -8),y-5,image=icon)
  elif slot=="hands":c.create_image(x+(10 if side>=0 else -10),y+7,image=icon)
  elif slot=="wrist":c.create_image(x+(9 if side>=0 else -9),y+5,image=icon)
  elif slot=="pet":c.create_image(x+17,y+8,image=icon)
  elif slot=="effect":c.create_image(x,y+1,image=icon)
 def draw_match_avatar(self,q,moving,phase):
  c=self.c
  speed=math.hypot(q.vx,q.vy);is_moving=speed>18
  if is_moving:
   if abs(q.vx)>abs(q.vy): q.facing=1 if q.vx>0 else 3
   else: q.facing=0 if q.vy>0 else 2
  angle=getattr(q,"facing",0)
  swing=math.sin(phase)*(8 if is_moving else 1)
  bob=abs(math.sin(phase))*2 if is_moving else 0
  team_color="#248bd1" if q.t==0 else "#d83c4c"
  dark="#14517d" if q.t==0 else "#812330"
  skin="#d49b70"
  prof=moving if q is self.ps[self.active] and isinstance(moving,dict) else {}
  shirt=prof.get("shirt","Padrão") if prof else "Padrão"
  shirt_colors={"Padrão":"#248bd1","Preta":"#171717","Branca":"#eeeeee","Vermelha":"#d62e42","Azul":"#1766c9","Verde":"#17884e","Roxa":"#813fc2","Dourada":"#d7a72f","Neon":"#a4ee45"}
  torso=shirt_colors.get(shirt,team_color) if prof else team_color
  c.create_oval(q.x-13,q.y+12,q.x+14,q.y+19,fill="#10251d",outline="")
  acc=prof.get("accessory","Sem acessório") if prof else "Sem acessório"
  acc_icon=self.accessory_image(acc,"match") if prof else None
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
   hs=self.hair_match_image(prof.get("hair","Curto Preto"))
   if hs and angle!=2:c.create_image(q.x,q.y-23-bob,image=hs)
   self.draw_match_accessory(q,acc_icon,acc,angle,bob)
  if q.gk:c.create_oval(q.x-3,q.y-3,q.x+3,q.y+3,outline="#f0d44d",width=2)
 def draw_celebration(self,q,name,remaining):
  c=self.c;phase=(10.0-remaining)*5.0;pulse=math.sin(phase)
  # Pose corporal animada: braços erguidos e salto curto durante toda a comemoração.
  bounce=abs(math.sin(phase*1.35))*9
  c.create_line(q.x-8,q.y-8-bounce,q.x-25-pulse*5,q.y-30-bounce,fill="#d49b70",width=5,capstyle="round")
  c.create_line(q.x+8,q.y-8-bounce,q.x+25+pulse*5,q.y-30-bounce,fill="#d49b70",width=5,capstyle="round")
  c.create_arc(q.x-31,q.y-38-bounce,q.x+31,q.y+22-bounce,start=25+phase*25,extent=280,style="arc",outline="#ffe36b",width=2)
  symbol=self.CELEBRATION_SYMBOLS.get(name,"✦")
  if name=="Salto do Craque":
   c.create_arc(q.x-24,q.y-37,q.x+24,q.y+18,start=20+phase*35,extent=290,style="arc",outline="#ffe36b",width=4)
   c.create_text(q.x,q.y-35-abs(pulse)*9,text="⬆",font=("Arial",18,"bold"),fill="#fff2a0")
  elif name=="Deslizada":
   c.create_line(q.x-32,q.y+12,q.x+32,q.y+12,fill="#ffe36b",width=5,arrow="last")
   c.create_oval(q.x-25,q.y-24,q.x+25,q.y+24,outline="#7ce7ff",width=3)
  elif name=="Coração":
   c.create_text(q.x,q.y-37,text="♥",font=("Arial",25+int(abs(pulse)*5),"bold"),fill="#ff6b9f")
  elif name=="Dança Neon":
   c.create_arc(q.x-30,q.y-30,q.x+30,q.y+30,start=phase*80,extent=230,style="arc",outline="#7ce7ff",width=4)
   c.create_arc(q.x-22,q.y-22,q.x+22,q.y+22,start=phase*-90,extent=220,style="arc",outline="#ff68d0",width=3)
  elif name=="Rei do Campo":
   c.create_text(q.x,q.y-39,text="♛",font=("Arial",26,"bold"),fill="#ffe36b")
   c.create_line(q.x-24,q.y-29,q.x+24,q.y-29,fill="#ffe36b",width=3)
  else:
   c.create_text(q.x,q.y-37,text=symbol,font=("Arial",22,"bold"),fill="#fff09a")
  c.create_text(q.x,q.y-56,text=name.upper(),font=("Arial",7,"bold"),fill="#ffffff")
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
 def equip_celebration(self,name):
  p=self.default_profile()
  if name in p.get("owned_celebrations",[]):p["celebration"]=name;self.save();self.menu("celebrations")
 def buy_celebration(self,name,currency):
  p=self.default_profile();cost=300 if currency=="coins" else 2
  if name in p.setdefault("owned_celebrations",["Clássica"]):return
  if p[currency]<cost:
   self.toast="SALDO INSUFICIENTE";self.toast_t=1.;return
  p[currency]-=cost;p["owned_celebrations"].append(name);self.save();self.menu("celebrations")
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
  if random.random()<.30:
   emote=random.choice(self.CELEBRATIONS[1:])
   if emote not in p.setdefault("owned_celebrations",["Clássica"]):
    p["owned_celebrations"].append(emote);result+=f"  + COMEMORAÇÃO: {emote}!"
   else:p["coins"]+=100
  self.save();self.c.itemconfigure(self.roulette_result,text=result)
  self.c.create_text(500,380,text="RECOMPENSA!",font=("Arial",16,"bold"),fill="#f5df7a")
 def choose_match(self):
  c=self.c;c.delete("all");c.create_rectangle(0,0,W,H,fill="#10191d",outline="")
  c.create_text(500,130,text="ESCOLHA OS TIMES",font=("Arial",22,"bold"),fill="#7ce7ff")
  self.blue=tk.StringVar(value="Flamengo");self.red=tk.StringVar(value="Palmeiras")
  self.play_role=tk.StringVar(value="Jogador de linha")
  c.create_text(230,220,text="AZUL",font=("Arial",12,"bold"),fill="#70c4ff")
  c.create_text(730,220,text="VERMELHO",font=("Arial",12,"bold"),fill="#ff8585")
  tk.OptionMenu(self.root,self.blue,*TEAMS).place(x=140,y=245,width=190,height=36)
  tk.OptionMenu(self.root,self.red,*TEAMS).place(x=640,y=245,width=190,height=36)
  c.create_text(500,330,text="SUA POSIÇÃO",font=("Arial",11,"bold"),fill="#9b8cff")
  tk.OptionMenu(self.root,self.play_role,"Jogador de linha","Goleiro").place(x=410,y=345,width=180,height=34)
  c.create_text(500,400,text="Ganhe moedas e XP jogando. Cada gol vale progresso no Passe!",font=("Arial",11),fill="#b8c6e8")
  c.create_window(500,465,window=self.btn("▶ COMEÇAR PARTIDA",self.start),width=260,height=48)
  c.create_window(500,515,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=220,height=38)
 def start(self):
  self.ranked_game=False;self.match_result_shown=False;self.mercy_pending=False;self.pause_origin="offline";self.keys.clear()
  self.clear_widgets();self.c.delete("all");self.score=[0,0];self.clock=180.;self.charge=0.;self.charging=False;self.toast="";self.toast_t=0;self.tackle_cd=0.;self.dribble_cd=0.;self.slide_t=0.;self.dribble_t=0.;self.slide_dir=(1.,0.);self.anim_t=0.;self.goal_t=0.;self.goal_team=0;self.goal_scorer=""
  self.ps=[];spots=[[(105,325),(280,205),(280,445),(455,245),(455,405)],[(895,325),(720,205),(720,445),(545,245),(545,405)]]
  for t in (0,1):
   for r,(x,y) in enumerate(spots[t]):self.ps.append(Player(t,x,y,r))
  self.is_goalkeeper=getattr(self,"play_role",None) is not None and self.play_role.get()=="Goleiro"
  self.user_is_goalkeeper=self.is_goalkeeper;self.temporary_goalkeeper=False
  self.active=0 if self.is_goalkeeper else 3
  self.setpiece_return_active=self.active
  self.gk_action_t=0.;self.gk_action="";self.emote_t=0.;self.sprint_toggle=False;self.pad_sprint_toggle=False;self.playtime_save_t=0.;self.setpiece_t=0.;self.setpiece_kind=""
  for q in self.ps:q.leap_t=0.;q.dive_dir=(0.,0.)
  self.ball={"x":474.,"y":245.,"vx":0.,"vy":0.,"o":self.ps[3]};self.lasttouch=self.ps[3];self.lastpass=None;self.running=True;self.paused=False;self.last=time.perf_counter();self.setpiece_t=0.;self.setpiece_kind=""
 def pause_action(self,action):
  if action=="resume":
   self.paused=False;self.last=time.perf_counter();self.keys.clear();return
  if action=="restart":
   if getattr(self,"ranked_game",False):return
   self.paused=False;self.keys.clear();self.start();return
  if action=="settings":
   self.open_settings();return
  if action=="lobby":
   self.paused=False;self.running=False;self.ranked_game=False;self.keys.clear();self.menu("lobby");return
  if action=="exit":
   self.paused=False;self.running=False;self.ranked_game=False;self.keys.clear();self.menu("ranked");return
 def draw_pause_menu(self):
  c=self.c
  c.create_rectangle(0,0,W,H,fill="#050b16",stipple="gray50",outline="")
  c.create_rectangle(286,105,714,555,fill="#101a2b",outline="#6fe8ff",width=3)
  c.create_rectangle(296,115,704,545,outline="#344b6d",width=2)
  c.create_text(500,150,text="JOGO PAUSADO",font=("Arial",25,"bold"),fill="#f1f7ff")
  c.create_text(500,180,text="Supercopa Pixel  •  ESC para continuar",font=("Arial",10,"bold"),fill="#8da9c8")
  actions=[("CONTINUAR","resume","#1d7890"),]
  if not getattr(self,"ranked_game",False):
   actions.append(("RECOMEÇAR PARTIDA","restart","#9b6b28"))
  actions += [("CONFIGURAÇÕES","settings","#394f83")]
  if getattr(self,"ranked_game",False):
   actions += [("SAIR DA PARTIDA","exit","#873f55")]
  actions += [("VOLTAR AO LOBBY","lobby","#286d56")]
  start_y=235
  for i,(label,action,color) in enumerate(actions):
   y=start_y+i*66
   tag="pause_"+action
   c.create_rectangle(355,y,645,y+48,fill=color,outline="#d8f5ff",width=2,tags=(tag,))
   c.create_rectangle(361,y+5,639,y+43,outline="#ffffff",width=1,tags=(tag,))
   c.create_text(500,y+24,text=label,font=("Arial",12,"bold"),fill="white",tags=(tag,))
   c.tag_bind(tag,"<Button-1>",lambda e,a=action:self.pause_action(a))
 def key_release(self,e):
  k=e.keysym.lower();self.keys.discard(k)
  if k==self.keybinds.get("shoot","f") and self.running and self.charging and not self.paused:
   self.charging=False;self.shoot()

 def return_to_player(self):
  if not getattr(self,"user_is_goalkeeper",False):return
  self.user_is_goalkeeper=False;self.is_goalkeeper=False;self.temporary_goalkeeper=False
  self.active=3
  actor=self.ps[self.active];actor.x=max(300,min(700,actor.x));actor.y=325;actor.vx=0.;actor.vy=0.
  self.keys.clear();self.toast="VOCÊ VOLTOU A SER JOGADOR!";self.toast_t=1.5

 def press(self,e):
  if getattr(self,"ranked_game",False) and 830<=e.x<=985 and 555<=e.y<=610:
   self.open_match_chat();return
  if self.running and not self.paused:
   if getattr(self,"user_is_goalkeeper",False) and 810<=e.x<=980 and 565<=e.y<=605:
    self.return_to_player();return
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
   q=max(mates,key=lambda z:(z.x-p.x)*x+(z.y-p.y)*y);self.lastpass=p;self.kick(p,q.x-p.x,q.y-p.y,450);self.finish_temporary_goal_kick()
 def down(self,e):
  k=e.keysym.lower();was_down=k in self.keys;self.keys.add(k)
  if k==self.keybinds.get("shoot","f") and self.running and not self.paused:
   self.charging=True;self.charge=0
  if k==self.keybinds.get("pass","v") and self.running and not self.paused:self.passing(None)
  if k in (self.keybinds.get("sprint","shift_l"),"shift_r") and not was_down and self.running and not self.paused:
   self.sprint_toggle=not getattr(self,"sprint_toggle",False)
   self.toast="CORRIDA LIGADA" if self.sprint_toggle else "CORRIDA DESLIGADA";self.toast_t=.65
  if k=="f11":self.set_display_mode("fullscreen");return
  if k=="f10":self.set_display_mode("bordered" if self.display_mode!="bordered" else "window");return
  if k=="escape" and self.running:
   self.paused=not self.paused;self.last=time.perf_counter();self.keys.clear()
  elif k==self.keybinds.get("switch","tab") and self.running:self.switch()
  elif k==self.keybinds.get("tackle","e") and self.running and not self.paused:
   self.goalkeeper_action("dive") if self.is_goalkeeper else self.tackle()
  elif k==self.keybinds.get("dribble","q") and self.running and not self.paused:
   self.goalkeeper_action("rush") if self.is_goalkeeper else self.dribble()
  elif k==self.keybinds.get("celebrate","x") and self.running and not self.paused:
   if self.goal_t>0:
    self.celebration_name=self.default_profile().get("celebration","Clássica");self.celebration_t=10.0
   else:self.emote_t=0.85;self.toast="✦ ANIMAÇÃO!";self.toast_t=.65
  elif k==self.keybinds.get("request","c") and self.running and not self.paused:self.request_ball()
 def goalkeeper_action(self,kind):
  p=self.ps[self.active]
  if not p.gk:return
  if self.gk_action_t>0:return
  dx=self.ball["x"]-p.x;dy=self.ball["y"]-p.y;n=math.hypot(dx,dy) or 1
  if kind=="rush":
   p.vx+=dx/n*430;p.vy+=dy/n*430
   self.gk_action="rush";self.gk_action_t=.48;self.toast="GOLEIRO AVANÇANDO!";self.toast_t=.7
  else:
   p.vx+=dx/n*560;p.vy+=dy/n*560
   p.slide_dir=(dx/n,dy/n);self.gk_action="dive";self.gk_action_t=.62
   self.toast="DEFESA!";self.toast_t=.7
 def aim(self,p):
  x=self.mouse[0]-p.x;y=self.mouse[1]-p.y;n=math.hypot(x,y) or 1
  return (x/n,y/n) if n>8 else ((1 if p.t==0 else -1),0)
 def kick(self,p,dx,dy,power):
  b=self.ball;n=math.hypot(dx,dy) or 1;dx/=n;dy/=n;b.update(x=p.x+dx*23,y=p.y+dy*23,o=None,vx=dx*power,vy=dy*power);self.lasttouch=p
  if getattr(self,"ranked_game",False):
   self.ranked_last_touch_side="a" if p.t==0 else "b"
   if getattr(self,"ranked_side","a")=="b" and p is self.ps[self.active]:self.ranked_pending_kick=(dx,dy,power)
 def request_ball(self):
  if not self.running or self.paused:return
  p=self.ps[self.active];holder=self.ball["o"]
  if holder is p:
   self.toast="VOCÊ JÁ ESTÁ COM A BOLA";self.toast_t=.7;return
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
   x,y=self.aim(p);self.kick(p,x,y,500+min(780,self.charge*650));self.finish_temporary_goal_kick()
 def finish_temporary_goal_kick(self):
  if getattr(self,"temporary_goalkeeper",False):
   self.active=getattr(self,"setpiece_return_active",3);self.is_goalkeeper=False;self.temporary_goalkeeper=False
 def switch(self):
  if getattr(self,"ranked_game",False) or getattr(self,"is_goalkeeper",False):return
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
  x=(self.key_down("right"))-(self.key_down("left"))
  y=(self.key_down("down"))-(self.key_down("up"))
  if not x and not y:x,y=self.aim(p)
  n=math.hypot(x,y) or 1;x/=n;y/=n
  self.dribble_cd=1.15;self.dribble_t=.82;self.dribble_style=self.default_profile().get("dribble","Pedalada");p.dribble_guard=.95;p.vx+=x*470;p.vy+=y*470
  prof=self.default_profile();prof["dribbles_done"]=prof.get("dribbles_done",0)+1;self.update_badges();self.save()
  self.ball.update(x=p.x+(19 if p.t==0 else -19),y=p.y+max(-5,min(5,p.vy*.035)),o=p,vx=p.vx,vy=p.vy)
  self.toast="DRIBLE!";self.toast_t=.55
 def home(self,p):
  a=[(105,325),(280,205),(280,445),(455,245),(455,405)][p.r];return (1000-a[0],a[1]) if p.t else a
 def steer(self,p,x,y,s,dt):
  dx=x-p.x;dy=y-p.y;n=math.hypot(dx,dy) or 1;p.vx+=(dx/n*s-p.vx)*min(1,dt*5);p.vy+=(dy/n*s-p.vy)*min(1,dt*5)
 def ai(self,dt):
  b=self.ball;o=b["o"]
  if getattr(self,"ranked_game",False):
   for keeper in (q for q in self.ps if q.gk):
    goal_x=105 if keeper.t==0 else 895
    # GK fica dentro da pequena area: nao persegue jogador com a bola.
    own_third=(b["x"]<360 if keeper.t==0 else b["x"]>640)
    predicted_y=325.
    if b.get("o") is None and own_third:
     predicted_y=b["y"]
     if abs(b.get("vx",0.))>1:
      toward=(b["vx"]<0 if keeper.t==0 else b["vx"]>0)
      if toward:
       travel=max(0.,(goal_x-b["x"])/b["vx"]);predicted_y+=b["vy"]*min(.55,abs(travel))
    predicted_y=max(275.,min(375.,predicted_y));keeper.x=goal_x
    keeper.y+=max(-95.*dt,min(95.*dt,predicted_y-keeper.y));keeper.y=max(270.,min(380.,keeper.y));keeper.leap_t=max(0.,getattr(keeper,"leap_t",0.)-dt)
    incoming=(b.get("o") is None and own_third and (b["vx"]<0 if keeper.t==0 else b["vx"]>0) and abs(b["x"]-goal_x)<210)
    if incoming and keeper.leap_t<=0:keeper.leap_t=.58;keeper.dive_dir=(0.,1. if predicted_y>keeper.y else -1.)
    if o is keeper:self.kick(keeper,1 if keeper.t==0 else -1,random.uniform(-.28,.28),485)
   return
  for p in self.ps:
   if p is self.ps[self.active]:continue
   if p.gk:
    if o is p:
     direction=1 if p.t==0 else -1
     self.kick(p,direction,random.uniform(-.28,.28),485)
     self.toast="GOLEIRO REPÔS A BOLA!";self.toast_t=.65
     continue
    goal_x=105 if p.t==0 else 895
    attacking=(b["vx"]< -75 if p.t==0 else b["vx"]>75)
    own_half=(b["x"]<500 if p.t==0 else b["x"]>500)
    tx=goal_x+(max(-18,min(18,(b["x"]-goal_x)*.10)) if own_half else 0)
    predicted_y=b["y"]
    if attacking and b["o"] is None and abs(b["vx"])>1:
     travel=max(0.,(goal_x-b["x"])/b["vx"])
     predicted_y+=b["vy"]*min(.65,abs(travel))
     predicted_y=max(100,min(550,predicted_y))
     # A real shot toward goal triggers a committed leap, not lateral wandering.
     if abs(b["x"]-goal_x)<390 and getattr(p,"leap_t",0)<=0:
      p.leap_t=.78;p.dive_dir=(0.,1. if predicted_y>p.y else -1.)
      p.vy+=(1. if predicted_y>p.y else -1.)*(130 if p.t==1 else 185)
      p.vx+=(1. if p.t==0 else -1.)*(75 if p.t==1 else 105)
     if getattr(p,"leap_t",0)>0:
      tx=goal_x+(18 if p.t==0 else -18);ty=predicted_y;speed=155 if p.t==1 else 245
     else:ty=max(245,min(405,predicted_y));speed=120 if p.t==1 else 175
    else:
     ty=max(245,min(405,predicted_y));speed=(115 if own_half else 90) if p.t==1 else (145 if own_half else 110)
   elif o is p:
    tx=p.x+(170 if p.t==0 else -170);ty=325+(325-p.y)*.18;speed=180
    threats=[q for q in self.ps if q.t!=p.t and not q.gk and math.hypot(q.x-p.x,q.y-p.y)<76]
    if threats and p.ai_dribble_cd<=0:
     threat=min(threats,key=lambda q:math.hypot(q.x-p.x,q.y-p.y));dx=(p.x-threat.x);dy=(p.y-threat.y);nn=math.hypot(dx,dy) or 1
     dx/=nn;dy/=nn;p.ai_dribble_t=.62;p.ai_dribble_cd=2.6;p.dribble_guard=.58;p.ai_style=random.choice(self.DRIBBLES);p.vx+=dx*175+ (170 if p.t==0 else -170);p.vy+=dy*145
    keeper_challenge=bool(getattr(self,"user_is_goalkeeper",False) and p.t==1)
    if keeper_challenge and p.x<620 and getattr(p,"ai_shot_cd",0.)<=0:
     target_keeper=self.ps[0]
     target_y=max(130,min(520,target_keeper.y+random.uniform(-58,58)))
     self.kick(p,105-p.x,target_y-p.y,random.uniform(500,610))
     p.ai_shot_cd=random.uniform(2.0,3.1)
     continue
    if (p.t==1 and p.x<410) or (p.t==0 and p.x>590):
     self.kick(p,1 if p.t==0 else -1,325-p.y,500);continue
   elif o is not None and o.t!=p.t:
    defenders=[q for q in self.ps if q.t==p.t and not q.gk]
    pres=min(defenders,key=lambda q:math.hypot(q.x-o.x,q.y-o.y))
    if p is pres:
     tx,ty=o.x,o.y;speed=295
     dist=math.hypot(o.x-p.x,o.y-p.y)
     if p.ai_tackle_cd<=0 and dist<43 and getattr(o,"dribble_guard",0)<=0:
      p.steal+=dt
      if p.steal>=0.20:
       p.steal=0.;p.steal_cd=2.4;p.ai_tackle_cd=2.4
       if o is self.ps[self.active] and random.random()<0.12:
        self.lasttouch=o;self.lastpass=None
        attacker=o.t;defender=p.t;fx=self.ball["x"];fy=self.ball["y"]
        in_box=(defender==0 and fx<190) or (defender==1 and fx>810)
        if in_box:self.restart_set_piece("PENALTI",attacker,900 if attacker==0 else 100,325)
        else:self.restart_set_piece("FALTA",attacker,max(90,min(910,fx)),max(100,min(550,fy)))
       else:
        p.ai_tackle_t=.42;p.slide_dir=((o.x-p.x)/(dist or 1),(o.y-p.y)/(dist or 1));p.vx+=p.slide_dir[0]*235;p.vy+=p.slide_dir[1]*235
        if random.random()>=0.55:
         b.update(o=p,vx=0.,vy=0.);self.lasttouch=p;self.lastpass=None
         self.toast="CARRINHO DA IA! BOLA RECUPERADA";self.toast_t=.9;o=p
        else:
         self.toast="A IA ERROU O CARRINHO!";self.toast_t=.75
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
 def restart_set_piece(self,kind,team,x,y):
  if kind=="TIRO DE META":candidates=[q for q in self.ps if q.t==team and q.gk]
  else:candidates=[q for q in self.ps if q.t==team and not q.gk]
  if not candidates:candidates=[q for q in self.ps if q.t==team]
  kicker=min(candidates,key=lambda q:math.hypot(q.x-x,q.y-y))
  if getattr(self,"ranked_game",False):
   for actor in self.ps:actor.vx=0.;actor.vy=0.
   kicker.x=x;kicker.y=y;self.ball.update(x=x,y=y,o=kicker,vx=0.,vy=0.);self.lasttouch=kicker;self.lastpass=None
   self.setpiece_t=1.0;self.setpiece_kind=kind;self.ranked_setpiece={"team":team,"x":x,"y":y,"kind":kind,"at":time.time()};self.ranked_status=kind+"!"
   return
  for actor in self.ps:actor.vx=0.;actor.vy=0.
  kicker.x=x;kicker.y=y
  self.ball.update(x=x,y=y,o=kicker,vx=0.,vy=0.)
  self.lasttouch=kicker;self.lastpass=None
  self.setpiece_t=1.35;self.setpiece_kind=kind
  if team==0:
   self.setpiece_return_active=self.active
   self.temporary_goalkeeper=(kind=="TIRO DE META" and not getattr(self,"user_is_goalkeeper",False))
   self.active=self.ps.index(kicker);self.is_goalkeeper=bool(kicker.gk)
  self.toast=kind+(" PARA VOCÊ!" if team==0 else "!");self.toast_t=1.35
 def goal(self,t):
  self.score[t]+=1
  if getattr(self,"ranked_game",False):
   scorer=self.lasttouch if self.lasttouch is not None and self.lasttouch.t==t else None
   assister=self.lastpass if self.lastpass is not None and self.lastpass.t==t and self.lastpass is not scorer else None
   self.goal_team=t;self.goal_t=0.;self.toast="GOOOOOOL!";self.toast_t=1.2;self.spawn_particles(500,300,110)
   kickoff_side=1-t
   # Reposiciona os quatro atletas: o time que sofreu o gol recebe a saida no meio.
   for actor in self.ps:
    actor.vx=0.;actor.vy=0.
    if actor.gk:actor.x=105 if actor.t==0 else 895;actor.y=325.
    elif actor.t==kickoff_side:actor.x=500.;actor.y=325.
    else:actor.x=300. if actor.t==0 else 700.;actor.y=325.
   self.ball.update(x=500.,y=325.,vx=0.,vy=0.,o=None)
   self.lasttouch=None;self.lastpass=None
   self.ranked_last_touch_side="a" if t==0 else "b"
   local_team=0 if self.ranked_side=="a" else 1
   if t==local_team:
    stats=self.stats()
    if scorer is not None:stats["goals"]+=1
    if assister is not None:stats["assists"]+=1
    self.save();self.root.after(250,self.show_goal_card)
   self.ranked_setpiece={"team":kickoff_side,"x":500.,"y":325.,"kind":"SAIDA","at":time.time()};self.ranked_status="SAIDA APOS GOL"
   self.ranked_last_sync=0.0
   return
  if abs(self.score[0]-self.score[1])>=7:
   self.mercy_pending=True
  self.goal_team=t
  self.goal_scorer=self.user if t==0 and self.lasttouch and self.lasttouch.t==0 else (self.blue.get() if t==0 else self.red.get())
  self.goal_t=2.5 if getattr(self,"mercy_pending",False) else 10.0
  self.spawn_particles(500,300,110)
  self.celebration_t=10.0;self.celebration_name=self.default_profile().get("celebration","Clássica")
  self.celebration_player=self.lasttouch if self.lasttouch in self.ps and self.lasttouch.t==t else (self.ps[3] if t==0 else self.ps[8])
  self.celebration_control=(t==0)
  if self.celebration_control:self.active=self.ps.index(self.celebration_player)
  spots=[[(105,325),(280,205),(280,445),(455,245),(455,405)],[(895,325),(720,205),(720,445),(545,245),(545,405)]]
  for actor in self.ps:
   actor.x,actor.y=spots[actor.t][actor.r];actor.vx=0.;actor.vy=0.
  self.celebration_player.x=500.;self.celebration_player.y=280.
  if t==0:
   s=self.stats()
   if self.lasttouch and self.lasttouch.t==0:s["goals"]+=1
   if self.lastpass and self.lastpass.t==0 and self.lastpass is not self.lasttouch:s["assists"]+=1
   self.save();self.root.after(250,self.show_goal_card)
   self.add_progress(60,35)
  self.toast="GOOOOOOL!"
  self.toast_t=1.4
  self.ball.update(x=500.,y=325.,vx=0.,vy=0.,o=None)
  self.lasttouch=None
  self.lastpass=None
  # Encerra diretamente ao atingir sete gols de diferença, sem depender do timer da comemoração.
  if getattr(self,"mercy_pending",False):
   self.root.after(120,lambda:self.finish_normal_match("MERCY RULE"))
 def finish_normal_match(self,reason="TEMPO ESGOTADO"):
  if getattr(self,"ranked_game",False):
   if self.ranked_side=="a" and not self.ranked_finish_sent:
    self.ranked_finish_sent=True;self.ranked_status="FINALIZANDO RESULTADO...";self.ranked_sync()
   else:self.ranked_status="AGUARDANDO RESULTADO DO SERVIDOR"
   return
  if getattr(self,"match_result_shown",False):return
  self.match_result_shown=True;self.running=False;self.paused=False;self.ranked_game=False
  stats=self.stats();stats["matches"]=int(stats.get("matches",0))+1
  won=self.score[0]>self.score[1]
  if won:self.default_profile()["wins"]=int(self.default_profile().get("wins",0))+1
  self.add_progress(100 if won else 30,180 if won else 90)
  self.update_badges();self.save()
  self.show_match_result(reason)
 def show_match_result(self,reason="TEMPO ESGOTADO"):
  self.clear_widgets();self.running=False;self.screen="match_result";self.c.delete("all")
  c=self.c;c.create_rectangle(0,0,W,H,fill="#0b1422",outline="")
  c.create_rectangle(170,70,830,575,fill="#14243a",outline="#65ddff",width=3)
  c.create_text(500,125,text="FIM DE PARTIDA",font=("Arial",25,"bold"),fill="#f3f7ff")
  c.create_text(500,205,text=f"{self.blue.get()}   {self.score[0]}  x  {self.score[1]}   {self.red.get()}",font=("Arial",22,"bold"),fill="#ffffff")
  won=self.score[0]>self.score[1]
  c.create_text(500,270,text="VITÓRIA!" if won else "DERROTA" if self.score[0]!=self.score[1] else "EMPATE",font=("Arial",25,"bold"),fill="#9ef2b0" if won else "#ffb18f")
  c.create_text(500,315,text=("MERCY RULE • diferença de 7 gols" if reason=="MERCY RULE" else reason),font=("Arial",12,"bold"),fill="#7ce7ff")
  c.create_text(500,360,text=("+1 VITÓRIA NO PERFIL" if won else "ESTATÍSTICAS ATUALIZADAS"),font=("Arial",11,"bold"),fill="#d9e8ff")
  c.create_window(500,430,window=self.btn("JOGAR OUTRA",self.start),width=230,height=46)
  c.create_window(500,490,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=230,height=42)
 def show_ranked_result(self,result=None):
  if getattr(self,"ranked_result_screen",False):return
  self.ranked_result_screen=True;self.running=False;self.ranked_game=False;self.paused=False
  self.clear_widgets();self.screen="ranked_result";self.c.delete("all")
  c=self.c;c.create_rectangle(0,0,W,H,fill="#0b1422",outline="")
  c.create_rectangle(155,55,845,590,fill="#14243a",outline="#65ddff",width=3)
  c.create_text(500,105,text="RESULTADO DA RANQUEADA",font=("Arial",22,"bold"),fill="#f3f7ff")
  c.create_text(500,180,text=f"{self.score[0]}  x  {self.score[1]}",font=("Arial",34,"bold"),fill="#ffffff")
  won=(self.score[0]>self.score[1] if self.ranked_side=="a" else self.score[1]>self.score[0])
  c.create_text(500,235,text="VITÓRIA!" if won else "DERROTA" if self.score[0]!=self.score[1] else "EMPATE",font=("Arial",23,"bold"),fill="#9ef2b0" if won else "#ffb18f")
  delta=(result or {}).get("points_delta",0)
  c.create_text(500,295,text=f"RANK POINTS: {'+' if int(delta)>=0 else ''}{int(delta)}",font=("Arial",20,"bold"),fill="#ffe17b")
  rank=(result or {}).get("rank") or {}
  if rank:c.create_text(500,330,text=f"PATENTE ATUAL: {rank.get('tier','')} {rank.get('division','')} • {rank.get('points',0)} pts",font=("Arial",10,"bold"),fill="#c9ddff")
  c.create_window(500,420,window=self.btn("PROCURAR OUTRA RANQUEADA",lambda:(self.menu("ranked"),self.root.after(250,self.ranked_queue))),width=300,height=46)
  c.create_window(500,485,window=self.btn("VOLTAR AO LOBBY",lambda:self.menu("lobby")),width=230,height=42)
  if self.cloud_token:self.cloud_async("GET","/me",callback=self.apply_ranked_profile)
 def apply_ranked_profile(self,data,error):
  if error or not isinstance(data,dict):return
  cloud_profile=data.get("profile") or {};p=self.profile()
  for key in ("wins","matches"):
   if key in cloud_profile:p[key]=max(int(p.get(key,0)),int(cloud_profile.get(key,0)))
  self.save()
 def update(self,dt):
  if not self.running or self.paused:return
  if getattr(self,"setpiece_t",0)>0:
   self.setpiece_t=max(0.,self.setpiece_t-dt)
   if self.setpiece_t>0:return
   if self.setpiece_kind=="TIRO DE META" and getattr(self,"temporary_goalkeeper",False):
    keeper=self.ps[self.active]
    self.kick(keeper,1,random.uniform(-.28,.28),485)
    self.finish_temporary_goal_kick()
    self.setpiece_kind=""
    self.toast="TIRO DE META!";self.toast_t=.8
    return
   self.setpiece_kind=""
  # Durante a comemoração, congela relógio, jogadores e bola. Só reinicia após o gol.
  if self.goal_t>0:
   # Comemoração livre: o jogador que marcou pode correr pelo campo durante os 10s.
   self.anim_t+=dt
   celebrator=getattr(self,"celebration_player",None)
   if celebrator is not None and getattr(self,"celebration_control",False):
    mx,my,strength=self.movement_vector()
    sprinting=self.key_down("sprint") and strength>.02 and getattr(celebrator,"st",1.)>0
    speed=390. if sprinting else 285.
    celebrator.vx=mx*speed;celebrator.vy=my*speed
    if strength>.02:
     celebrator.x=max(55.,min(945.,celebrator.x+celebrator.vx*dt))
     celebrator.y=max(88.,min(575.,celebrator.y+celebrator.vy*dt))
     celebrator.facing=1 if abs(mx)>abs(my) and mx>0 else 3 if abs(mx)>abs(my) else 2 if my>0 else 0
     celebrator.st=max(0.,celebrator.st-(.24 if sprinting else 0.)*dt)
   self.goal_t=max(0.,self.goal_t-dt)
   self.celebration_t=max(0.,getattr(self,"celebration_t",0.)-dt)
   if self.goal_t>0:return
   if getattr(self,"mercy_pending",False):
    self.finish_normal_match("MERCY RULE");return
   spots=[[(105,325),(280,205),(280,445),(455,245),(455,405)],[(895,325),(720,205),(720,445),(545,245),(545,405)]]
   for actor in self.ps:
    actor.x,actor.y=spots[actor.t][actor.r];actor.vx=0.;actor.vy=0.
   kickoff=self.ps[8] if self.goal_team==0 else self.ps[3]
   self.active=0 if getattr(self,"user_is_goalkeeper",False) else 3
   self.is_goalkeeper=bool(getattr(self,"user_is_goalkeeper",False));self.temporary_goalkeeper=False
   kickoff.x=500.;kickoff.y=325.
   for actor in self.ps:actor.vx=0.;actor.vy=0.
   self.ball.update(x=500.,y=325.,vx=0.,vy=0.,o=kickoff)
   self.lasttouch=kickoff;self.lastpass=None
   self.toast="SAÍDA!"
   self.toast_t=.8
  self.clock=max(0.,self.clock-dt)
  self.anim_t+=dt;self.playtime_save_t=getattr(self,"playtime_save_t",0.)+dt;self.stats()["playtime_seconds"]=self.stats().get("playtime_seconds",0.)+dt
  if self.playtime_save_t>=15.:self.playtime_save_t=0.;self.save()
  self.tackle_cd=max(0.,self.tackle_cd-dt);self.dribble_cd=max(0.,self.dribble_cd-dt);self.slide_t=max(0.,self.slide_t-dt);self.dribble_t=max(0.,self.dribble_t-dt);self.gk_action_t=max(0.,getattr(self,"gk_action_t",0.)-dt);self.emote_t=max(0.,getattr(self,"emote_t",0.)-dt)
  for actor in self.ps:
   actor.ai_tackle_t=max(0.,actor.ai_tackle_t-dt);actor.ai_tackle_cd=max(0.,actor.ai_tackle_cd-dt);actor.ai_dribble_t=max(0.,actor.ai_dribble_t-dt);actor.ai_dribble_cd=max(0.,actor.ai_dribble_cd-dt);actor.ai_shot_cd=max(0.,getattr(actor,"ai_shot_cd",0.)-dt);actor.dribble_guard=max(0.,actor.dribble_guard-dt);actor.leap_t=max(0.,getattr(actor,"leap_t",0.)-dt)
  if self.clock<=0:
   self.finish_normal_match("TEMPO ESGOTADO");return
  if self.charging:self.charge=min(1.2,self.charge+dt)
  p=self.ps[self.active];x,y,strength=self.movement_vector()
  sprint=1.55 if self.key_down("sprint") and p.st>0 and strength>.02 else 1.
  p.st=max(0,min(1,p.st+(-.30 if sprint>1 else .22)*dt))
  target_x=x*225*sprint;target_y=y*225*sprint
  blend=1.-math.exp(-11.*dt)
  p.vx+=(target_x-p.vx)*blend;p.vy+=(target_y-p.vy)*blend
  self.ai(dt)
  if self.setpiece_t>0:return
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
   save_radius=(25 if getattr(keep,"leap_t",0)>0 else 18) if keep.t==1 else (31 if getattr(keep,"leap_t",0)>0 else 23)
   if keeper_dist<save_radius and toward:
    if (not getattr(self,"ranked_game",False) and keep.t==0) or (getattr(self,"ranked_game",False) and keep.t==(0 if self.ranked_side=="a" else 1)):
     self.stats()["saves"]+=1;self.save()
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
     if self.lasttouch is not None and q is not self.lasttouch and q.t==self.lasttouch.t:self.lastpass=self.lasttouch
     self.lasttouch=q
     if getattr(self,"ranked_game",False):self.ranked_last_touch_side="a" if q.t==0 else "b"
  # Gol s? vale quando a bola inteira cruza a linha entre as traves.
  ball_radius=9.
  goal_y_min=242.+ball_radius;goal_y_max=408.-ball_radius
  if not getattr(self,"ranked_game",False) or self.ranked_side=="a":
   if b["x"]<25. and goal_y_min<=b["y"]<=goal_y_max:self.goal(1)
   elif b["x"]>975. and goal_y_min<=b["y"]<=goal_y_max:self.goal(0)
   elif b["x"]<25. or b["x"]>975.:
    attacking=1 if b["x"]<65 else 0;defender=1-attacking
    last_team=(0 if self.ranked_last_touch_side=="a" else 1) if getattr(self,"ranked_game",False) else (self.lasttouch.t if self.lasttouch is not None else None)
    if last_team==defender:
     cx=918 if attacking==0 else 82;cy=96 if b["y"]<325 else 554
     self.restart_set_piece("ESCANTEIO",attacking,cx,cy)
    else:
     gx=105 if defender==0 else 895
     self.restart_set_piece("TIRO DE META",defender,gx,325)
  self.toast_t=max(0,self.toast_t-dt)
 def draw(self):
  c=self.c;c.delete("all")
  if "pitch" in self.img:c.create_image(0,0,image=self.img["pitch"],anchor="nw")
  else:c.create_rectangle(0,0,W,H,fill="#287b45",outline="")
  if getattr(self,"field_texture_img",None):c.create_image(0,0,image=self.field_texture_img,anchor="nw")
  # Torcida e redes sao sprites estaticos: apenas duas imagens por quadro.
  if getattr(self,"crowd_img",None):c.create_image(0,0,image=self.crowd_img,anchor="nw")
  if getattr(self,"goal_img",None):c.create_image(0,0,image=self.goal_img,anchor="nw")
  # The supplied usar3 texture already contains the complete pitch markings.
  # As traves e areas de gol ja estao na textura pitch.png; nao cobrir com blocos.
  for q in sorted(self.ps,key=lambda a:a.y):
   # Sombra suave sob cada atleta melhora leitura de profundidade no gramado.
   shadow_w=13+min(5,math.hypot(q.vx,q.vy)/90)
   c.create_oval(q.x-shadow_w,q.y+12,q.x+shadow_w,q.y+19,fill="#10291c",outline="")
   moving=math.hypot(q.vx,q.vy)>22
   frame=int(self.anim_t*15)%4 if moving else 0
   bob=math.sin(self.anim_t*13+q.r*1.7)*2.2 if moving else 0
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
   if q is self.ps[self.active] or (self.goal_t>0 and q is getattr(self,"celebration_player",None)):
    prof=self.profile()
    self.draw_match_avatar(q,prof,self.anim_t*16+q.r*1.7)
   else:
    frames=self.img.get("blue_frames" if q.t==0 else "red_frames")
    if frames:c.create_image(q.x,q.y-2,image=frames[frame if moving else 0])
    else:self.draw_match_avatar(q,{},self.anim_t*16+q.r*1.7)
   if q.gk and getattr(q,"leap_t",0)>0:
    direction=1 if q.t==0 else -1
    lift=12+int(10*math.sin((q.leap_t/.78)*math.pi))
    c.create_oval(q.x-29,q.y-18-lift,q.x+29,q.y+18-lift,outline="#8cecff",width=3)
    c.create_line(q.x-direction*9,q.y-3-lift,q.x+direction*25,q.y-15-lift,fill="#f5e6a2",width=7,capstyle="round")
    c.create_line(q.x-direction*9,q.y+3-lift,q.x+direction*25,q.y+15-lift,fill="#f5e6a2",width=7,capstyle="round")
   if q is self.ps[self.active] and getattr(self,"is_goalkeeper",False) and self.gk_action_t>0:
    dx,dy=q.x,q.y
    c.create_line(dx-12,dy-5,dx-25,dy-15,fill="#f4e8a0",width=5,capstyle="round")
    c.create_line(dx+12,dy-5,dx+25,dy-15,fill="#f4e8a0",width=5,capstyle="round")
    c.create_oval(dx-25,dy-27,dx+25,dy+24,outline="#7ce7ff",width=3)
   if q is self.ps[self.active] and getattr(self,"emote_t",0)>0:
    c.create_line(q.x-8,q.y-8,q.x-19,q.y-23,fill="#fff09a",width=4,capstyle="round")
    c.create_line(q.x+8,q.y-8,q.x+19,q.y-23,fill="#fff09a",width=4,capstyle="round")
    c.create_text(q.x,q.y-43,text="✦",font=("Arial",17,"bold"),fill="#fff09a")
   if q is self.ps[self.active] and self.dribble_t>0:
    self.draw_dribble_animation(q,self.dribble_style,1-self.dribble_t/.72)
   elif q.ai_dribble_t>0:
    self.draw_dribble_animation(q,q.ai_style,1-q.ai_dribble_t/.62)
   if q.gk:c.create_oval(q.x-5,q.y-5,q.x+5,q.y+5,outline="#f0d44d",width=2)
   if self.goal_t>0 and getattr(self,"celebration_player",None) is q:
    self.draw_celebration(q,self.celebration_name,getattr(self,"celebration_t",0.0))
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
  ball_speed=math.hypot(b["vx"],b["vy"])
  if ball_speed>150 and not b["o"]:
   trail_len=min(34,ball_speed*.055);trail_x=b["x"]-b["vx"]/ball_speed*trail_len;trail_y=b["y"]-b["vy"]/ball_speed*trail_len
   c.create_line(trail_x,trail_y,b["x"],b["y"],fill="#d8f4a0",width=3,capstyle="round")
  c.create_oval(b["x"]-9,b["y"]+7,b["x"]+9,b["y"]+12,fill="#10291c",outline="")
  balls=self.img.get("balls")
  if balls:c.create_image(b["x"],b["y"],image=balls[int(self.anim_t*16)%4] if math.hypot(b["vx"],b["vy"])>25 else balls[0])
  elif "ball" in self.img:c.create_image(b["x"],b["y"],image=self.img["ball"])
  else:c.create_oval(b["x"]-9,b["y"]-9,b["x"]+9,b["y"]+9,fill="white")
  self.draw_particles()
  c.create_rectangle(0,0,W,67,fill="#101a17",outline="#b1ce77",width=2)
  if self.team_imgs.get(self.blue.get()):c.create_image(24,32,image=self.team_imgs[self.blue.get()])
  c.create_text(54,25,text=self.blue.get().upper(),anchor="w",font=("Arial",12,"bold"),fill="#70c4ff")
  c.create_text(500,25,text=f"{self.score[0]}  -  {self.score[1]}",font=("Arial",23,"bold"),fill="white")
  c.create_text(946,25,text=self.red.get().upper(),anchor="e",font=("Arial",12,"bold"),fill="#ff8585")
  if self.settings.get("show_fps",True):
   c.create_text(500,10,text=f"FPS {self.fps:.0f}  |  PING {self.ping_ms:.0f} ms" if self.ping_ms is not None else f"FPS {self.fps:.0f}  |  PING --",font=("Arial",8,"bold"),fill="#9fffd0")
  else:
   c.create_text(500,10,text=f"PING {self.ping_ms:.0f} ms" if self.ping_ms is not None else "PING --",font=("Arial",8,"bold"),fill="#9fffd0")
  if self.team_imgs.get(self.red.get()):c.create_image(976,32,image=self.team_imgs[self.red.get()])
  c.create_text(500,52,text=f"{int(self.clock//60):02d}:{int(self.clock%60):02d}",font=("Arial",11,"bold"),fill="#e1f2bf")
  stamina=self.ps[self.active].st
  c.create_text(22,582,text="STAMINA",anchor="w",font=("Arial",9,"bold"),fill="#f3f5ff")
  c.create_rectangle(22,590,222,607,fill="#17243a",outline="#d8e8f5",width=1)
  stamina_color="#76ed9b" if stamina>.35 else "#ffcc67" if stamina>.15 else "#ff6d75"
  c.create_rectangle(24,592,24+196*stamina,605,fill=stamina_color,outline="")
  c.create_text(232,598,text=f"{int(stamina*100)}%"+("  SPRINT" if getattr(self,"sprint_toggle",False) else ""),anchor="w",font=("Arial",9,"bold"),fill=stamina_color)
  c.create_rectangle(0,610,W,650,fill="#101a17",outline="#8da85f")
  c.create_text(350,630,text="WASD MOVER  •  CLIQUE: CHUTE  •  DIREITO: PASSE  •  E CARRINHO  •  Q DRIBLE  •  GOL: WASD ANDAR / X COMEMORAR",font=("Arial",8,"bold"),fill="#e2f1d0",anchor="w")
  c.create_rectangle(810,565,980,605,fill="#ffe17b" if getattr(self,"user_is_goalkeeper",False) else "#7ce7ff",outline="#f3ffc0",width=3)
  c.create_text(895,585,text="VOLTAR A JOGADOR" if getattr(self,"user_is_goalkeeper",False) else "PEDIR A BOLA  [C]",font=("Arial",9,"bold"),fill="#142016")
  ttxt=f"E CARRINHO {self.tackle_cd:.1f}s" if self.tackle_cd>0 else "E CARRINHO OK"
  dtxt=f"Q DRIBLE {self.dribble_cd:.1f}s" if self.dribble_cd>0 else "Q DRIBLE OK"
  c.create_text(965,621,text=ttxt,font=("Arial",9,"bold"),fill="#ffcf69" if self.tackle_cd>0 else "#c8f27a",anchor="e")
  c.create_text(965,640,text=dtxt,font=("Arial",9,"bold"),fill="#ffcf69" if self.dribble_cd>0 else "#c8f27a",anchor="e")
  if self.charging:c.create_rectangle(420,585,580,596,fill="#253c2c",outline="white");c.create_rectangle(422,587,422+min(156,self.charge/1.2*156),594,fill="#7ce7ff",outline="")
  if self.goal_t>8.6:
   pulse=1+0.035*math.sin(self.anim_t*13)
   # Texto do gol fica no topo e some rapidamente; a comemoração continua por 10s.
   c.create_rectangle(270,70,730,133,fill="#07130c",outline="#e3f47c",width=3)
   c.create_rectangle(277,76,723,127,outline="#5b824a",width=1)
   c.create_text(500,91,text="GOOOOOOL!",font=("Arial",int(24*pulse),"bold"),fill="#f2ff9b")
   team=self.blue.get() if self.goal_team==0 else self.red.get()
   icon=self.team_imgs.get(team)
   if icon:c.create_image(303,113,image=icon)
   c.create_text(500,114,text=("DE "+self.goal_scorer.upper()) if self.goal_team==0 else ("GOL DO "+team.upper()),font=("Arial",10,"bold"),fill="white")
   c.create_text(690,114,text=f"{self.score[0]} x {self.score[1]}",font=("Arial",11,"bold"),fill="#7ce7ff")
  if getattr(self,"ranked_game",False):
   c.create_rectangle(300,2,700,20,fill="#101a2b",outline="#7ce7ff",width=1)
   ping_label=f"PING {self.ping_ms:.0f} ms" if self.ping_ms is not None else "PING --"
   sync_value=getattr(self,"_ranked_sync_ms",None);sync_label=f"SYNC {sync_value:.0f} ms" if sync_value is not None else "SYNC --"
   c.create_text(500,11,text=f"{ping_label}  |  {sync_label}  |  RANQUEADA 1V1",font=("Arial",8,"bold"),fill="#9fffd0")
   c.create_rectangle(810,565,980,605,fill="#354978",outline="#7ce7ff",width=3)
   c.create_text(895,585,text="CHAT / EMOJIS",font=("Arial",9,"bold"),fill="white")
  if self.paused:self.draw_pause_menu()
  if self.toast_t and self.goal_t<=0:c.create_text(500,110,text=self.toast,font=("Arial",25,"bold"),fill="#f4ffb5")
 def update_discord_presence(self):
  rpc=getattr(self,"discord_presence",None)
  if not rpc:return
  now=time.time()
  if self.cloud_token and now>=getattr(self,"_discord_rank_refresh_at",0):
   self._discord_rank_refresh_at=now+60
   def got_rank(data,err):
    if not err and isinstance(data,dict):
     self.discord_rank_data=data.get("rank") or {}
     self.update_discord_presence()
   self.cloud_async("GET","/me",callback=got_rank)
  rank=getattr(self,"discord_rank_data",{}) or {}
  tier=str(rank.get("tier","Bronze"))
  division=str(rank.get("division","I"))
  points=max(0,int(rank.get("points",0) or 0))
  rank_key="rank_"+tier.lower().replace("á","a").replace("ã","a")
  next_points=(points//100+1)*100 if points<1800 else None
  if next_points is None:progress=f"{points} pontos • patente máxima"
  else:
   next_division={0:"I",1:"II",2:"III"}.get((points//100+1)%3,"I")
   next_tier=tier
   if (points//100+1)//3 > (points//100)//3:
    tiers=["Bronze","Prata","Ouro","Platina","Diamante","Elite"]
    next_tier=tiers[min(5,tiers.index(tier)+1)] if tier in tiers else tier
    next_division="I"
   progress=f"{points} pontos • +{next_points-points} para {next_tier} {next_division}"
  if getattr(self,"ranked_game",False) and self.running:
   details=f"Ranqueada • {tier} {division}"
   state=progress
  elif self.running:
   if self.goal_t>0:details="Comemorando um gol";state=f"{self.score[0]} x {self.score[1]} • Supercopa Pixel"
   else:
    details="Jogando uma partida"
    try:state=f"{self.blue.get()} {self.score[0]} x {self.score[1]} {self.red.get()}"
    except Exception:state="Partida em andamento"
  else:
   screen=getattr(self,"screen","login")
   labels={"login":("Na tela inicial","Entrando no Supercopa Pixel"),"lobby":("No lobby","Preparando para jogar"),"online":("Na Central Online","Procurando jogadores e squads"),"profile":("Visualizando perfil","Supercopa Pixel"),"shop":("Na loja","Personalizando o jogador"),"customize":("Personalizando jogador","Supercopa Pixel"),"ranked":(f"Ranqueada • {tier} {division}",progress)}
   details,state=labels.get(screen,("No Supercopa Pixel","No menu"))
  activity=(details,state,rank_key,f"{tier} {division} • {points} pontos")
  if getattr(self,"discord_last_activity",None)!=activity:
   self.discord_last_activity=activity
   rpc.set_activity(details,state,rank_key,f"{tier} {division} • {points} pontos")
 def tick(self):
  # O ciclo de alta frequência roda somente durante uma partida ativa.
  # Lobby, menus e pausa usam 30 FPS: a interface não precisa ser redesenhada
  # 120/240 vezes por segundo e continua livre para responder aos cliques.
  now=time.perf_counter();raw_dt=max(0.000001,now-self.last);dt=min(.04,raw_dt);self.last=now
  if now>=self._presence_refresh_at:
   self._presence_refresh_at=now+2.0
   self.update_discord_presence()
  in_match=bool(self.running)
  active_match=in_match and not self.paused
  # Resolução de timer de 1 ms somente enquanto a partida está rodando.
  # Lobby/menus/pausa devolvem o timer padrão ao Windows para poupar CPU.
  if os.name=="nt":
   if active_match and not self.timer_resolution_active:
    try:self.timer_resolution_active=ctypes.windll.winmm.timeBeginPeriod(1)==0
    except Exception:pass
   elif not active_match and self.timer_resolution_active:
    try:ctypes.windll.winmm.timeEndPeriod(1)
    except Exception:pass
    self.timer_resolution_active=False
  if active_match:
   try:self.controller_poll()
   except Exception as e:print("Controller input:",e)
   self.fps_frames+=1
   elapsed=now-self.fps_stamp
   if elapsed>=.5:
    instant=self.fps_frames/elapsed
    self.fps=instant if self.fps<=0 else self.fps*.65+instant*.35
    self.fps_frames=0;self.fps_stamp=now
   self.update_particles(dt)
   if self.settings.get("particles",True) and not self.settings.get("reduce_motion",False) and random.random()<.18 and getattr(self,"ps",None):
    actor=self.ps[self.active]
    if math.hypot(actor.vx,actor.vy)>180:self.spawn_particles(actor.x,actor.y+12,2)
   if getattr(self,"ranked_game",False):
    self.update_ranked(dt)
    if self.running:self.draw()
   else:
    self.update(dt)
    # finish_normal_match() muda a tela para o resultado durante update().
    # Não redesenhe o campo por cima dos botões no mesmo quadro.
    if self.running:self.draw()
  elif in_match:
   # Continua desenhando o menu de pausa, mas sem simular ou consultar controle.
   self.draw()
  if now>=getattr(self,"_presence_refresh_at",0.0):
   self._presence_refresh_at=now+1.0
   self.update_discord_presence()
  if active_match:
   limit=self.settings.get("target_fps","Ilimitado")
   finished=time.perf_counter()
   delay,self._next_frame_at,self._scheduled_fps=calculate_frame_schedule(
    limit,now,finished,getattr(self,"_next_frame_at",0.0),getattr(self,"_scheduled_fps",None))
   # after(1) cede o controle ao Windows/Tk em vez de criar um loop ocupado.
   if self._scheduled_fps == "max":delay=1
   else:delay=max(1,delay)
  else:
   delay=33
   self._next_frame_at=0.0;self._scheduled_fps="menu"
  self.root.after(delay,self.tick)
if __name__=="__main__":
 root=tk.Tk();game=Game(root)
 root.protocol("WM_DELETE_WINDOW",lambda:(game.shutdown(),root.destroy()))
 root.after(3500, lambda: schedule_auto_update(root, GAME_VERSION))
 root.mainloop()

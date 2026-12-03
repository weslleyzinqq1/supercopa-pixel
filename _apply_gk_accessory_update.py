from pathlib import Path
p=Path(r"C:\Users\Don Renato\Desktop\Supercopa Pixel Jogo\supercopa_pixel.py")
s=p.read_text(encoding="utf-8")
# Match-only accessory placement: anchors are relative to the small on-pitch avatar, not the large wardrobe preview.
needle=' def draw_match_avatar(self,q,moving,phase):\n'
insert=''' def draw_match_accessory(self,q,icon,name,angle,bob=0):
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
'''
if insert not in s:s=s.replace(needle,insert+needle)
# Replace old oversized accessory drawing in match avatar.
s=s.replace('''  if prof and self.accessory_slot(acc)=="back":
   self.draw_accessory(q.x,q.y,acc,acc_icon,angle,"match")
''','')
s=s.replace('''   if self.accessory_slot(acc)!="back":
    self.draw_accessory(q.x,q.y-7-bob,acc,acc_icon,angle,"match")
''','''   self.draw_match_accessory(q,acc_icon,acc,angle,bob)
''')
# Match selection role selector.
s=s.replace('''  self.blue=tk.StringVar(value="Flamengo");self.red=tk.StringVar(value="Palmeiras")
''','''  self.blue=tk.StringVar(value="Flamengo");self.red=tk.StringVar(value="Palmeiras")
  self.play_role=tk.StringVar(value="Jogador de linha")
''')
s=s.replace('''  c.create_text(500,360,text="Ganhe moedas e XP jogando. Cada gol vale progresso no Passe!",font=("Arial",11),fill="#b8c6e8")
  c.create_window(500,450,window=self.btn("▶ COMEÇAR PARTIDA",self.start),width=260,height=48)
''','''  c.create_text(500,330,text="SUA POSIÇÃO",font=("Arial",11,"bold"),fill="#9b8cff")
  tk.OptionMenu(self.root,self.play_role,"Jogador de linha","Goleiro").place(x=410,y=345,width=180,height=34)
  c.create_text(500,400,text="Ganhe moedas e XP jogando. Cada gol vale progresso no Passe!",font=("Arial",11),fill="#b8c6e8")
  c.create_window(500,465,window=self.btn("▶ COMEÇAR PARTIDA",self.start),width=260,height=48)
''')
s=s.replace('''  self.active=3;self.ball={"x":474.,"y":245.,"vx":0.,"vy":0.,"o":self.ps[3]};''','''  self.is_goalkeeper=getattr(self,"play_role",None) is not None and self.play_role.get()=="Goleiro"
  self.active=0 if self.is_goalkeeper else 3
  self.gk_action_t=0.;self.gk_action="";self.emote_t=0.
  self.ball={"x":474.,"y":245.,"vx":0.,"vy":0.,"o":self.ps[3]};''')
# Controls are role-sensitive; X triggers a visible animation.
s=s.replace('''  elif k=="e" and self.running:self.tackle()
  elif k=="q" and self.running:self.dribble()
  elif k=="c" and self.running and not self.paused:self.request_ball()
''','''  elif k=="e" and self.running and not self.paused:
   self.goalkeeper_action("dive") if self.is_goalkeeper else self.tackle()
  elif k=="q" and self.running and not self.paused:
   self.goalkeeper_action("rush") if self.is_goalkeeper else self.dribble()
  elif k=="x" and self.running and not self.paused:
   self.emote_t=0.85;self.toast="✦ ANIMAÇÃO!";self.toast_t=.65
  elif k=="c" and self.running and not self.paused:self.request_ball()
''')
# Goalkeeper action implementation before aim.
needle=' def aim(self,p):\n'
insert=''' def goalkeeper_action(self,kind):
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
'''
if insert not in s:s=s.replace(needle,insert+needle)
# Do not switch away from goalkeeper when this role is selected.
s=s.replace(''' def switch(self):
  opts=[p for p in self.ps if p.t==0 and not p.gk];self.active=self.ps.index(min(opts,key=lambda p:math.hypot(p.x-self.ball["x"],p.y-self.ball["y"])))
''',''' def switch(self):
  if getattr(self,"is_goalkeeper",False):return
  opts=[p for p in self.ps if p.t==0 and not p.gk];self.active=self.ps.index(min(opts,key=lambda p:math.hypot(p.x-self.ball["x"],p.y-self.ball["y"])))
''')
# Update animation timers.
s=s.replace('''self.dribble_t=max(0.,self.dribble_t-dt)
''','''self.dribble_t=max(0.,self.dribble_t-dt);self.gk_action_t=max(0.,getattr(self,"gk_action_t",0.)-dt);self.emote_t=max(0.,getattr(self,"emote_t",0.)-dt)
''')
# Goal easier for human: slightly less keeper reach, slightly slower keeper reaction and a little wider scoring window.
s=s.replace('speed=265 if attacking else 205','speed=245 if attacking else 195')
s=s.replace('if keeper_dist<34 and toward:','if keeper_dist<28 and toward:')
s=s.replace('abs(b["y"]-325)<70','abs(b["y"]-325)<78')
# Bots a little more assertive, modestly better chance to win a tackle (45% success).
s=s.replace('tx,ty=o.x,o.y;speed=285','tx,ty=o.x,o.y;speed=295')
s=s.replace('if random.random()>=0.60:','if random.random()>=0.55:')
# Add goalie and animation visual cues after avatar is drawn.
s=s.replace('''   self.draw_match_avatar(q,prof,self.anim_t*13+q.r*1.7)
   if q is self.ps[self.active] and self.dribble_t>0:
''','''   self.draw_match_avatar(q,prof,self.anim_t*13+q.r*1.7)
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
''')
# Update help footer according to selected role.
s=s.replace('''  c.create_text(350,630,text="WASD MOVER  •  CLIQUE: CHUTE  •  DIREITO: PASSE  •  E CARRINHO  •  Q DRIBLE  •  SHIFT CORRER",font=("Arial",8,"bold"),fill="#e2f1d0",anchor="w")
''','''  helptext=("GOLEIRO: WASD MOVER • Q AVANÇAR • E MERGULHO • X ANIMAÇÃO • DIREITO: REPOSIÇÃO" if getattr(self,"is_goalkeeper",False) else "WASD MOVER • CLIQUE: CHUTE • DIREITO: PASSE • E CARRINHO • Q DRIBLE • X ANIMAÇÃO • SHIFT CORRER")
  c.create_text(350,630,text=helptext,font=("Arial",8,"bold"),fill="#e2f1d0",anchor="w")
''')
p.write_text(s,encoding="utf-8")
print("patched",len(s.splitlines()),"lines")

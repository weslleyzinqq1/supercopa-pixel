from pathlib import Path
p=Path(r"C:\Users\Don Renato\Desktop\Supercopa Pixel Jogo\supercopa_pixel.py")
s=p.read_text(encoding="utf-8")
s=s.replace(''' def down(self,e):
  k=e.keysym.lower();self.keys.add(k)
''',''' def down(self,e):
  k=e.keysym.lower();was_down=k in self.keys;self.keys.add(k)
  if k in ("shift_l","shift_r") and not was_down and self.running and not self.paused:
   self.sprint_toggle=not getattr(self,"sprint_toggle",False)
   self.toast="CORRIDA LIGADA" if self.sprint_toggle else "CORRIDA DESLIGADA";self.toast_t=.65
''')
s=s.replace('''  self.gk_action_t=0.;self.gk_action="";self.emote_t=0.
''','''  self.gk_action_t=0.;self.gk_action="";self.emote_t=0.;self.sprint_toggle=False
  for q in self.ps:q.leap_t=0.;q.dive_dir=(0.,0.)
''')
s=s.replace('''  sprint=1.5 if ("shift_l" in self.keys or "shift_r" in self.keys) and p.st>0 else 1;p.st=max(0,min(1,p.st+(-.25 if sprint>1 else .12)*dt))
''','''  sprint=1.48 if getattr(self,"sprint_toggle",False) and p.st>0 and (x or y) else 1
  p.st=max(0,min(1,p.st+(-.22 if sprint>1 else .16)*dt))
  if p.st<=0:self.sprint_toggle=False
''')
s=s.replace('''  self.clock-=dt;self.anim_t+=dt;self.goal_t=max(0.,self.goal_t-dt);''','''  self.clock-=dt;self.anim_t+=dt;self.goal_t=max(0.,self.goal_t-dt);''')
s=s.replace('''actor.dribble_guard=max(0.,actor.dribble_guard-dt)
''','''actor.dribble_guard=max(0.,actor.dribble_guard-dt);actor.leap_t=max(0.,getattr(actor,"leap_t",0.)-dt)
''')
# Replace keeper AI positioning branch with reactive dive logic when an actual shot travels toward its goal.
old='''   if p.gk:
    # Posicionamento e antecipacao de chute dentro da pequena area.
    goal_x=105 if p.t==0 else 895
    attacking=(b["vx"]< -35 if p.t==0 else b["vx"]>35)
    own_half=(b["x"]<500 if p.t==0 else b["x"]>500)
    tx=goal_x+(max(-18,min(18,(b["x"]-goal_x)*.10)) if own_half else 0)
    predicted_y=b["y"]
    if attacking and abs(b["vx"])>1:
     travel=abs((goal_x-b["x"])/b["vx"])
     predicted_y+=b["vy"]*min(.42,travel)
    ty=max(245,min(405,predicted_y));speed=245 if attacking else 195
'''
new='''   if p.gk:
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
      p.leap_t=.58;p.dive_dir=(0.,1. if predicted_y>p.y else -1.)
     if getattr(p,"leap_t",0)>0:
      tx=goal_x+(18 if p.t==0 else -18);ty=predicted_y;speed=365
     else:ty=max(245,min(405,predicted_y));speed=255
    else:
     ty=max(245,min(405,predicted_y));speed=225 if own_half else 170
'''
if old not in s: print("keeper block not found")
else:s=s.replace(old,new)
# More reach only while keeper is visibly diving; standing keeper remains as before.
s=s.replace('''   if keeper_dist<28 and toward:
''','''   save_radius=39 if getattr(keep,"leap_t",0)>0 else 28
   if keeper_dist<save_radius and toward:
''')
# Draw a stamina gauge on the field HUD.
anchor='''  c.create_text(500,52,text=f"{int(self.clock//60):02d}:{int(self.clock%60):02d}",font=("Arial",11,"bold"),fill="#e1f2bf")
'''
insert='''  c.create_text(500,52,text=f"{int(self.clock//60):02d}:{int(self.clock%60):02d}",font=("Arial",11,"bold"),fill="#e1f2bf")
  stamina=self.ps[self.active].st
  c.create_text(22,582,text="STAMINA",anchor="w",font=("Arial",9,"bold"),fill="#f3f5ff")
  c.create_rectangle(22,590,222,607,fill="#17243a",outline="#d8e8f5",width=1)
  stamina_color="#76ed9b" if stamina>.35 else "#ffcc67" if stamina>.15 else "#ff6d75"
  c.create_rectangle(24,592,24+196*stamina,605,fill=stamina_color,outline="")
  c.create_text(232,598,text=f"{int(stamina*100)}%"+("  SPRINT" if getattr(self,"sprint_toggle",False) else ""),anchor="w",font=("Arial",9,"bold"),fill=stamina_color)
'''
if anchor not in s: print("hud anchor not found")
else:s=s.replace(anchor,insert)
s=s.replace('''SHIFT CORRER",font=("Arial",8,''','''SHIFT ALTERNAR CORRIDA",font=("Arial",8,''')
# Add visual leap pose for AI keepers after the normal avatar rendering.
anchor='''   self.draw_match_avatar(q,prof,self.anim_t*13+q.r*1.7)
'''
insert='''   self.draw_match_avatar(q,prof,self.anim_t*13+q.r*1.7)
   if q.gk and getattr(q,"leap_t",0)>0:
    direction=1 if q.t==0 else -1
    c.create_oval(q.x-24,q.y-13,q.x+24,q.y+13,outline="#8cecff",width=3)
    c.create_line(q.x-direction*7,q.y-3,q.x+direction*20,q.y-12,fill="#f5e6a2",width=6,capstyle="round")
    c.create_line(q.x-direction*7,q.y+3,q.x+direction*20,q.y+12,fill="#f5e6a2",width=6,capstyle="round")
'''
s=s.replace(anchor,insert)
p.write_text(s,encoding="utf-8")
print("patched",len(s.splitlines()))

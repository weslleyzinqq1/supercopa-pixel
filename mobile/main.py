# -*- coding: utf-8 -*-
"""Supercopa Pixel Mobile - Android client."""
import os, json, math, random, time, threading, urllib.request, urllib.error, urllib.parse
from pathlib import Path

from kivy.config import Config
Config.set("graphics", "maxfps", "0")
Config.set("graphics", "vsync", "0")
Config.set("graphics", "multisamples", "0")
Config.set("input", "mouse", "mouse,multitouch_on_demand")
from kivy.app import App
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.audio import SoundLoader
from kivy.graphics import Color, Rectangle, Ellipse, Line, RoundedRectangle, PushMatrix, PopMatrix, Scale
from kivy.graphics.texture import Texture
from kivy.uix.screenmanager import ScreenManager, Screen, FadeTransition
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.popup import Popup
from kivy.uix.switch import Switch
from kivy.metrics import dp
from kivy.utils import platform
from kivy.core.window import Window

MOBILE_VERSION = "1.0.4"
API_DEFAULT = "https://supercopa-pixel.fly.dev"
BASE = Path(__file__).parent
ASSETS = BASE / "assets"

def ui_button(text, callback, height=dp(48), color=(0.15,0.85,1,1)):
    b = Button(text=text, size_hint_y=None, height=height, background_normal="", background_color=(0.10,0.16,0.30,1), color=color, bold=True, font_size="15sp")
    b.bind(on_release=lambda *_: callback())
    return b

def label(text, size=16, color=(0.88,0.94,1,1), height=None):
    return Label(text=text, font_size=str(size)+"sp", color=color, size_hint_y=None, height=height or dp(30), halign="left", valign="middle")

class Api:
    def __init__(self, app):
        self.app=app
        self.url=API_DEFAULT
        self.token=""
        self.username=""
        self.lock=threading.Lock()
    def request(self, method, path, data=None):
        body=None if data is None else json.dumps(data,ensure_ascii=False).encode("utf-8")
        headers={"Content-Type":"application/json"}
        if self.token: headers["Authorization"]="Bearer "+self.token
        req=urllib.request.Request(self.url+path,data=body,headers=headers,method=method)
        try:
            with urllib.request.urlopen(req,timeout=12) as res:
                raw=res.read()
                return json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as e:
            try: msg=json.loads(e.read().decode("utf-8")).get("detail",str(e))
            except Exception: msg=str(e)
            raise RuntimeError(msg)
    def async_request(self, method, path, data, callback):
        def run():
            try: result=self.request(method,path,data); error=None
            except Exception as e: result=None; error=str(e)
            Clock.schedule_once(lambda dt: callback(result,error),0)
        threading.Thread(target=run,daemon=True).start()

class Match:
    def __init__(self, app):
        self.app=app
        self.players=[]
        self.ball=[500.,325.,0.,0.,-1]
        self.score=[0,0]
        self.remaining=180.
        self.elapsed=0.
        self.goal_pause=0.
        self.active=3
        self.move=[0.,0.]
        self.sprint=False
        self.charge=0.
        self.charging=False
        self.cooldowns={"tackle":0.,"dribble":0.}
        self.particles=[]
        self.last_save=0.
        self.last_touch=3
        self.last_pass=-1
        self.setpiece_t=0.;self.setpiece_kind="";self.setpiece_team=0;self.ai_foul_cd=0.
        self.aim_point=None;self.emote=0.
        self.paused=False
        self.new_game()
    def new_game(self):
        spots=[[(105,325),(280,205),(280,445),(455,245),(455,405)],[(895,325),(720,205),(720,445),(545,245),(545,405)]]
        self.players=[]
        for team in (0,1):
            for role,(x,y) in enumerate(spots[team]):
                self.players.append({"x":float(x),"y":float(y),"vx":0.,"vy":0.,"team":team,"role":role,"stamina":1.})
        self.ball=[474.,245.,0.,0.,3]
        self.score=[0,0];self.remaining=180.;self.goal_pause=0.;self.active=0 if getattr(self.app,"play_role","Jogador de linha")=="Goleiro" else 3
        self.goal_kick_return_active=self.active
        self.last_touch=3;self.last_pass=-1;self.cooldowns={"tackle":0.,"dribble":0.}
        self.sprint=False;self.charge=0.;self.charging=False
        self.setpiece_t=0.;self.setpiece_kind="";self.setpiece_team=0;self.ai_foul_cd=0.
    def kick(self, dx,dy,power):
        p=self.players[self.active];n=math.hypot(dx,dy) or 1.;dx/=n;dy/=n
        self.ball=[p["x"]+dx*24,p["y"]+dy*24,dx*power,dy*power,-1]
        self.last_touch=self.active
    def restart_set_piece(self,kind,team,x,y):
        if kind=="TIRO DE META":kicker=team*5
        elif kind=="PENALTI":kicker=team*5+3
        else:
            options=[i for i,q in enumerate(self.players) if q["team"]==team and q["role"]!=0]
            kicker=min(options,key=lambda i:math.hypot(self.players[i]["x"]-x,self.players[i]["y"]-y)) if options else team*5+3
        for q in self.players:q["vx"]=q["vy"]=0.
        player=self.players[kicker];player["x"]=float(x);player["y"]=float(y)
        self.ball=[float(x),float(y),0.,0.,kicker]
        self.last_touch=kicker;self.last_pass=-1
        self.setpiece_t=1.15;self.setpiece_kind=kind;self.setpiece_team=team
        self.move=[0.,0.];self.sprint=False
        if team==0:
            self.goal_kick_return_active=self.active
            self.active=kicker
        self.app.play_sfx("whistle");self.app.vibrate(65)
    def clear_goalkeeper_ball(self,kicker):
        keeper=self.players[kicker];direction=1 if keeper["team"]==0 else -1
        target_y=max(110,min(540,keeper["y"]+random.uniform(-105,105)))
        dx=direction;dy=(target_y-keeper["y"])/max(1.,abs(target_y-keeper["y"])+150.)
        n=math.hypot(dx,dy) or 1.;dx/=n;dy/=n
        self.ball=[keeper["x"]+dx*30,keeper["y"]+dy*20,dx*560,dy*560,-1]
        self.last_touch=kicker;self.last_pass=-1
        if keeper["team"]==0 and self.app.play_role!="Goleiro":
            self.active=getattr(self,"goal_kick_return_active",3)
        self.setpiece_kind=""
        self.app.play_sfx("kick")
    def shoot(self):
        p=self.players[self.active]
        if self.ball[4]!=self.active and math.hypot(p["x"]-self.ball[0],p["y"]-self.ball[1])>65:return
        power=360+min(1.5,self.charge)*210
        if self.aim_point:
            dx=self.aim_point[0]-p["x"];dy=self.aim_point[1]-p["y"]
        else:dx=(1 if p["team"]==0 else -1);dy=random.uniform(-.23,.23)
        self.kick(dx,dy,power);self.aim_point=None
        self.app.play_sfx("kick");self.app.vibrate(25)
        self.charging=False;self.charge=0.
    def pass_ball(self):
        p=self.players[self.active]
        if self.ball[4]!=self.active:return
        mates=[(i,q) for i,q in enumerate(self.players) if q["team"]==p["team"] and i!=self.active and q["role"]!=0]
        if not mates:return
        i,q=max(mates,key=lambda z:(z[1]["x"]-p["x"])*(1 if p["team"]==0 else -1))
        self.last_pass=self.active;self.kick(q["x"]-p["x"],q["y"]-p["y"],430);self.app.play_sfx("pass")
    def action(self, name):
        p=self.players[self.active]
        if name=="dribble" and self.cooldowns["dribble"]<=0:
            dx,dy=self.move
            if math.hypot(dx,dy)<.1:dx=1 if p["team"]==0 else -1
            p["vx"]+=dx*390;p["vy"]+=dy*390
            self.ball=[p["x"]+dx*22,p["y"]+dy*15,p["vx"],p["vy"],self.active]
            self.cooldowns["dribble"]=1.1
            prof=self.app.profile;prof["dribbles_done"]=prof.get("dribbles_done",0)+1
            self.app.update_badges();self.app.save_profile()
        elif name=="tackle" and self.cooldowns["tackle"]<=0:
            if p["role"]==0:
                dx=self.ball[0]-p["x"];dy=self.ball[1]-p["y"];n=math.hypot(dx,dy) or 1.
                p["vx"]+=dx/n*560;p["vy"]+=dy/n*560
                if n<48 and self.ball[4]<0:
                    self.ball=[p["x"],p["y"],0.,0.,self.active]
                    if p["team"]==0:self.app.profile["saves"]=self.app.profile.get("saves",0)+1;self.app.update_badges();self.app.save_profile()
            else:
                opponents=[(i,q) for i,q in enumerate(self.players) if q["team"]!=p["team"] and q["role"]!=0]
                if opponents:
                    i,q=min(opponents,key=lambda z:math.hypot(z[1]["x"]-p["x"],z[1]["y"]-p["y"]))
                    dist=math.hypot(q["x"]-p["x"],q["y"]-p["y"])
                    if dist<65:
                        if self.ball[4]==i and dist<46 and random.random()<.18:
                            attacker=q["team"];defender=p["team"];bx,by=self.ball[0],self.ball[1]
                            in_box=(defender==0 and bx<180) or (defender==1 and bx>820)
                            if in_box:self.restart_set_piece("PENALTI",attacker,900 if attacker==0 else 100,325)
                            else:self.restart_set_piece("FALTA",attacker,max(90,min(910,bx)),max(100,min(550,by)))
                        else:self.ball=[q["x"],q["y"],(q["x"]-p["x"])*5,(q["y"]-p["y"])*5,-1]
            self.cooldowns["tackle"]=1.0;self.app.play_sfx("tackle");self.app.vibrate(45)
        elif name=="switch":
            options=[i for i,q in enumerate(self.players) if q["team"]==0 and i!=self.active and q["role"]!=0]
            if options:self.active=min(options,key=lambda i:math.hypot(self.players[i]["x"]-self.ball[0],self.players[i]["y"]-self.ball[1]))
        elif name=="request":
            dx=self.ball[0]-p["x"];dy=self.ball[1]-p["y"];n=math.hypot(dx,dy) or 1.
            p["vx"]+=dx/n*280;p["vy"]+=dy/n*280
            if n<52:self.ball=[p["x"],p["y"],0.,0.,self.active]
        elif name=="celebrate":
            self.emote=1.2;self.app.vibrate(55)
    def goal(self, team):
        self.score[team]+=1;self.goal_pause=10.
        if team==0:
            p=self.app.profile
            if self.last_touch<5:p["goals"]=p.get("goals",0)+1
            if self.last_pass>=0 and self.last_pass!=self.last_touch:p["assists"]=p.get("assists",0)+1
            p["xp"]=p.get("xp",0)+60;p["coins"]=p.get("coins",0)+35;p["level"]=p["xp"]//100+1
            self.app.update_badges();self.app.save_profile()
        self.particles=[(500,325,random.uniform(-260,260),random.uniform(-240,240),1.2) for _ in range(90)] if self.app.settings.get("particles",True) and not self.app.settings.get("reduce_motion",False) else []
        self.app.play_sfx("goal");self.app.vibrate(180)
        self.ball=[500.,325.,0.,0.,-1]
        for q in self.players:
            home=[(105,325),(280,205),(280,445),(455,245),(455,405)][q["role"]]
            q["x"]=home[0] if q["team"]==0 else 1000-home[0];q["y"]=home[1];q["vx"]=q["vy"]=0.
        self.last_touch=3;self.last_pass=-1
    def update(self,dt):
        if self.paused:return
        self.elapsed+=dt;self.emote=max(0.,self.emote-dt)
        if self.setpiece_t>0:
            self.setpiece_t=max(0.,self.setpiece_t-dt)
            if self.setpiece_t>0:return
            # Goleiros controlados pela IA nunca podem prender a bola no tiro de meta.
            if self.setpiece_kind=="TIRO DE META":
                kicker=self.ball[4]
                if kicker>=0 and self.players[kicker]["role"]==0:
                    keeper=self.players[kicker]
                    if keeper["team"]==1 or self.app.play_role!="Goleiro":
                        self.clear_goalkeeper_ball(kicker)
                    else:
                        self.active=kicker
                self.setpiece_kind=""
            return
        if self.goal_pause>0:
            self.goal_pause-=dt
            if self.goal_pause<=0:
                kickoff=8 if self.score[0]>self.score[1] else 3
                self.ball=[500.,325.,0.,0.,kickoff];self.players[kickoff]["x"]=500.;self.players[kickoff]["y"]=325.
                if self.app.play_role=="Goleiro":self.active=0
                else:self.active=3
                self.last_touch=kickoff;self.last_pass=-1
            return
        self.remaining=max(0.,self.remaining-dt)
        self.cooldowns={k:max(0.,v-dt) for k,v in self.cooldowns.items()}
        if self.charging:self.charge=min(1.5,self.charge+dt)
        p=self.players[self.active]
        dx,dy=self.move;n=math.hypot(dx,dy)
        if n>1:dx/=n;dy/=n
        speed=260*(1.35 if self.sprint and p["stamina"]>.04 else 1.)
        if self.sprint and n>.1:p["stamina"]=max(0.,p["stamina"]-dt*.20)
        else:p["stamina"]=min(1.,p["stamina"]+dt*.09)
        p["vx"]+=(dx*speed-p["vx"])*min(1,dt*9)
        p["vy"]+=(dy*speed-p["vy"])*min(1,dt*9)
        p["x"]=max(25,min(975,p["x"]+p["vx"]*dt));p["y"]=max(90,min(560,p["y"]+p["vy"]*dt))
        # Teammates and opponents move with simple football positioning and chase AI.
        for i,q in enumerate(self.players):
            if i==self.active:continue
            if q["role"]==0:
                tx=105 if q["team"]==0 else 895;ty=max(270,min(380,self.ball[1]))
                if (q["team"]==0 and self.ball[0]<500) or (q["team"]==1 and self.ball[0]>500):tx+= (self.ball[0]-tx)*.08
            elif self.ball[4]==i:
                tx=q["x"]+(160 if q["team"]==0 else -160);ty=325
            elif self.ball[4]>=0 and self.players[self.ball[4]]["team"]!=q["team"]:
                carrier=self.players[self.ball[4]];tx,ty=carrier["x"],carrier["y"]
            else:
                tx,ty=self.ball[0],self.ball[1]
                same=[(j,z) for j,z in enumerate(self.players) if z["team"]==q["team"] and z["role"]!=0]
                if same:
                    nearest=min(same,key=lambda z:math.hypot(z[1]["x"]-self.ball[0],z[1]["y"]-self.ball[1]))
                    if nearest[1] is not q:tx=105+q["role"]*75 if q["team"]==0 else 895-q["role"]*75;ty=[325,205,445,245,405][q["role"]]
            vx,vy=tx-q["x"],ty-q["y"];dist=math.hypot(vx,vy) or 1.
            target=190 if q["team"]==1 else 165
            q["vx"]+=(vx/dist*target-q["vx"])*min(1,dt*4);q["vy"]+=(vy/dist*target-q["vy"])*min(1,dt*4)
            q["x"]=max(25,min(975,q["x"]+q["vx"]*dt));q["y"]=max(90,min(560,q["y"]+q["vy"]*dt))
        self.ai_foul_cd=max(0.,self.ai_foul_cd-dt)
        owner=self.ball[4]
        if owner>=0 and self.players[owner]["team"]==0 and self.ai_foul_cd<=0:
            carrier=self.players[owner]
            defenders=[q for q in self.players if q["team"]==1 and q["role"]!=0]
            if defenders:
                nearest=min(defenders,key=lambda q:math.hypot(q["x"]-carrier["x"],q["y"]-carrier["y"]))
                if math.hypot(nearest["x"]-carrier["x"],nearest["y"]-carrier["y"])<34 and random.random()<.10:
                    bx,by=self.ball[0],self.ball[1];self.ai_foul_cd=2.0
                    if bx>820:self.restart_set_piece("PENALTI",0,900,325)
                    else:self.restart_set_piece("FALTA",0,max(90,min(910,bx)),max(100,min(550,by)))
                    return
        bx,by,bvx,bvy,owner=self.ball
        if owner>=0:
            carrier=self.players[owner]
            if owner!=self.active and carrier["role"]==0:
                direction=1 if carrier["team"]==0 else -1
                self.ball=[carrier["x"]+direction*30,carrier["y"],direction*560.,random.uniform(-75,75),-1]
                self.last_touch=owner
            elif owner!=self.active and carrier["role"]!=0 and ((carrier["team"]==0 and carrier["x"]>600) or (carrier["team"]==1 and carrier["x"]<400)):
                direction=1 if carrier["team"]==0 else -1
                self.ball=[carrier["x"]+direction*22,carrier["y"],direction*470,random.uniform(-85,85),-1]
                self.last_touch=owner
            elif owner==self.active or carrier["role"]!=0:
                self.ball=[carrier["x"]+(22 if carrier["team"]==0 else -22),carrier["y"],carrier["vx"],carrier["vy"],owner]
            else:self.ball=[carrier["x"],carrier["y"]+15,0.,0.,owner]
        else:
            bx+=bvx*dt;by+=bvy*dt;bvx*=max(0,1-dt*1.5);bvy*=max(0,1-dt*1.5)
            if by<82 or by>568:bvy=-bvy*.75;by=max(82,min(568,by))
            # keeper and outfielders can claim a loose ball.
            nearest=min(range(10),key=lambda i:math.hypot(self.players[i]["x"]-bx,self.players[i]["y"]-by))
            q=self.players[nearest]
            if math.hypot(q["x"]-bx,q["y"]-by)<23 and math.hypot(bvx,bvy)<460:
                if q["role"]==0 and math.hypot(bvx,bvy)>100 and ((q["team"]==0 and bvx<0) or (q["team"]==1 and bvx>0)) and q["team"]==0:
                    self.app.profile["saves"]=self.app.profile.get("saves",0)+1;self.app.update_badges();self.app.save_profile()
                self.ball=[q["x"],q["y"],0.,0.,nearest];self.last_touch=nearest
            else:self.ball=[bx,by,bvx,bvy,-1]
        bx,by=self.ball[0],self.ball[1]
        # A goal only counts after the whole ball crosses the goal line inside the posts.
        if bx<8 and 294<=by<=356:self.goal(1)
        elif bx>992 and 294<=by<=356:self.goal(0)
        elif bx<2 or bx>998:
            defender=0 if bx<2 else 1;attacker=1-defender
            if self.last_touch//5==defender:
                self.restart_set_piece("ESCANTEIO",attacker,900 if attacker==0 else 100,95 if by<325 else 555)
            else:
                self.restart_set_piece("TIRO DE META",defender,105 if defender==0 else 895,325)
        if self.remaining<=0:
            self.app.finish_match(self.score[:])
        self.particles=[(x+vx*dt,y+vy*dt,vx,vy,t-dt) for x,y,vx,vy,t in self.particles if t>dt]
        if self.elapsed-self.last_save>15:
            self.last_save=self.elapsed
            self.app.profile["playtime_seconds"]=self.app.profile.get("playtime_seconds",0)+15
            self.app.save_profile()

class Pitch(Widget):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs);self.app=app;self.match=None;self.joy=(0.,0.);self.joy_origin=None
        self.shoot_touch=None;self.shoot_hold=0.
        self.pitch_texture=None;self.player_textures={}
        try:self.pitch_texture=CoreImage(str(ASSETS/"pitch.png")).texture
        except Exception:pass
        for team in ("blue","red"):
            for i in range(4):
                try:self.player_textures[(team,i)]=CoreImage(str(ASSETS/f"player_{team}_{i}.png")).texture
                except Exception:pass
        try:self.ball_texture=CoreImage(str(ASSETS/"ball.png")).texture
        except Exception:self.ball_texture=None
    def to_game(self,x,y):
        sx=max(.01,self.width/1000);sy=max(.01,self.height/650)
        return ((x-self.x)/sx,650-(y-self.y)/sy)
    def render(self,dt):
        if not self.get_root_window() or not self.match:return
        m=self.match
        self.canvas.clear()
        sx=self.width/1000;sy=self.height/650
        with self.canvas:
            PushMatrix();Scale(sx,sy,1); 
            Color(0.06,0.25,0.14,1);Rectangle(pos=(0,0),size=(1000,650))
            if self.pitch_texture:Color(1,1,1,1);Rectangle(texture=self.pitch_texture,pos=(0,0),size=(1000,650))
            else:
                Color(.9,.95,.86,1);Line(rectangle=(10,82,980,490),width=2);Line(points=[500,82,500,572],width=2);Ellipse(pos=(435,260),size=(130,130),line_width=2)
            # goal mouths
            Color(.92,.91,.82,1);Line(rectangle=(8,286,26,78),width=3);Line(rectangle=(966,286,26,78),width=3)
            # Arquibancada pixelada com torcedores animados nas laterais inferiores.
            crowd_colors=[(.95,.95,.9,1),(.2,.65,1,1),(.9,.22,.28,1),(.98,.72,.2,1),(.35,.82,.5,1),(.7,.45,.95,1)]
            for row in range(2):
                for col in range(40):
                    cx=12+col*25.0+(row%2)*8
                    cy=12+row*24+math.sin(m.elapsed*3.2+col*.31+row)*2.2
                    Color(*crowd_colors[(col*7+row*3)%len(crowd_colors)])
                    Ellipse(pos=(cx-4,cy-3),size=(9,9))
                    Color(.88,.68,.52,1);Ellipse(pos=(cx-2,cy+5),size=(5,5))
            # Faixa de arquibancada do lado oposto, acima da linha do campo.
            for col in range(80):
                cx=5+col*12.5;cy=575+math.sin(m.elapsed*3.5+col*.4)*1.2
                Color(*crowd_colors[(col*5+2)%len(crowd_colors)])
                Ellipse(pos=(cx-3,cy-2),size=(6,7))
            for i,q in enumerate(sorted(m.players,key=lambda z:z["y"])):
                moving=math.hypot(q["vx"],q["vy"])>35
                frame=int(m.elapsed*12+i*.17)%4 if moving else 0
                bob=math.sin(m.elapsed*17+i*.8)*2.0 if moving else 0.0
                Color(0,0,0,.28);Ellipse(pos=(q["x"]-15,650-q["y"]-27),size=(30,8))
                texture=self.player_textures.get(("blue" if q["team"]==0 else "red",frame))
                Color(1,1,1,1)
                if texture:Rectangle(texture=texture,pos=(q["x"]-18,650-q["y"]-24+bob),size=(36,48))
                else:
                    Color(.2,.65,1,1) if q["team"]==0 else Color(1,.25,.3,1)
                    Ellipse(pos=(q["x"]-13,650-q["y"]-13),size=(26,26))
                if q is m.players[m.active]:
                    Color(1,.95,.35,1);Line(circle=(q["x"],650-q["y"],24),width=2)
                    accessory=self.app.profile.get("accessory","Sem acessorio")
                    if accessory and accessory!="Sem acessorio":self._text(accessory[:13],q["x"],650-q["y"]+31,9,(1,.88,.4,1))
            if m.aim_point:
                active=m.players[m.active];Color(1,.92,.4,.8);Line(points=[active["x"],650-active["y"],m.aim_point[0],650-m.aim_point[1]],width=2,dash_length=7,dash_offset=4)
            if m.emote>0:
                active=m.players[m.active];self._text("*",active["x"],650-active["y"]+38,26,(1,.9,.35,1))
            bx,by=m.ball[0],m.ball[1]
            Color(0,0,0,.28);Ellipse(pos=(bx-12,650-by-13),size=(24,7))
            if math.hypot(m.ball[2],m.ball[3])>70:
                for trail in range(1,4):
                    Color(1,.92,.65,.18/(trail*.65))
                    Ellipse(pos=(bx-m.ball[2]*.012*trail-4,650-by+m.ball[3]*.012*trail-4),size=(8,8))
            Color(1,1,1,1)
            if self.ball_texture:Rectangle(texture=self.ball_texture,pos=(bx-10,650-by-10),size=(20,20))
            else:Ellipse(pos=(bx-8,650-by-8),size=(16,16))
            for x,y,vx,vy,t in (m.particles if self.app.settings.get("particles",True) and not self.app.settings.get("reduce_motion",False) else []):
                Color(1,.85,.3,max(0,min(1,t)))
                Ellipse(pos=(x-3,650-y-3),size=(6,6))
            # Score / clock strip
            Color(.035,.075,.09,.96);Rectangle(pos=(0,583),size=(1000,67))
            Color(.42,.86,1,1);Line(points=[0,583,1000,583],width=2)
            from kivy.core.text import Label as CoreLabel
            self._text(f"{self.app.blue_team}   {m.score[0]}  -  {m.score[1]}   {self.app.red_team}",500,625,22,(1,1,1,1))
            self._text(f"{int(m.remaining//60):02d}:{int(m.remaining%60):02d}"+(f"    {self.app.fps_now:.0f} FPS" if self.app.settings.get("show_fps",True) else ""),500,596,13,(.55,1,.78,1))
            if m.setpiece_t>0:
                Color(.01,.03,.07,.72);Rectangle(pos=(170,265),size=(660,115))
                self._text(m.setpiece_kind,500,330,29,(1,.9,.45,1))
                self._text("Cobranca em "+str(max(0,int(m.setpiece_t)+1))+"s",500,292,17,(1,1,1,1))
            if m.goal_pause>0:
                Color(.01,.03,.07,.72);Rectangle(pos=(160,255),size=(680,140))
                self._text("GOOOOOOL!",500,335,36,(.9,1,.5,1))
                self._text(f"{m.score[0]}  x  {m.score[1]}   •   Reinício em {max(0,int(m.goal_pause))}s",500,290,17,(1,1,1,1))
            # Virtual joystick and touch buttons.
            Color(.25,.85,1,.25);Ellipse(pos=(42,30),size=(150,150))
            Color(.5,.95,1,.8);Ellipse(pos=(42+self.joy[0]*44,30-self.joy[1]*44),size=(62,62))
            for text,cx,cy,col in [("CHUTE",875,120,(.15,.75,1,.8)),("PASSE",760,55,(.2,.75,.55,.8)),("DRIBLE",890,225,(.55,.35,.95,.8)),("CARRINHO",740,225,(.95,.42,.25,.8)),("CORRER",600,55,(.9,.65,.2,.8)),("TROCAR",600,225,(.25,.5,.9,.8)),("FESTA",760,320,(.8,.4,.8,.8)),("PEDIR",890,320,(.2,.8,.6,.8)),("PAUSA",950,620,(.2,.2,.3,.9))]:
                if self.app.settings.get("left_handed",False):cx=1000-cx
                Color(*col);Ellipse(pos=(cx-46,cy-34),size=(92,68))
                self._text(text,cx,cy,12,(1,1,1,1))
            Color(.3,.9,.55,1);Rectangle(pos=(25,5),size=(200*m.players[m.active]["stamina"],7))
            PopMatrix()
    def _text(self,text,x,y,size,color):
        from kivy.core.text import Label as CoreLabel
        core=CoreLabel(text=text,font_size=size,color=color,bold=True);core.refresh();tex=core.texture
        Color(1,1,1,1);Rectangle(texture=tex,pos=(x-tex.size[0]/2,y-tex.size[1]/2),size=tex.size)
    def on_touch_down(self,touch):
        if not self.collide_point(*touch.pos) or not self.match:return super().on_touch_down(touch)
        gx,gy=self.to_game(*touch.pos);m=self.match
        if self.app.settings.get("left_handed",False):gx=1000-gx
        if m.setpiece_t>0:return True
        if gx<250 and gy>430:
            self.joy_origin=(gx,gy);self.joy=(0.,0.);touch.grab(self);return True
        if gx>810 and gy>440:
            m.charging=True;m.charge=0.;self.shoot_touch=touch.uid;touch.grab(self);return True
        if gx>690 and gy>550:m.pass_ball();return True
        if gx>820 and 350<gy<475:m.action("dribble");return True
        if gx>680 and 350<gy<475:m.action("tackle");return True
        if 530<gx<680 and gy>550:m.sprint=not m.sprint;return True
        if 530<gx<680 and 350<gy<475:m.action("switch");return True
        if gx>700 and gx<820 and 275<gy<375:m.action("celebrate");return True
        if gx>820 and 275<gy<345:m.action("request");return True
        if gx>900 and gy<80:m.paused=not m.paused;return True
        m.aim_point=(gx,gy)
        return True
    def on_touch_move(self,touch):
        if touch.grab_current is self and self.joy_origin:
            gx,gy=self.to_game(*touch.pos)
            if self.app.settings.get("left_handed",False):gx=1000-gx
            dx=gx-self.joy_origin[0];dy=gy-self.joy_origin[1];n=math.hypot(dx,dy)
            if n>65:dx*=65/n;dy*=65/n
            self.joy=(max(-1,min(1,dx/65)),max(-1,min(1,dy/65)))
            self.match.move=self.joy;return True
        return super().on_touch_move(touch)
    def on_touch_up(self,touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            if self.shoot_touch==touch.uid:
                self.match.shoot();self.shoot_touch=None
            self.joy_origin=None;self.joy=(0.,0.);self.match.move=(0.,0.);return True
        return super().on_touch_up(touch)

class MobileApp(App):
    def build(self):
        self.title="Supercopa Pixel Mobile"
        self.api=Api(self)
        self.local_path=Path(self.user_data_dir)/"mobile_profile.json"
        self.profile={"goals":0,"assists":0,"saves":0,"matches":0,"wins":0,"playtime_seconds":0,"coins":500,"rubies":0,"xp":0,"level":1,"dribbles_done":0,"inventory":["Sem acessório"],"owned_dribbles":["Pedalada"],"dribble":"Pedalada","accessory":"Sem acessório","shirt":"Padrão","hair":"Curto Preto","badges":[]}
        self.settings={"fps":"Ilimitado","particles":True,"music":True,"sound":True,"vibration":True,"left_handed":False,"show_fps":True,"reduce_motion":False}
        self.blue_team="Flamengo";self.red_team="Palmeiras";self.play_role="Jogador de linha";self.fps_now=0.;self.fps_count=0;self.fps_mark=time.perf_counter()
        self.remembered_user="";self.remembered_token=""
        self.match=None;self.music=None;self.sfx={};self.device_refresh=60.
        self.load_local()
        self.manager=ScreenManager(transition=FadeTransition(duration=.15))
        for name in ("login","lobby","tops","profile","settings","teams","shop","online","ranked"):
            self.manager.add_widget(Screen(name=name))
        self.show_login()
        Clock.schedule_interval(self.frame,1/60)
        Clock.schedule_interval(self.heartbeat,30)
        self.load_sfx();self.load_music()
        self.android_fullscreen()
        return self.manager
    def android_fullscreen(self):
        if platform!="android":return
        try:
            from jnius import autoclass
            PythonActivity=autoclass("org.kivy.android.PythonActivity")
            activity=PythonActivity.mActivity
            activity.setRequestedOrientation(0)
            View=autoclass("android.view.View")
            flags=(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY|View.SYSTEM_UI_FLAG_FULLSCREEN|View.SYSTEM_UI_FLAG_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN|View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION|View.SYSTEM_UI_FLAG_LAYOUT_STABLE)
            activity.getWindow().getDecorView().setSystemUiVisibility(flags)
            try:
                DisplayManager=autoclass("android.hardware.display.DisplayManager")
                display=activity.getWindowManager().getDefaultDisplay()
                mode=display.getMode()
                self.device_refresh=float(mode.getRefreshRate())
            except Exception:self.device_refresh=60.
        except Exception:self.device_refresh=60.
    def load_local(self):
        try:
            data=json.loads(self.local_path.read_text(encoding="utf-8"))
            self.profile.update(data.get("profile",{}));self.settings.update(data.get("settings",{}))
            self.remembered_user=data.get("username","");self.remembered_token=data.get("token","")
            if self.remembered_token:
                self.api.token=self.remembered_token;self.api.username=self.remembered_user
        except Exception:pass
    def save_local(self):
        try:
            self.local_path.parent.mkdir(parents=True,exist_ok=True)
            self.local_path.write_text(json.dumps({"profile":self.profile,"settings":self.settings,"username":self.api.username,"token":self.api.token},ensure_ascii=False),encoding="utf-8")
        except Exception:pass
    def save_profile(self):
        self.save_local()
        if self.api.token:
            profile=dict(self.profile)
            self.api.async_request("PUT","/profile",{"profile":profile},lambda r,e:None)
    def load_sfx(self):
        for name in ("kick","pass","tackle","goal","whistle"):
            try:
                snd=SoundLoader.load(str(ASSETS/"sfx"/(name+".wav")))
                if snd:self.sfx[name]=snd
            except Exception:pass
    def play_sfx(self,name):
        if not self.settings.get("sound",True):return
        snd=self.sfx.get(name)
        if snd:
            try:snd.stop();snd.play()
            except Exception:pass
    def vibrate(self,milliseconds=35):
        if not self.settings.get("vibration",True) or platform!="android":return
        try:
            from jnius import autoclass
            activity=autoclass("org.kivy.android.PythonActivity").mActivity
            Context=autoclass("android.content.Context")
            vibrator=activity.getSystemService(Context.VIBRATOR_SERVICE)
            if vibrator and vibrator.hasVibrator():vibrator.vibrate(int(milliseconds))
        except Exception:pass
    def load_music(self):
        if not self.settings.get("music",True):return
        try:
            self.music=SoundLoader.load(str(ASSETS/"music"/"supercopa_original.wav"))
            if self.music:self.music.loop=True;self.music.volume=.35;self.music.play()
        except Exception:pass
    def show_login(self):
        s=self.manager.get_screen("login");Window.fullscreen="auto";Window.clearcolor=(.04,.06,.12,1)
        root=BoxLayout(orientation="vertical",padding=dp(28),spacing=dp(10))
        root.add_widget(Label(text="[b]SUPER COPA PIXEL[/b]\n[color=#70e8ff]MOBILE EDITION[/color]",markup=True,font_size="30sp",size_hint_y=.25))
        self.login_user=TextInput(text=self.remembered_user,hint_text="Nick",multiline=False,size_hint_y=None,height=dp(52),font_size="18sp")
        self.login_pass=TextInput(hint_text="Senha",password=True,multiline=False,size_hint_y=None,height=dp(52),font_size="18sp")
        root.add_widget(self.login_user);root.add_widget(self.login_pass)
        root.add_widget(ui_button("ENTRAR",lambda:self.authenticate(False)))
        root.add_widget(ui_button("CRIAR CONTA",lambda:self.authenticate(True),color=(.55,1,.72,1)))
        root.add_widget(ui_button("JOGAR OFFLINE",self.play_offline,color=(.75,.8,1,1)))
        root.add_widget(label("Conectando ao servidor Supercopa Pixel...",12,(.65,.78,.9,1)))
        s.clear_widgets();s.add_widget(root)
        if self.api.token:Clock.schedule_once(lambda dt:self.verify_saved_token(),.2)
    def play_offline(self):
        self.api.token="";self.api.username="CONVIDADO";self.show_lobby()
    def update_badges(self):
        p=self.profile;checks=[("10G",p.get("goals",0),10),("25G",p.get("goals",0),25),("50G",p.get("goals",0),50),("100G",p.get("goals",0),100),("10A",p.get("assists",0),10),("25A",p.get("assists",0),25),("50A",p.get("assists",0),50),("10S",p.get("saves",0),10),("25S",p.get("saves",0),25),("50S",p.get("saves",0),50),("10T",p.get("matches",0),10),("25T",p.get("matches",0),25),("50T",p.get("matches",0),50),("10D",p.get("dribbles_done",0),10),("25D",p.get("dribbles_done",0),25),("50D",p.get("dribbles_done",0),50),("1W",p.get("wins",0),1),("10W",p.get("wins",0),10),("25W",p.get("wins",0),25)]
        earned={code for code,value,need in checks if value>=need}
        if "OWNER" in p.get("badges",[]):earned.add("OWNER")
        p["badges"]=sorted(earned,key=lambda x:(x!="OWNER",x))
    def authenticate(self,register):
        user=self.login_user.text.strip();pw=self.login_pass.text
        if len(user)<3 or len(pw)<4:self.popup("Digite um nick e uma senha válidos.");return
        self.api.async_request("POST","/register" if register else "/login",{"username":user,"password":pw},lambda r,e:self.auth_done(r,e,user))
    def auth_done(self,data,error,user):
        if error:self.popup("Não foi possível entrar: "+error);return
        self.api.token=data["token"];self.api.username=user;self.profile.update(self.profile)
        self.api.async_request("GET","/me",None,lambda r,e:self.me_done(r,e))
    def me_done(self,data,error):
        if not error and data:
            self.profile.update(data.get("profile") or {})
            if data.get("role")=="owner":self.profile.setdefault("badges",[]).append("OWNER")
        self.update_badges();self.save_local();self.show_lobby()
    def verify_saved_token(self):
        self.api.async_request("GET","/me",None,lambda r,e:self.me_done(r,e) if not e else self.clear_bad_session())
    def clear_bad_session(self):
        self.api.token="";self.api.username="";self.save_local();self.show_login()
    def show_lobby(self):
        s=self.manager.get_screen("lobby");root=BoxLayout(orientation="vertical",padding=dp(18),spacing=dp(9))
        root.add_widget(Label(text="[b]SUPER COPA PIXEL[/b]\n[color=#73eaff]BEM-VINDO, "+self.api.username.upper()+"[/color]",markup=True,font_size="26sp",size_hint_y=.23))
        root.add_widget(ui_button("JOGAR PARTIDA",self.show_teams,height=dp(58)))
        grid=GridLayout(cols=2,spacing=dp(8),size_hint_y=None);grid.bind(minimum_height=grid.setter("height"))
        for text,fn in [("TOPS GLOBAIS",self.show_tops),("MEU PERFIL",self.show_profile),("LOJA",self.show_shop),("CENTRAL ONLINE",self.show_online),("RANQUEADA 1V1",self.show_ranked),("CONFIGURAÇÕES",self.show_settings)]:
            grid.add_widget(ui_button(text,fn))
        root.add_widget(grid)
        root.add_widget(label("Mobile v"+MOBILE_VERSION+" • toque • analógico virtual • FPS adaptativo",12,(.6,.8,.9,1)))
        s.clear_widgets();s.add_widget(root);self.manager.current="lobby"
    def popup(self,text):
        box=BoxLayout(orientation="vertical",padding=dp(14),spacing=dp(12));box.add_widget(Label(text=text))
        p=Popup(title="Supercopa Pixel",content=box,size_hint=(.8,.45));box.add_widget(ui_button("OK",p.dismiss));p.open()
    def simple_screen(self,name,title,content):
        s=self.manager.get_screen(name);root=BoxLayout(orientation="vertical",padding=dp(14),spacing=dp(8))
        root.add_widget(Label(text="[b]"+title+"[/b]",markup=True,font_size="22sp",size_hint_y=None,height=dp(48)))
        scroll=ScrollView();scroll.add_widget(content);root.add_widget(scroll)
        root.add_widget(ui_button("VOLTAR AO LOBBY",self.show_lobby,height=dp(42)))
        s.clear_widgets();s.add_widget(root);self.manager.current=name
    def show_tops(self):
        box=BoxLayout(orientation="vertical",spacing=dp(8),size_hint_y=None);box.bind(minimum_height=box.setter("height"))
        status=label("Buscando ranking global...",13,(.55,.9,1));box.add_widget(status)
        keys=[("goals","ARTILHEIROS • GOLS"),("assists","GARÇONS • ASSISTÊNCIAS"),("saves","MURALHAS • DEFESAS"),("dribbles_done","REIS DO DRIBLE"),("playtime_seconds","MAIS TEMPO JOGADO"),("wins","MAIS VITÓRIAS")]
        cards={}
        for key,title in keys:
            card=BoxLayout(orientation="vertical",padding=dp(8),spacing=dp(3),size_hint_y=None,height=dp(125))
            card.add_widget(label(title,15,(.4,.9,1)));val=label("Carregando...",13);card.add_widget(val);cards[key]=val;box.add_widget(card)
        self.simple_screen("tops","TOPS GLOBAIS",box)
        def done(data,error):
            if error:status.text="Erro: "+error;return
            status.text="TOP 5 GLOBAL • ATUALIZADO"
            for key,title in keys:
                rows=(data or {}).get(key,[]);lines=[]
                for i,row in enumerate(rows,1):
                    v=float(row.get("value",0))
                    if key=="playtime_seconds":vtxt=str(int(v//3600))+"h "+str(int(v%3600//60))+"m"
                    else:vtxt=str(int(v))
                    lines.append(str(i)+". "+row.get("username","?")+"   •   "+vtxt)
                cards[key].text="\n".join(lines) if lines else "Ainda sem estatísticas"
        self.api.async_request("GET","/leaderboard/stats",None,done)
    def show_profile(self):
        p=self.profile
        box=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(5));box.bind(minimum_height=box.setter("height"))
        for k,v in [("Jogador",self.api.username),("Nivel",p.get("level",1)),("XP",p.get("xp",0)),("Moedas",p.get("coins",0)),("Gols",p.get("goals",0)),("Assistencias",p.get("assists",0)),("Defesas",p.get("saves",0)),("Dribles",p.get("dribbles_done",0)),("Vitorias",p.get("wins",0)),("Tempo jogado",str(int(p.get("playtime_seconds",0)//3600))+"h")]:
            box.add_widget(label(str(k)+": "+str(v),15))
        box.add_widget(label("PERSONALIZAR JOGADOR",16,(.4,.9,1)))
        choices={"hair":["Curto Preto","Moicano","Degrade","Cacheado","Espetado","Franja","Longo","Rosa Neon","Azul Neon","Loiro","Branco","Vermelho"],"shirt":["Padrao","Preta","Branca","Vermelha","Azul","Verde","Roxa","Dourada","Neon"],"dribble":["Pedalada","Elastico","Chapeu","Corte Seco","Caneta","Lambreta","Giro 360"],"accessory":["Sem acessorio"]+list(p.get("inventory",[]))}
        for key,values in choices.items():
            row=BoxLayout(size_hint_y=None,height=dp(44),spacing=dp(8));row.add_widget(label(key.upper(),13))
            current=p.get(key,values[0]);opts=list(dict.fromkeys(values+[current]))
            spinner=Spinner(text=current,values=tuple(opts),size_hint_x=.62);spinner.bind(text=lambda w,v,k=key:self.set_cosmetic(k,v));row.add_widget(spinner);box.add_widget(row)
        badges=p.get("badges",[])
        box.add_widget(label("INSIGNIAS: "+(", ".join(badges) if badges else "Nenhuma ainda"),12,(1,.82,.4)))
        box.add_widget(ui_button("SINCRONIZAR PERFIL",self.save_profile))
        self.simple_screen("profile","MEU PERFIL",box)
    def set_cosmetic(self,key,value):
        self.profile[key]=value;self.save_profile()
    def show_settings(self):
        box=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(10));box.bind(minimum_height=box.setter("height"))
        box.add_widget(label("LIMITE DE FPS",16))
        sp=Spinner(text=str(self.settings.get("fps","Ilimitado")),values=("30","60","90","120","144","Ilimitado"),size_hint_y=None,height=dp(48))
        sp.bind(text=lambda w,v:self.set_fps(v));box.add_widget(sp)
        box.add_widget(label("VOLUME DA MUSICA",14))
        vol=Slider(min=0,max=100,value=35,size_hint_y=None,height=dp(42));vol.bind(value=lambda w,v:self.set_music_volume(v));box.add_widget(vol)
        for key,title in [("particles","Partículas"),("music","Música original"),("sound","Efeitos sonoros"),("vibration","Vibração"),("left_handed","Controles para canhotos"),("show_fps","Mostrar FPS"),("reduce_motion","Reduzir animações")]:
            row=BoxLayout(size_hint_y=None,height=dp(44));row.add_widget(label(title,14))
            sw=Switch(active=bool(self.settings.get(key,False)));sw.bind(active=lambda w,v,k=key:self.change_setting(k,v));row.add_widget(sw);box.add_widget(row)
        box.add_widget(label("Tela detectada: aproximadamente "+str(int(getattr(self,"device_refresh",60)))+" Hz. O FPS real depende do aparelho.",12,(.7,.8,.9)))
        self.simple_screen("settings","CONFIGURAÇÕES MOBILE",box)
    def set_fps(self,value):
        self.settings["fps"]=value;self.save_local()
        try:
            from kivy.clock import Clock
            Clock.max_iteration=20
            Clock.unschedule(self.frame)
            Clock.schedule_interval(self.frame,0 if value=="Ilimitado" else 1/max(30,int(value)))
        except Exception:pass
    def set_music_volume(self,value):
        if self.music:self.music.volume=max(0,min(1,float(value)/100))
    def change_setting(self,key,value):
        self.settings[key]=value;self.save_local()
        if key=="music" and self.music:
            if value:self.music.play()
            else:self.music.stop()
    def show_teams(self):
        s=self.manager.get_screen("teams");root=BoxLayout(orientation="vertical",padding=dp(18),spacing=dp(12))
        root.add_widget(label("ESCOLHA OS TIMES",22,(.5,.9,1)))
        blue=Spinner(text=self.blue_team,values=("Flamengo","Palmeiras","São Paulo","Corinthians","Santos","Vasco","Botafogo","Fluminense","Grêmio","Internacional","Atlético-MG","Cruzeiro","Bahia","Fortaleza","Sport","Ceará","Vitória","Athletico-PR","Bragantino","Goiás"),size_hint_y=None,height=dp(50))
        red=Spinner(text=self.red_team,values=blue.values,size_hint_y=None,height=dp(50))
        blue.bind(text=lambda w,v:setattr(self,"blue_team",v));red.bind(text=lambda w,v:setattr(self,"red_team",v))
        root.add_widget(label("SEU TIME",14));root.add_widget(blue);root.add_widget(label("ADVERSÁRIO",14));root.add_widget(red)
        root.add_widget(ui_button("COMEÇAR PARTIDA",self.start_match,height=dp(58)))
        root.add_widget(ui_button("VOLTAR",self.show_lobby))
        s.clear_widgets();s.add_widget(root);self.manager.current="teams"
    def start_match(self):
        self.match=Match(self);self.pitch=Pitch(self);self.pitch.match=self.match;self.pitch.size_hint=(1,1)
        s=self.manager.get_screen("teams");s.clear_widgets()
        layout=FloatLayout();layout.add_widget(self.pitch)
        self.manager.get_screen("game") if "game" in self.manager.screen_names else self.manager.add_widget(Screen(name="game"))
        gs=self.manager.get_screen("game");gs.clear_widgets();gs.add_widget(layout);self.manager.current="game"
        self.match.last_save=self.match.elapsed
    def finish_match(self,score):
        if not self.match:return
        self.match=None
        self.profile["matches"]=self.profile.get("matches",0)+1
        if score[0]>score[1]:self.profile["wins"]=self.profile.get("wins",0)+1
        self.update_badges();self.save_profile();Clock.schedule_once(lambda dt:self.show_lobby(),.2)
    def frame(self,dt):
        now=time.perf_counter();self.fps_count+=1
        if now-self.fps_mark>=.5:
            self.fps_now=self.fps_count/(now-self.fps_mark);self.fps_count=0;self.fps_mark=now
        if self.match and self.pitch:
            active_match=self.match
            active_match.update(min(.05,dt))
            if self.match is active_match:
                self.pitch.joy=self.match.move
                self.pitch.render(dt)
    def heartbeat(self,dt):
        if self.api.token:self.api.async_request("POST","/heartbeat",{},lambda r,e:None)
    def show_shop(self):
        box=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(8));box.bind(minimum_height=box.setter("height"))
        balance=label("MOEDAS: "+str(self.profile.get("coins",0)),16,(1,.85,.3));box.add_widget(balance)
        catalog=[("Bon\u00e9 Neon",120),("\u00d3culos Pixel",150),("Coroa Dourada",450),("Aura de Raios",350),("Asas de Anjo",500),("Mochila Foguete",400),("Katana Neon",300),("Pet Capivara",600)]
        for item,cost in catalog:
            owned=item in self.profile.get("inventory",[]);equipped=self.profile.get("accessory")==item
            def act(name=item,price=cost,is_owned=owned):
                if is_owned:
                    self.profile["accessory"]=name;self.save_profile();self.show_shop();return
                if self.profile.get("coins",0)<price:self.popup("Moedas insuficientes.");return
                self.profile["coins"]-=price;self.profile.setdefault("inventory",[]).append(name);self.profile["accessory"]=name;self.save_profile();self.show_shop()
            state="EQUIPADO" if equipped else ("EQUIPAR" if owned else "COMPRAR ? "+str(cost)+" moedas")
            box.add_widget(ui_button(item+"  |  "+state,act))
        self.simple_screen("shop","LOJA MOBILE",box)
    def show_online(self):
        box=BoxLayout(orientation="vertical",size_hint_y=None,spacing=dp(8));box.bind(minimum_height=box.setter("height"))
        status=label("Consultando jogadores online...",14);box.add_widget(status)
        self.simple_screen("online","CENTRAL ONLINE",box)
        self.api.async_request("GET","/online",None,lambda r,e:setattr(status,"text",("Online agora: "+", ".join(x.get("username","?") for x in (r or [])[:15])) if not e else "Erro: "+e))
    def show_ranked(self):
        box=BoxLayout(orientation="vertical",spacing=dp(10),size_hint_y=None);box.bind(minimum_height=box.setter("height"))
        status=label("Encontre outro jogador real. Não são usados bots na fila ranqueada.",14);box.add_widget(status)
        box.add_widget(ui_button("ENTRAR NA FILA 1V1",lambda:self.api.async_request("POST","/ranked/queue",{},lambda r,e:setattr(status,"text",str((r or {}).get("message",e or "Fila atualizada"))))))
        box.add_widget(ui_button("ATUALIZAR STATUS",lambda:self.api.async_request("GET","/ranked/status",None,lambda r,e:setattr(status,"text",str(r or e)))))
        self.simple_screen("ranked","RANQUEADA 1V1",box)
    def on_pause(self):
        if self.match:self.match.paused=True
        return True
    def on_resume(self):
        self.android_fullscreen()
    def on_stop(self):
        if self.music:
            try:self.music.stop()
            except Exception:pass
        self.save_local()

if __name__=="__main__":
    MobileApp().run()

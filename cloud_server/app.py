import os, json, time, hmac, hashlib, secrets, unicodedata
from datetime import datetime, timezone
from typing import Optional
import threading, copy
from concurrent.futures import ThreadPoolExecutor
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

DATABASE_URL=os.environ["DATABASE_URL"].replace("postgres://","postgresql://",1)
TOKEN_SECRET=os.environ["TOKEN_SECRET"]
RANKS=["Bronze","Prata","Ouro","Platina","Diamante","Elite"]
DIVISIONS=["I","II","III"]
app=FastAPI(title="Supercopa Pixel Cloud API",version="1.14.1")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["*"],allow_headers=["*"])

# Reutiliza conexÃµes PostgreSQL entre requisiÃ§Ãµes da partida ranqueada.
# Abrir um TLS/DB connection novo a cada atualizaÃ§Ã£o de estado adicionava latÃªncia.
DB_POOL=ConnectionPool(
    conninfo=DATABASE_URL,
    min_size=1,
    max_size=8,
    timeout=5.0,
    kwargs={"row_factory":dict_row,"sslmode":"require"},
    open=True,
)

def db():
    return DB_POOL.connection()

# Estado das partidas em RAM: o loop de jogo nao precisa consultar PostgreSQL
# a cada pacote. O banco recebe snapshots em segundo plano a cada ~2 segundos.
RANKED_CACHE = {}
RANKED_CACHE_LOCK = threading.RLock()
RANKED_PRESENCE_TOUCH = {}
RANKED_PERSIST_POOL = ThreadPoolExecutor(max_workers=1, thread_name_prefix="ranked-persist")

def _load_ranked_cache(match_id):
    with RANKED_CACHE_LOCK:
        cached = RANKED_CACHE.get(match_id)
        if cached is not None:
            return cached
    with db() as c:
        row = c.execute(
            "SELECT player_a,player_b,status,state FROM ranked_matches WHERE id=%s",
            (match_id,)
        ).fetchone()
    if not row:
        return None
    candidate = {
        "player_a": row["player_a"], "player_b": row["player_b"],
        "status": row["status"], "state": copy.deepcopy(row["state"] or {}),
        "persist_at": time.monotonic()
    }
    with RANKED_CACHE_LOCK:
        return RANKED_CACHE.setdefault(match_id, candidate)

def _persist_ranked_snapshot(match_id, snapshot):
    try:
        with db() as c:
            c.execute(
                "UPDATE ranked_matches SET state=%s::jsonb,updated_at=NOW() WHERE id=%s AND status='playing'",
                (json.dumps(snapshot, separators=(",", ":")), match_id)
            )
    except Exception as exc:
        print("Ranked snapshot persist:", exc)

def init_db():
    with db() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS players(
          username TEXT PRIMARY KEY, password_salt TEXT NOT NULL, password_hash TEXT NOT NULL,
          player_id TEXT UNIQUE NOT NULL, profile JSONB NOT NULL DEFAULT '{}'::jsonb,
          rank_points INTEGER NOT NULL DEFAULT 0, likes INTEGER NOT NULL DEFAULT 0,
          last_seen DOUBLE PRECISION NOT NULL DEFAULT 0, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        ALTER TABLE players ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT 'player';
        CREATE TABLE IF NOT EXISTS friendships(
          owner TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          friend TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          status TEXT NOT NULL DEFAULT 'pending', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
          PRIMARY KEY(owner,friend));
        CREATE TABLE IF NOT EXISTS squads(
          id TEXT PRIMARY KEY, leader TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          name TEXT NOT NULL, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        CREATE TABLE IF NOT EXISTS squad_members(
          squad_id TEXT NOT NULL REFERENCES squads(id) ON DELETE CASCADE,
          username TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          PRIMARY KEY(squad_id,username), UNIQUE(username));
        CREATE TABLE IF NOT EXISTS squad_invites(
          id TEXT PRIMARY KEY, squad_id TEXT NOT NULL REFERENCES squads(id) ON DELETE CASCADE,
          sender TEXT NOT NULL, receiver TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        CREATE TABLE IF NOT EXISTS squad_join_requests(
          id TEXT PRIMARY KEY, squad_id TEXT NOT NULL REFERENCES squads(id) ON DELETE CASCADE,
          sender TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          receiver TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          status TEXT NOT NULL DEFAULT 'pending', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        CREATE TABLE IF NOT EXISTS ranked_queue(
          username TEXT PRIMARY KEY REFERENCES players(username) ON DELETE CASCADE,
          rank_points INTEGER NOT NULL, queued_at DOUBLE PRECISION NOT NULL);
        CREATE TABLE IF NOT EXISTS match_results(
          id TEXT PRIMARY KEY, winner TEXT NOT NULL, loser TEXT NOT NULL,
          winner_delta INTEGER NOT NULL, loser_delta INTEGER NOT NULL,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        CREATE TABLE IF NOT EXISTS ranked_matches(
          id TEXT PRIMARY KEY, player_a TEXT NOT NULL REFERENCES players(username),
          player_b TEXT NOT NULL REFERENCES players(username), status TEXT NOT NULL DEFAULT 'waiting',
          state JSONB NOT NULL DEFAULT '{}'::jsonb, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
          updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        CREATE TABLE IF NOT EXISTS ranked_chat(
          id BIGSERIAL PRIMARY KEY, match_id TEXT NOT NULL REFERENCES ranked_matches(id) ON DELETE CASCADE,
          sender TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          body TEXT NOT NULL DEFAULT '', emoji TEXT NOT NULL DEFAULT '', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        CREATE INDEX IF NOT EXISTS ranked_chat_match_id_id ON ranked_chat(match_id,id);
        CREATE TABLE IF NOT EXISTS squad_chat(
          id BIGSERIAL PRIMARY KEY, squad_id TEXT NOT NULL REFERENCES squads(id) ON DELETE CASCADE,
          sender TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          body TEXT NOT NULL DEFAULT '', emoji TEXT NOT NULL DEFAULT '', created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
        CREATE INDEX IF NOT EXISTS squad_chat_squad_id_id ON squad_chat(squad_id,id);
        CREATE TABLE IF NOT EXISTS profile_likes(
          giver TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          receiver TEXT NOT NULL REFERENCES players(username) ON DELETE CASCADE,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
          PRIMARY KEY(giver,receiver));
         CREATE TABLE IF NOT EXISTS owner_gifts(
          id BIGSERIAL PRIMARY KEY,
          sender TEXT NOT NULL REFERENCES players(username),
          receiver TEXT NOT NULL REFERENCES players(username),
          kind TEXT NOT NULL,
          item TEXT NOT NULL DEFAULT '',
          amount BIGINT NOT NULL DEFAULT 1,
          claimed_at TIMESTAMPTZ,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW());
         ALTER TABLE owner_gifts ADD COLUMN IF NOT EXISTS claimed_at TIMESTAMPTZ DEFAULT NOW();
         ALTER TABLE owner_gifts ALTER COLUMN claimed_at DROP DEFAULT;
         CREATE INDEX IF NOT EXISTS owner_gifts_receiver_created ON owner_gifts(receiver,created_at DESC);
        """)
init_db()

def seed_owner():
    username=os.getenv("OWNER_USERNAME","").strip().lower()
    password=os.getenv("OWNER_PASSWORD","")
    if not username or not password:
        return
    if not username.isalnum() or len(username)<3 or len(username)>16 or len(password)<6:
        raise RuntimeError("OWNER_USERNAME/OWNER_PASSWORD invÃ¡lidos")
    salt=secrets.token_hex(16)
    hashed=pw_hash(password,salt)
    pid="SC-"+secrets.token_hex(4).upper()
    with db() as c:
        c.execute("""
          INSERT INTO players(username,password_salt,password_hash,player_id,role)
          VALUES(%s,%s,%s,%s,'owner')
          ON CONFLICT(username) DO UPDATE SET
            password_salt=EXCLUDED.password_salt,
            password_hash=EXCLUDED.password_hash,
            role='owner'
        """,(username,salt,hashed,pid))
def pw_hash(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),180000).hex()

seed_owner()
def make_token(username):
    payload=f"{username}|{int(time.time())+60*60*24*30}"
    sig=hmac.new(TOKEN_SECRET.encode(),payload.encode(),hashlib.sha256).hexdigest()
    return secrets.token_urlsafe(8)+"."+payload.encode().hex()+"."+sig
def current_user(authorization: Optional[str]):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401,"FaÃ§a login novamente")
    try:
        _,encoded,sig=authorization.split(" ",1)[1].split(".")
        payload=bytes.fromhex(encoded).decode()
        expected=hmac.new(TOKEN_SECRET.encode(),payload.encode(),hashlib.sha256).hexdigest()
        username,expiry=payload.split("|",1)
        if not hmac.compare_digest(sig,expected) or int(expiry)<time.time(): raise ValueError()
        return username
    except Exception: raise HTTPException(401,"SessÃ£o invÃ¡lida")
def rank_for(points):
    points=max(0,int(points))
    tier=min(5,points//300)
    within=points%300 if tier<5 else min(299,max(0,points-1500))
    division=min(2,within//100)
    next_tier=(tier+1)*300 if tier<5 else None
    return {"tier":RANKS[tier],"division":DIVISIONS[division],"points":points,"next_tier_points":next_tier}

class Credentials(BaseModel):
    username:str=Field(min_length=3,max_length=16,pattern=r"^[A-Za-z0-9_]+$")
    password:str=Field(min_length=6,max_length=128)
class Username(BaseModel):
    username:str=Field(min_length=3,max_length=16)
class SquadCreate(BaseModel):
    name:str=Field(min_length=3,max_length=24)
class Invite(BaseModel):
    username:str=Field(min_length=3,max_length=16)
class MatchResult(BaseModel):
    winner:str
    loser:str
    match_id:str
class RankedStateUpdate(BaseModel):
    x:float=Field(ge=30,le=970)
    y:float=Field(ge=80,le=570)
    ball_x:float=Field(ge=30,le=970)
    ball_y:float=Field(ge=80,le=570)
    ball_vx:float=Field(ge=-1400,le=1400)
    ball_vy:float=Field(ge=-1400,le=1400)
    score_a:int=Field(ge=0,le=99)
    score_b:int=Field(ge=0,le=99)
    remaining:float=Field(ge=0,le=180)
    kick_dx:Optional[float]=Field(default=None,ge=-1,le=1)
    kick_dy:Optional[float]=Field(default=None,ge=-1,le=1)
    kick_power:Optional[float]=Field(default=None,ge=100,le=1300)
    last_touch_side:Optional[str]=Field(default=None,pattern=r"^(a|b)$")
    ball_owner_side:Optional[str]=Field(default=None,pattern=r"^(a|b)$")
    setpiece:Optional[dict]=None
class ProfileUpdate(BaseModel):
    profile:dict
class ShopPurchase(BaseModel):
    item_id:str=Field(min_length=1,max_length=120)
class OwnerGift(BaseModel):
    username:str=Field(min_length=3,max_length=16,pattern=r"^[A-Za-z0-9_]+$")
    kind:str=Field(min_length=4,max_length=16)
    item:str=Field(default="",max_length=80)
    amount:int=Field(default=1,ge=1,le=1000000000)
class InviteAccept(BaseModel):
    invite_id:str
class SquadJoinRequest(BaseModel):
    squad_id:str=Field(min_length=12,max_length=32)
class SquadJoinAccept(BaseModel):
    username:str=Field(min_length=3,max_length=16)

@app.get("/health")
def health(): return {"ok":True,"service":"Supercopa Pixel Cloud","version":"1.14.1","game_version":"4.8.1","ranks":RANKS}
@app.post("/register")
def register(data:Credentials):
    salt=secrets.token_hex(16); hashed=pw_hash(data.password,salt); pid="SC-"+secrets.token_hex(4).upper()
    with db() as c:
        try:c.execute("INSERT INTO players(username,password_salt,password_hash,player_id) VALUES(%s,%s,%s,%s)",(data.username,salt,hashed,pid))
        except psycopg.errors.UniqueViolation: raise HTTPException(409,"Nome jÃ¡ utilizado")
    return {"token":make_token(data.username),"username":data.username,"player_id":pid}
@app.post("/login")
def login(data:Credentials):
    with db() as c: row=c.execute("SELECT password_salt,password_hash,player_id FROM players WHERE username=%s",(data.username,)).fetchone()
    if not row or not hmac.compare_digest(pw_hash(data.password,row["password_salt"]),row["password_hash"]):raise HTTPException(401,"UsuÃ¡rio ou senha incorretos")
    return {"token":make_token(data.username),"username":data.username,"player_id":row["player_id"]}
@app.get("/me")
def me(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        c.execute("UPDATE players SET last_seen=%s WHERE username=%s",(time.time(),u))
        p=c.execute("SELECT username,player_id,profile,rank_points,likes,role FROM players WHERE username=%s",(u,)).fetchone()
    profile=dict(p.get("profile") or {})
    badges=set(profile.get("badges") or [])
    with db() as c:
        owner_friend=c.execute("SELECT 1 FROM friendships f JOIN players o ON o.username=f.friend WHERE f.owner=%s AND o.role='owner' AND f.status='accepted' UNION SELECT 1 FROM friendships f JOIN players o ON o.username=f.owner WHERE f.friend=%s AND o.role='owner' AND f.status='accepted' LIMIT 1",(u,u)).fetchone()
        owner_squad=c.execute("SELECT 1 FROM squad_members m JOIN squads s ON s.id=m.squad_id JOIN players o ON o.username=s.leader WHERE m.username=%s AND o.role='owner' LIMIT 1",(u,)).fetchone()
    if owner_friend:badges.add("OWNER_FRIEND")
    if owner_squad:badges.add("OWNER_SQUAD")
    profile["badges"]=sorted(badges)
    return {**p,"profile":profile,"rank":rank_for(p["rank_points"])}
@app.get("/online")
def online(authorization:Optional[str]=Header(None)):
    current_user(authorization)
    with db() as c: rows=c.execute("SELECT username,player_id,rank_points FROM players WHERE last_seen>%s ORDER BY last_seen DESC LIMIT 100",(time.time()-90,)).fetchall()
    return [{"username":r["username"],"player_id":r["player_id"],"rank":rank_for(r["rank_points"])} for r in rows]
@app.get("/profile/{username}")
def profile(username:str,authorization:Optional[str]=Header(None)):
    current_user(authorization)
    with db() as c:r=c.execute("SELECT username,player_id,profile,rank_points,likes,last_seen FROM players WHERE username=%s",(username,)).fetchone()
    if not r:raise HTTPException(404,"Perfil nÃ£o encontrado")
    public_keys={"bio","avatar","banner","hair","shirt","accessory","dribble","badges","goals","assists","saves","matches","wins","level","xp","dribbles_done","playtime_seconds"}
    public_profile={k:v for k,v in (r["profile"] or {}).items() if k in public_keys}
    return {"username":r["username"],"player_id":r["player_id"],"profile":public_profile,
      "rank":rank_for(r["rank_points"]),"likes":r["likes"],"online":r["last_seen"]>time.time()-90}
@app.put("/profile")
def update_profile(data:ProfileUpdate,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    allowed={"id","goals","assists","saves","matches","wins","coins","rubies","xp","level","claimed_pass","inventory","owned_dribbles","hair","shirt","accessory","dribble","badges","owned_celebrations","celebration","owned_emojis","owned_hairs","equipped_emojis","dribbles_done","playtime_seconds","bio","avatar","banner"}
    clean={k:v for k,v in data.profile.items() if k in allowed}
    if len(str(clean))>350000:raise HTTPException(413,"Perfil muito grande")
    with db() as c:
        row=c.execute("SELECT role,profile FROM players WHERE username=%s",(u,)).fetchone()
        if row:
            existing=dict(row.get("profile") or {})
            # Compras da loja são autoritativas no servidor: sincronização local nunca restaura saldo antigo.
            for currency in ("coins","rubies"):
                clean[currency]=int(existing.get(currency,clean.get(currency,0)))
            for owned_field in ("inventory","owned_dribbles","owned_celebrations","owned_emojis","owned_hairs"):
                merged=list(existing.get(owned_field) or [])
                for value in clean.get(owned_field,[]):
                    if value not in merged: merged.append(value)
                clean[owned_field]=merged
            for counter in ("wins","matches"):
                clean[counter]=max(int(existing.get(counter,0)),int(clean.get(counter,existing.get(counter,0))))
            special={b for b in existing.get("badges",[]) if b in {"OWNER_1V1","OWNER_FRIEND","OWNER_SQUAD"}}
            clean["badges"]=sorted(set(clean.get("badges",[]))|special)
        if row and row["role"]=="owner":
            clean["coins"]=999999999
            clean["rubies"]=999999999
            clean["badges"]=["OWNER","10G","25G","50G","100G","10A","25A","50A","10S","25S","50S","10T","25T","50T","10D","25D","50D","1W","10W","25W"]
        r=c.execute("UPDATE players SET profile=%s::jsonb WHERE username=%s RETURNING profile",(json.dumps(clean,ensure_ascii=False),u)).fetchone()
    return {"saved":True,"profile":r["profile"]}
@app.post("/heartbeat")
def heartbeat(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:c.execute("UPDATE players SET last_seen=%s WHERE username=%s",(time.time(),u))
    return {"online":True}
@app.post("/profile/{username}/like")
def like(username:str,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    if u==username:raise HTTPException(400,"VocÃª nÃ£o pode curtir seu prÃ³prio perfil")
    with db() as c:
        if not c.execute("SELECT 1 FROM players WHERE username=%s",(username,)).fetchone():raise HTTPException(404,"Perfil nÃ£o encontrado")
        inserted=c.execute("INSERT INTO profile_likes(giver,receiver) VALUES(%s,%s) ON CONFLICT DO NOTHING RETURNING giver",(u,username)).fetchone()
        if inserted:c.execute("UPDATE players SET likes=likes+1 WHERE username=%s",(username,))
        r=c.execute("SELECT likes FROM players WHERE username=%s",(username,)).fetchone()
    return {"likes":r["likes"],"already_liked":not bool(inserted)}
@app.get("/leaderboard")
def leaderboard(authorization:Optional[str]=Header(None)):
    current_user(authorization)
    with db() as c:
        rows=c.execute("SELECT username,player_id,rank_points,likes,profile FROM players ORDER BY rank_points DESC,likes DESC LIMIT 100").fetchall()
    return [{"username":r["username"],"player_id":r["player_id"],"likes":r["likes"],"rank":rank_for(r["rank_points"]),"badges":r["profile"].get("badges",[])} for r in rows]
@app.get("/leaderboard/stats")
def leaderboard_stats(authorization:Optional[str]=Header(None)):
    current_user(authorization)
    columns={"goals":"Gols","assists":"Assistencias","saves":"Defesas","dribbles_done":"Dribles","playtime_seconds":"Tempo jogado","wins":"Vitorias"}
    result={}
    with db() as c:
        for key,label in columns.items():
            rows=c.execute("""SELECT username, COALESCE(NULLIF(profile->>%s,''),'0') AS value
                FROM players
                WHERE COALESCE(NULLIF(profile->>%s,''),'0') ~ '^[0-9]+([.][0-9]+)?$'
                ORDER BY COALESCE(NULLIF(profile->>%s,''),'0')::double precision DESC, username ASC
                LIMIT 5""",(key,key,key)).fetchall()
            result[key]=[{"username":r["username"],"value":float(r["value"])} for r in rows]
    return result
@app.get("/players")
def players_directory(q:str="",mode:str="all",authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    q=q.strip()[:32]
    mode=mode if mode in ("all","online","ranked") else "all"
    now=time.time()
    clauses=["username<>%s"]
    params=[u]
    if q:
        clauses.append("username ILIKE %s")
        params.append("%"+q+"%")
    if mode=="online":
        clauses.append("last_seen>%s")
        params.append(now-90)
    elif mode=="ranked":
        clauses.append("rank_points>0")
    order="rank_points DESC, likes DESC, username ASC" if mode=="ranked" else ("last_seen DESC, rank_points DESC" if mode=="online" else "last_seen DESC, rank_points DESC, username ASC")
    with db() as c:
        rows=c.execute("SELECT username,player_id,profile,rank_points,last_seen,likes FROM players WHERE "+" AND ".join(clauses)+" ORDER BY "+order+" LIMIT 60",tuple(params)).fetchall()
    public_keys={"bio","avatar","banner","hair","shirt","accessory","dribble","badges","goals","assists","saves","matches","wins","level","xp","dribbles_done","playtime_seconds"}
    result=[]
    for r in rows:
        profile={k:v for k,v in (r["profile"] or {}).items() if k in public_keys}
        result.append({"username":r["username"],"player_id":r["player_id"],"profile":profile,
          "rank":rank_for(r["rank_points"]),"online":r["last_seen"]>now-90,"likes":r["likes"]})
    return result

GIFT_DRIBBLES={"Pedalada","ElÃ¡stico","ChapÃ©u","Corte Seco","Caneta","Lambreta","Giro 360","Finta RelÃ¢mpago","Drible Fantasma","Corte Croqueta","Pedalada Dupla","ElÃ¡stico Invertido","Finta Neon","Giro do Rei","ChapÃ©u Duplo"}
GIFT_CELEBRATIONS={"ClÃ¡ssica","Salto do Craque","Deslizada","CoraÃ§Ã£o","DanÃ§a Neon","Rei do Campo","Raio Vitorioso","Giro CÃ³smico","Pose de Lenda","Chuva de Estrelas","DanÃ§a Pixel","Soco no Ar","Congelou","ExplosÃ£o Neon","CoraÃ§Ã£o Dourado","Toque de MÃ¡gica"}
GIFT_ACCESSORIES={"BonÃ© Neon","Coroa Dourada","Coroa Rubi","Coroa Safira","Coroa Esmeralda","Chifres de Fogo","Chifres de Gelo","Orelhas de Gato","Orelhas de Coelho","MÃ¡scara Ninja","MÃ¡scara Oni","Ã“culos Pixel","Ã“culos Estrela","Ã“culos Dourados","Fone Gamer","Headset Neon","Tiara Rosa","Tiara Celeste","Bandana Vermelha","Bandana Azul","Capuz Sombrio","Capuz Fantasma","Halo Celestial","Asas de Anjo","Asas DemonÃ­acas","Mochila Foguete","Mochila DragÃ£o","Mochila TubarÃ£o","Espada nas Costas","Katana Neon","Aura de Raios","Aura de Fogo","Aura de Gelo","Aura CÃ³smica","Rastro de Estrelas","Rastro de Chamas","Luvas Douradas","Luvas de Boxe","Bracelete Rubi","Bracelete Safira","Cachecol de Inverno","Cachecol Flamejante","Capa Real","Capa Sombria","Capa GalÃ¡ctica","Ombreira Dourada","Ombreira Espinhosa","Asas Cyber","Coroa Pixel","ChapÃ©u de Mago","ChapÃ©u Pirata","ChapÃ©u de Cowboy","MÃ¡scara de Raposa","MÃ¡scara de Lobo","MÃ¡scara de DragÃ£o","Pet Mini Slime","Pet Mini Fantasma","Pet Mini DragÃ£o","Pet Capivara","Pet Foguinho","PartÃ­culas Rosa","PartÃ­culas Azuis","PartÃ­culas Douradas","PartÃ­culas Arco-Ãris","Capacete Cyber","Coroa de Cristal","ChapÃ©u Samurai","ChapÃ©u de Chef","ChapÃ©u de Festa","MÃ¡scara Tech","MÃ¡scara de Caveira","Ã“culos VR","Ã“culos CoraÃ§Ã£o","Ã“culos Estilo","Chifres GalÃ¡cticos","Orelhas de Raposa","Orelhas de Urso","Aurora Boreal","Aura ElÃ©trica","Aura Sombria","Aura Solar","Rastro de Neon","Rastro Congelante","Mochila Jetpack","Mochila TÃ¡tica","Escudo nas Costas","Arco de Energia","Asas de FÃªnix","Asas de Cristal","Capa de Lenda","Capa de FÃªnix","Cachecol Neon","Gravata Dourada","Colar de Rubi","Luvas Neon","Luvas de Gelo","Manoplas Cyber","Ombreira Neon","Ombreira de DragÃ£o","Pet Corujinha","Pet Raposinha","Pet Pinguim","Pet RobÃ´","Pet Estrelinha"}

SHOP_HAIRS=["Degradê Prata","Moicano Neon","Cacheado Roxo","Tranças Douradas","Corte Cyber","Topete Flamejante","Black Power Azul","Rabo de Cavalo Rosa","Cabelo Cristal","Corte Lendário"]
SHOP_ACCESSORIES=sorted(GIFT_ACCESSORIES)[:55]
SHOP_DRIBBLES=sorted(GIFT_DRIBBLES)
SHOP_EMOTES=sorted(GIFT_CELEBRATIONS)[:12]
SHOP_REACTIONS=["angry","ball","clap","clown","cool","cry","devil","fire"]
SHOP_CATALOG=[]
for item in SHOP_ACCESSORIES: SHOP_CATALOG.append({"id":"accessory:"+item,"kind":"accessory","item":item,"category":"Acessórios"})
for item in SHOP_DRIBBLES: SHOP_CATALOG.append({"id":"dribble:"+item,"kind":"dribble","item":item,"category":"Dribles"})
for item in SHOP_EMOTES: SHOP_CATALOG.append({"id":"celebration:"+item,"kind":"celebration","item":item,"category":"Emotes"})
for item in SHOP_HAIRS: SHOP_CATALOG.append({"id":"hair:"+item,"kind":"hair","item":item,"category":"Cabelos"})
for item in SHOP_REACTIONS: SHOP_CATALOG.append({"id":"emoji:"+item,"kind":"emoji","item":item,"category":"Reações"})
assert len(SHOP_CATALOG)==100, f"Expected 100 items, got {len(SHOP_CATALOG)}"
SHOP_BY_ID={x["id"]:x for x in SHOP_CATALOG}
CARD_CLUBS=["Flamengo","Palmeiras","Corinthians","Santos","São Paulo","Vasco","Botafogo","Fluminense","Grêmio","Internacional","Atlêtico-MG","Cruzeiro","Bahia","Fortaleza","Sport","Ceará","Vitória","Athletico-PR","Bragantino","Goiás"]
CARD_NATIONS=["Brasil","Argentina","Portugal","França","Espanha","Alemanha","Itália","Inglaterra","Uruguai","Colômbia","Marrocos","Japão","Coreia do Sul","México","Estados Unidos","Holanda","Croácia","Senegal","Cabo Verde","Nigéria"]
CARD_CATALOG=[]
for group,teams in (("Clube",CARD_CLUBS),("Seleção",CARD_NATIONS)):
    for team in teams:
        slug=unicodedata.normalize("NFKD",team).encode("ascii","ignore").decode("ascii").lower().replace(" ","-")
        for edition,rarity,overall,currency,price in (("Base","Raro",78,"coins",1800),("Elite","Épico",88,"coins",4200),("Lenda","Lendário",96,"rubies",18)):
            CARD_CATALOG.append({"id":f"{group.lower()}:{slug}:{edition.lower()}","name":team,"group":group,"edition":edition,"rarity":rarity,"overall":overall,"currency":currency,"price":price,"goals":0,"assists":0,"saves":0})
assert len(CARD_CATALOG)==120
CARD_BY_ID={x["id"]:x for x in CARD_CATALOG}
def shop_pricing(entry):
    kind=entry["kind"];item=entry["item"]
    normalized=unicodedata.normalize("NFKD",item).encode("ascii","ignore").decode("ascii").lower()
    premium=kind in ("hair","emoji") or any(token in normalized for token in ("rubi","fenix","lenda","cristal"))
    price=(8 if kind=="hair" else 5 if kind=="emoji" else 12) if premium else (900 if kind=="accessory" else 700 if kind=="dribble" else 650)
    rarity="Lendário" if premium and price>=8 else ("Épico" if premium else "Raro")
    return {"currency":"rubies" if premium else "coins","price":price,"rarity":rarity}
def shop_rotation(now=None):
    bucket=int((time.time() if now is None else now)//7200)
    # 24 ofertas globais, iguais para todos e sem limite de estoque.
    ordered=sorted(SHOP_CATALOG,key=lambda x:hashlib.sha256(f"{bucket}:{x['id']}".encode()).hexdigest())
    chosen=[]
    for kind in ("dribble","accessory","hair","celebration","emoji"):
        chosen.extend([x for x in ordered if x["kind"]==kind][:3])
    chosen_ids={x["id"] for x in chosen}
    chosen.extend([x for x in ordered if x["id"] not in chosen_ids][:9])
    offers=[{**x,**shop_pricing(x)} for x in chosen]
    return {"rotation":bucket,"next_rotation":(bucket+1)*7200,"items":offers,"total_catalog":len(SHOP_CATALOG),"rubies_packs":[{"rubies":25,"price_brl":None},{"rubies":60,"price_brl":None},{"rubies":140,"price_brl":None},{"rubies":320,"price_brl":None}],"payments_enabled":False}
@app.get("/shop")
def get_shop(authorization:Optional[str]=Header(None)):
    current_user(authorization)
    return shop_rotation()
@app.post("/shop/purchase")
def shop_purchase(data:dict,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    item_id=str(data.get("item_id",""))[:120]
    entry=SHOP_BY_ID.get(item_id)
    if not entry: raise HTTPException(400,"Item não encontrado na loja")
    rotation=shop_rotation()
    if item_id not in {x["id"] for x in rotation["items"]}:
        raise HTTPException(409,"A vitrine mudou. Atualize a loja e tente novamente.")
    kind=entry["kind"]; item=entry["item"]
    pricing=shop_pricing(entry);currency=pricing["currency"];price=pricing["price"]
    field={"accessory":"inventory","dribble":"owned_dribbles","celebration":"owned_celebrations","hair":"owned_hairs","emoji":"owned_emojis"}[kind]
    with db() as c:
        row=c.execute("SELECT profile,role FROM players WHERE username=%s FOR UPDATE",(u,)).fetchone()
        if not row: raise HTTPException(404,"Conta não encontrada")
        profile=dict(row.get("profile") or {})
        owned=list(profile.get(field) or (["Sem acessório"] if field=="inventory" else []))
        if item in owned: raise HTTPException(409,"Você já possui este item")
        balance=int(profile.get(currency,0))
        if row.get("role")=="owner": balance=999999999
        if balance<price: raise HTTPException(402,"Saldo insuficiente")
        if row.get("role")!="owner": profile[currency]=balance-price
        owned.append(item);profile[field]=owned
        c.execute("UPDATE players SET profile=%s::jsonb WHERE username=%s",(json.dumps(profile,ensure_ascii=False),u))
    return {"purchased":True,"item":item,"kind":kind,"currency":currency,"price":price,"profile":profile}


@app.get("/cards")
def get_cards(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        row=c.execute("SELECT profile,role FROM players WHERE username=%s",(u,)).fetchone()
    profile=dict(row.get("profile") or {}) if row else {}
    owned=list(profile.get("owned_cards") or [])
    owner_card=bool(row and row.get("role")=="owner")
    cards=list(CARD_CATALOG)
    if owner_card:
        owned.append("owner:supercopa")
        cards.insert(0,{"id":"owner:supercopa","name":u,"group":"Criador","edition":"OWNER EXCLUSIVE","rarity":"OWNER","overall":99,"currency":"rubies","price":0,"goals":0,"assists":0,"saves":0})
    return {"cards":cards,"owned":owned,"equipped":profile.get("equipped_card",""),"owner_card":owner_card}

@app.post("/cards/purchase")
def purchase_card(data:dict,authorization:Optional[str]=Header(None)):
    u=current_user(authorization); card_id=str(data.get("card_id",""))[:120]
    card=CARD_BY_ID.get(card_id)
    if not card: raise HTTPException(404,"Carta n?o encontrada")
    with db() as c:
        row=c.execute("SELECT profile,role FROM players WHERE username=%s FOR UPDATE",(u,)).fetchone()
        if not row: raise HTTPException(404,"Conta n?o encontrada")
        profile=dict(row.get("profile") or {}); owned=list(profile.get("owned_cards") or [])
        if card_id in owned: raise HTTPException(409,"Voc? j? possui esta carta")
        currency=card["currency"]; balance=int(profile.get(currency,0))
        if row.get("role")=="owner": balance=10**12
        if balance<card["price"]: raise HTTPException(402,"Saldo insuficiente")
        if row.get("role")!="owner": profile[currency]=balance-card["price"]
        owned.append(card_id);profile["owned_cards"]=owned
        if not profile.get("equipped_card"):profile["equipped_card"]=card_id
        c.execute("UPDATE players SET profile=%s::jsonb WHERE username=%s",(json.dumps(profile,ensure_ascii=False),u))
    return {"purchased":True,"card":card,"profile":profile}

@app.post("/owner/gift")
def owner_gift(data:OwnerGift,authorization:Optional[str]=Header(None)):
    sender=current_user(authorization)
    if sender==data.username:raise HTTPException(400,"Escolha outro jogador para receber o presente")
    if data.kind not in {"coins","rubies","accessory","celebration","dribble","emoji"}:
        raise HTTPException(400,"Tipo de presente invÃ¡lido")
    if data.kind in {"coins","rubies"}:
        if data.item:raise HTTPException(400,"Moedas e rubis nÃ£o precisam de item")
        item=""
    else:
        if data.amount!=1:raise HTTPException(400,"Itens cosmÃ©ticos sÃ£o enviados individualmente")
        allowed={"accessory":GIFT_ACCESSORIES,"celebration":GIFT_CELEBRATIONS,"dribble":GIFT_DRIBBLES,"emoji":set(EMOJI_CATALOG)}[data.kind]
        if data.item not in allowed:raise HTTPException(400,"Item nÃ£o encontrado no catÃ¡logo")
        item=data.item
    with db() as c:
        actor=c.execute("SELECT role FROM players WHERE username=%s",(sender,)).fetchone()
        if not actor or actor["role"]!="owner":raise HTTPException(403,"Somente a conta OWNER pode enviar presentes")
        if not c.execute("SELECT 1 FROM players WHERE username=%s",(data.username,)).fetchone():
            raise HTTPException(404,"Jogador nÃ£o encontrado")
        gift=c.execute("INSERT INTO owner_gifts(sender,receiver,kind,item,amount) VALUES(%s,%s,%s,%s,%s) RETURNING id,created_at",(sender,data.username,data.kind,item,data.amount)).fetchone()
    return {"sent":True,"gift_id":gift["id"],"receiver":data.username,"kind":data.kind,"item":item,"amount":data.amount,"created_at":gift["created_at"].isoformat()}

@app.get("/owner/gifts")
def owner_gift_history(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        actor=c.execute("SELECT role FROM players WHERE username=%s",(u,)).fetchone()
        if not actor or actor["role"]!="owner":raise HTTPException(403,"Somente a conta OWNER pode consultar os presentes")
        rows=c.execute("SELECT id,receiver,kind,item,amount,created_at FROM owner_gifts WHERE sender=%s ORDER BY id DESC LIMIT 40",(u,)).fetchall()
    return [{"id":r["id"],"receiver":r["receiver"],"kind":r["kind"],"item":r["item"],"amount":r["amount"],"created_at":r["created_at"].isoformat()} for r in rows]

@app.get("/gifts/inbox")
def gifts_inbox(after_id:int=0,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        gifts=c.execute("SELECT id,sender,kind,item,amount,created_at FROM owner_gifts WHERE receiver=%s AND claimed_at IS NULL AND id>%s ORDER BY id LIMIT 30",(u,max(0,after_id))).fetchall()
    return {"gifts":[{"id":g["id"],"sender":g["sender"],"kind":g["kind"],"item":g["item"],"amount":g["amount"],"created_at":g["created_at"].isoformat()} for g in gifts]}

@app.post("/gifts/claim/{gift_id}")
def gifts_claim(gift_id:int,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        g=c.execute("SELECT id,kind,item,amount FROM owner_gifts WHERE id=%s AND receiver=%s AND claimed_at IS NULL FOR UPDATE",(gift_id,u)).fetchone()
        if not g:raise HTTPException(404,"Presente nÃ£o encontrado ou jÃ¡ resgatado")
        row=c.execute("SELECT profile FROM players WHERE username=%s FOR UPDATE",(u,)).fetchone()
        profile=dict((row or {}).get("profile") or {})
        kind=g["kind"];item=g["item"];amount=int(g["amount"])
        if kind in {"coins","rubies"}:profile[kind]=int(profile.get(kind,0))+amount
        else:
            field={"accessory":"inventory","celebration":"owned_celebrations","dribble":"owned_dribbles","emoji":"owned_emojis"}.get(kind)
            if not field:raise HTTPException(400,"Presente invÃ¡lido")
            owned=list(profile.get(field) or (["Sem acessÃ³rio"] if field=="inventory" else []))
            if item not in owned:owned.append(item)
            profile[field]=owned
        c.execute("UPDATE players SET profile=%s::jsonb WHERE username=%s",(json.dumps(profile,ensure_ascii=False),u))
        c.execute("UPDATE owner_gifts SET claimed_at=NOW() WHERE id=%s",(gift_id,))
    return {"claimed":True,"kind":kind,"item":item,"amount":amount,"profile":profile}

@app.get("/players/search")
def players_search(q:str,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    q=q.strip()[:32]
    if len(q)<2: return []
    with db() as c:
        rows=c.execute("""SELECT username,player_id,profile,rank_points,last_seen,likes
          FROM players WHERE username ILIKE %s AND username<>%s
          ORDER BY (last_seen>%s) DESC, username LIMIT 30""",
          ("%"+q+"%",u,time.time()-90)).fetchall()
    public_keys={"bio","avatar","banner","hair","shirt","accessory","dribble","badges","goals","assists","saves","matches","wins","level","xp","dribbles_done","playtime_seconds"}
    return [{"username":r["username"],"player_id":r["player_id"],
      "profile":{k:v for k,v in (r["profile"] or {}).items() if k in public_keys},
      "rank":rank_for(r["rank_points"]),"online":r["last_seen"]>time.time()-90,"likes":r["likes"]} for r in rows]
@app.post("/friends/add")
def add_friend(data:Username,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    if u==data.username:raise HTTPException(400,"NÃ£o Ã© possÃ­vel adicionar vocÃª mesmo")
    with db() as c:
        if not c.execute("SELECT 1 FROM players WHERE username=%s",(data.username,)).fetchone():raise HTTPException(404,"Jogador nÃ£o encontrado")
        existing=c.execute("SELECT status FROM friendships WHERE owner=%s AND friend=%s",(u,data.username)).fetchone()
        if existing and existing["status"]=="accepted":return {"sent":False,"already_friends":True}
        reverse=c.execute("SELECT status FROM friendships WHERE owner=%s AND friend=%s",(data.username,u)).fetchone()
        if reverse and reverse["status"]=="pending":
            c.execute("UPDATE friendships SET status='accepted' WHERE owner=%s AND friend=%s",(data.username,u))
            c.execute("INSERT INTO friendships(owner,friend,status) VALUES(%s,%s,'accepted') ON CONFLICT(owner,friend) DO UPDATE SET status='accepted'",(u,data.username))
            return {"sent":False,"accepted":True}
        if existing and existing["status"]=="pending":return {"sent":False,"already_pending":True}
        c.execute("INSERT INTO friendships(owner,friend,status) VALUES(%s,%s,'pending') ON CONFLICT(owner,friend) DO UPDATE SET status='pending'",(u,data.username))
    return {"sent":True}
@app.get("/friends")
def friends(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:r=c.execute("SELECT f.friend AS username,p.player_id,p.last_seen,p.rank_points,f.status FROM friendships f JOIN players p ON p.username=f.friend WHERE f.owner=%s AND f.status='accepted'",(u,)).fetchall()
    return [{"username":x["username"],"player_id":x["player_id"],"online":x["last_seen"]>time.time()-90,"status":x["status"],"rank":rank_for(x["rank_points"])} for x in r]
@app.get("/friends/requests")
def friend_requests(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:r=c.execute("SELECT f.owner AS username,p.player_id,p.rank_points FROM friendships f JOIN players p ON p.username=f.owner WHERE f.friend=%s AND f.status='pending'",(u,)).fetchall()
    return [{"username":x["username"],"player_id":x["player_id"],"rank":rank_for(x["rank_points"])} for x in r]
@app.post("/friends/accept")
def accept_friend(data:Username,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        r=c.execute("UPDATE friendships SET status='accepted' WHERE owner=%s AND friend=%s AND status='pending' RETURNING owner",(data.username,u)).fetchone()
        if not r:raise HTTPException(404,"Pedido de amizade nÃ£o encontrado")
        c.execute("INSERT INTO friendships(owner,friend,status) VALUES(%s,%s,'accepted') ON CONFLICT(owner,friend) DO UPDATE SET status='accepted'",(u,data.username))
    return {"accepted":True}
@app.post("/squad/create")
def squad_create(data:SquadCreate,authorization:Optional[str]=Header(None)):
    u=current_user(authorization);sid=secrets.token_hex(6).upper()
    with db() as c:
        if c.execute("SELECT 1 FROM squad_members WHERE username=%s",(u,)).fetchone():raise HTTPException(409,"VocÃª jÃ¡ estÃ¡ em um squad")
        c.execute("INSERT INTO squads(id,leader,name) VALUES(%s,%s,%s)",(sid,u,data.name))
        c.execute("INSERT INTO squad_members(squad_id,username) VALUES(%s,%s)",(sid,u))
    return {"squad_id":sid,"name":data.name,"leader":u}
@app.get("/squad")
def squad(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        s=c.execute("SELECT s.id,s.name,s.leader FROM squad_members m JOIN squads s ON s.id=m.squad_id WHERE m.username=%s",(u,)).fetchone()
        if not s:return {"squad":None}
        members=c.execute("SELECT p.username,p.last_seen,p.rank_points FROM squad_members m JOIN players p ON p.username=m.username WHERE m.squad_id=%s",(s["id"],)).fetchall()
    return {"squad":s,"members":[{"username":m["username"],"online":m["last_seen"]>time.time()-90,"rank":rank_for(m["rank_points"])} for m in members]}
@app.post("/squad/invite")
def squad_invite(data:Invite,authorization:Optional[str]=Header(None)):
    u=current_user(authorization);iid=secrets.token_hex(8)
    with db() as c:
        s=c.execute("SELECT squad_id FROM squad_members WHERE username=%s",(u,)).fetchone()
        if not s:raise HTTPException(400,"Crie ou entre em um squad primeiro")
        if data.username==u:raise HTTPException(400,"VocÃª nÃ£o pode convidar a si mesmo")
        if not c.execute("SELECT 1 FROM players WHERE username=%s",(data.username,)).fetchone():raise HTTPException(404,"Jogador nÃ£o encontrado")
        if c.execute("SELECT 1 FROM squad_members WHERE username=%s",(data.username,)).fetchone():raise HTTPException(409,"Esse jogador jÃ¡ estÃ¡ em um squad")
        c.execute("INSERT INTO squad_invites(id,squad_id,sender,receiver) VALUES(%s,%s,%s,%s)",(iid,s["squad_id"],u,data.username))
    return {"invite_id":iid,"sent":True}
@app.get("/squad/invites")
def squad_invites(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:r=c.execute("SELECT i.id,i.squad_id,i.sender,s.name FROM squad_invites i JOIN squads s ON s.id=i.squad_id WHERE i.receiver=%s AND i.status='pending'",(u,)).fetchall()
    return r
@app.post("/squad/accept")
def squad_accept(data:InviteAccept,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        if c.execute("SELECT 1 FROM squad_members WHERE username=%s",(u,)).fetchone():raise HTTPException(409,"VocÃª jÃ¡ estÃ¡ em um squad")
        inv=c.execute("SELECT squad_id FROM squad_invites WHERE id=%s AND receiver=%s AND status='pending'",(data.invite_id,u)).fetchone()
        if not inv:raise HTTPException(404,"Convite nÃ£o encontrado")
        c.execute("SELECT id FROM squads WHERE id=%s FOR UPDATE",(inv["squad_id"],)).fetchone()
        count=c.execute("SELECT COUNT(*) AS n FROM squad_members WHERE squad_id=%s",(inv["squad_id"],)).fetchone()["n"]
        if count>=5:raise HTTPException(409,"Squad cheio")
        c.execute("INSERT INTO squad_members(squad_id,username) VALUES(%s,%s)",(inv["squad_id"],u))
        c.execute("UPDATE squad_invites SET status='accepted' WHERE id=%s",(data.invite_id,))
    return {"joined":True}
@app.get("/squads/search")
def squads_search(q:str="",authorization:Optional[str]=Header(None)):
    u=current_user(authorization);term="%"+q.strip()[:32]+"%"
    with db() as c:
        rows=c.execute("""SELECT s.id,s.name,s.leader,COUNT(m.username) AS members,
            COALESCE(p.last_seen,0) AS leader_seen
            FROM squads s JOIN players p ON p.username=s.leader
            LEFT JOIN squad_members m ON m.squad_id=s.id
            WHERE (s.name ILIKE %s OR s.leader ILIKE %s)
            GROUP BY s.id,s.name,s.leader,p.last_seen
            HAVING COUNT(m.username)<5
            ORDER BY (p.last_seen>%s) DESC,COUNT(m.username) DESC,s.name LIMIT 40""",
            (term,term,time.time()-90)).fetchall()
    return [{"id":r["id"],"name":r["name"],"leader":r["leader"],"members":r["members"],"leader_online":r["leader_seen"]>time.time()-90} for r in rows]
@app.post("/squad/request")
def squad_request(data:SquadJoinRequest,authorization:Optional[str]=Header(None)):
    u=current_user(authorization);rid=secrets.token_hex(8)
    with db() as c:
        if c.execute("SELECT 1 FROM squad_members WHERE username=%s",(u,)).fetchone():raise HTTPException(409,"VocÃª jÃ¡ estÃ¡ em um squad")
        s=c.execute("SELECT s.leader,(SELECT COUNT(*) FROM squad_members WHERE squad_id=s.id) AS members FROM squads s WHERE s.id=%s",(data.squad_id,)).fetchone()
        if not s:raise HTTPException(404,"Squad nÃ£o encontrado")
        if s["members"]>=5:raise HTTPException(409,"Esse squad estÃ¡ cheio")
        if s["leader"]==u:raise HTTPException(400,"VocÃª jÃ¡ Ã© lÃ­der desse squad")
        pending=c.execute("SELECT id FROM squad_join_requests WHERE squad_id=%s AND sender=%s AND status='pending'",(data.squad_id,u)).fetchone()
        if pending:return {"sent":True,"already_pending":True}
        c.execute("INSERT INTO squad_join_requests(id,squad_id,sender,receiver) VALUES(%s,%s,%s,%s)",(rid,data.squad_id,u,s["leader"]))
    return {"sent":True,"request_id":rid}
@app.get("/squad/requests")
def squad_requests(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        rows=c.execute("""SELECT r.id,r.squad_id,r.sender,s.name FROM squad_join_requests r
            JOIN squads s ON s.id=r.squad_id WHERE r.receiver=%s AND r.status='pending'
            ORDER BY r.created_at DESC""",(u,)).fetchall()
    return rows
@app.post("/squad/request/accept")
def squad_request_accept(data:SquadJoinAccept,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        req=c.execute("""SELECT r.id,r.squad_id FROM squad_join_requests r
            WHERE r.sender=%s AND r.receiver=%s AND r.status='pending' FOR UPDATE""",(data.username,u)).fetchone()
        if not req:raise HTTPException(404,"Pedido de entrada nÃ£o encontrado")
        s=c.execute("SELECT leader FROM squads WHERE id=%s FOR UPDATE",(req["squad_id"],)).fetchone()
        if not s or s["leader"]!=u:raise HTTPException(403,"Somente o lÃ­der pode aceitar pedidos")
        if c.execute("SELECT 1 FROM squad_members WHERE username=%s",(data.username,)).fetchone():
            c.execute("UPDATE squad_join_requests SET status='accepted' WHERE id=%s",(req["id"],))
            return {"joined":True,"already_member":True}
        count=c.execute("SELECT COUNT(*) AS n FROM squad_members WHERE squad_id=%s",(req["squad_id"],)).fetchone()["n"]
        if count>=5:raise HTTPException(409,"Squad cheio")
        c.execute("INSERT INTO squad_members(squad_id,username) VALUES(%s,%s)",(req["squad_id"],data.username))
        c.execute("UPDATE squad_join_requests SET status='accepted' WHERE id=%s",(req["id"],))
    return {"joined":True}
@app.post("/squad/leave")
def squad_leave(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        s=c.execute("SELECT s.id,s.leader FROM squads s JOIN squad_members m ON m.squad_id=s.id WHERE m.username=%s",(u,)).fetchone()
        if not s:return {"left":False,"message":"VocÃª nÃ£o estÃ¡ em um squad"}
        if s["leader"]==u:
            c.execute("DELETE FROM squads WHERE id=%s",(s["id"],))
        else:
            c.execute("DELETE FROM squad_members WHERE squad_id=%s AND username=%s",(s["id"],u))
            c.execute("UPDATE squad_join_requests SET status='cancelled' WHERE squad_id=%s AND sender=%s AND status='pending'",(s["id"],u))
    return {"left":True,"disbanded":s["leader"]==u}

EMOJI_CATALOG={
 "laugh":"ðŸ˜‚","cry":"ðŸ˜­","love":"ðŸ˜","cool":"ðŸ˜Ž","fire":"ðŸ”¥","ball":"âš½",
 "crown":"ðŸ‘‘","skull":"ðŸ’€","clown":"ðŸ¤¡","devil":"ðŸ˜ˆ","ice":"ðŸ¥¶","mind":"ðŸ¤¯",
 "clap":"ðŸ‘","strong":"ðŸ’ª","heart":"â¤ï¸","broken":"ðŸ’”","handshake":"ðŸ¤","target":"ðŸŽ¯",
 "rocket":"ðŸš€","spark":"âœ¨","angry":"ðŸ˜¤","party":"ðŸ¥³","monkey":"ðŸ™ˆ","salute":"ðŸ«¡",
 "goat":"ðŸ","lightning":"âš¡","hundred":"ðŸ’¯","glove":"ðŸ§¤","wink":"ðŸ˜‰","star":"â­"
}
class ChatMessage(BaseModel):
    body:str=Field(default="",max_length=180)
    emoji:str=Field(default="",max_length=24)
    after_id:int=Field(default=0,ge=0)
def clean_chat(data):
    body=data.body.strip()
    emoji=data.emoji.strip()
    if len(body)>180:raise HTTPException(422,"Mensagem muito longa")
    if not body and emoji not in EMOJI_CATALOG:raise HTTPException(400,"Escolha uma mensagem ou reaÃ§Ã£o vÃ¡lida")
    if emoji and emoji not in EMOJI_CATALOG:raise HTTPException(400,"ReaÃ§Ã£o invÃ¡lida")
    return body,emoji
def require_owned_emoji(c,user,emoji):
    if not emoji:return
    row=c.execute("SELECT profile FROM players WHERE username=%s",(user,)).fetchone()
    profile=(row or {}).get("profile") or {}
    if emoji not in profile.get("owned_emojis",["laugh","cry","love","cool"]):
        raise HTTPException(403,"VocÃª ainda nÃ£o desbloqueou esse emoji")
@app.get("/ranked/chat/{match_id}")
def ranked_chat_get(match_id:str,after_id:int=0,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        m=c.execute("SELECT player_a,player_b FROM ranked_matches WHERE id=%s",(match_id,)).fetchone()
        if not m or u not in (m["player_a"],m["player_b"]):raise HTTPException(404,"Partida nÃ£o encontrada")
        rows=c.execute("""SELECT id,sender,body,emoji,created_at FROM ranked_chat
            WHERE match_id=%s AND id>%s ORDER BY id LIMIT 60""",(match_id,after_id)).fetchall()
    return [{"id":r["id"],"sender":r["sender"],"body":r["body"],"emoji":r["emoji"],"created_at":r["created_at"].isoformat()} for r in rows]
@app.post("/ranked/chat/{match_id}")
def ranked_chat_send(match_id:str,data:ChatMessage,authorization:Optional[str]=Header(None)):
    u=current_user(authorization);body,emoji=clean_chat(data)
    with db() as c:
        m=c.execute("SELECT player_a,player_b,status FROM ranked_matches WHERE id=%s",(match_id,)).fetchone()
        if not m or u not in (m["player_a"],m["player_b"]):raise HTTPException(404,"Partida nÃ£o encontrada")
        if m["status"]!="playing":raise HTTPException(409,"Partida encerrada")
        require_owned_emoji(c,u,emoji)
        row=c.execute("""INSERT INTO ranked_chat(match_id,sender,body,emoji)
            VALUES(%s,%s,%s,%s) RETURNING id,sender,body,emoji,created_at""",(match_id,u,body,emoji)).fetchone()
    return {"id":row["id"],"sender":row["sender"],"body":row["body"],"emoji":row["emoji"]}
@app.get("/squad/chat")
def squad_chat_get(after_id:int=0,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        s=c.execute("SELECT squad_id FROM squad_members WHERE username=%s",(u,)).fetchone()
        if not s:raise HTTPException(403,"Entre em um squad para usar o chat")
        rows=c.execute("""SELECT id,sender,body,emoji,created_at FROM squad_chat
            WHERE squad_id=%s AND id>%s ORDER BY id LIMIT 60""",(s["squad_id"],after_id)).fetchall()
    return [{"id":r["id"],"sender":r["sender"],"body":r["body"],"emoji":r["emoji"],"created_at":r["created_at"].isoformat()} for r in rows]
@app.post("/squad/chat")
def squad_chat_send(data:ChatMessage,authorization:Optional[str]=Header(None)):
    u=current_user(authorization);body,emoji=clean_chat(data)
    with db() as c:
        s=c.execute("SELECT squad_id FROM squad_members WHERE username=%s",(u,)).fetchone()
        if not s:raise HTTPException(403,"Entre em um squad para usar o chat")
        require_owned_emoji(c,u,emoji)
        row=c.execute("""INSERT INTO squad_chat(squad_id,sender,body,emoji)
            VALUES(%s,%s,%s,%s) RETURNING id,sender,body,emoji""",(s["squad_id"],u,body,emoji)).fetchone()
    return dict(row)

@app.get("/ranked/ping")
def ranked_ping(authorization:Optional[str]=Header(None)):
    # Mede ida e volta HTTP/autentica??o sem aguardar PostgreSQL.
    current_user(authorization)
    return {"ok":True,"server_time":time.time()}

def _ranked_try_match(c,u,enqueue=False):
    me=c.execute("SELECT rank_points,role FROM players WHERE username=%s",(u,)).fetchone()
    if not me: raise HTTPException(404,"Conta não encontrada")
    now=time.time()
    # Cada consulta da fila/status confirma a presenca ativa do cliente.
    c.execute("UPDATE players SET last_seen=%s WHERE username=%s",(now,u))
    c.execute("DELETE FROM ranked_queue WHERE queued_at < %s",(now-900,))
    stale=c.execute("""UPDATE ranked_matches m SET status='cancelled'
        WHERE (m.player_a=%s OR m.player_b=%s) AND m.status IN ('waiting','playing')
          AND EXISTS (SELECT 1 FROM players op WHERE op.username=CASE WHEN m.player_a=%s THEN m.player_b ELSE m.player_a END AND COALESCE(op.last_seen,0)<=%s)
        RETURNING id""",(u,u,u,now-45)).fetchall()
    if stale:
        with RANKED_CACHE_LOCK:
            for old_match in stale:RANKED_CACHE.pop(old_match["id"],None)
    # O adversario que criou a partida ja saiu da fila; entrega a mesma partida
    # ao outro cliente enquanto a criacao e a presenca de jogo ainda sao recentes.
    active=c.execute("""SELECT m.id,m.player_a,m.player_b,m.status
        FROM ranked_matches m JOIN players op
          ON op.username=CASE WHEN m.player_a=%s THEN m.player_b ELSE m.player_a END
        WHERE (m.player_a=%s OR m.player_b=%s) AND m.status='playing'
          AND m.created_at>NOW()-INTERVAL '5 minutes' AND COALESCE(op.last_seen,0)>%s
          AND COALESCE(LOWER(op.role),'player') IN ('player','owner')
          AND LOWER(op.username) NOT IN ('bot','supercopa_bot','npc','cpu','ia')
          AND LOWER(op.username) !~ '^(bot|cpu|npc|ia|ai)[_-]?'
          AND COALESCE(op.profile->>'is_bot','false')<>'true'
          AND COALESCE(op.profile->>'bot','false')<>'true'
        ORDER BY m.created_at DESC LIMIT 1""",(u,u,u,now-45)).fetchone()
    if active:
        active_opponent=active["player_b"] if active["player_a"]==u else active["player_a"]
        return {"queued":False,"match_found":True,"match_id":active["id"],"opponent":active_opponent,"side":"a" if active["player_a"]==u else "b","message":"Partida 1v1 encontrada!"}
    # Nao reaproveita partidas antigas: podem conter adversarios AFK.
    if enqueue:
        old_matches=c.execute("UPDATE ranked_matches SET status='cancelled' WHERE (player_a=%s OR player_b=%s) AND status IN ('waiting','playing') RETURNING id",(u,u)).fetchall()
        if old_matches:
            with RANKED_CACHE_LOCK:
                for old_match in old_matches:RANKED_CACHE.pop(old_match["id"],None)
    if enqueue:
        c.execute("INSERT INTO ranked_queue(username,rank_points,queued_at) VALUES(%s,%s,%s) ON CONFLICT(username) DO UPDATE SET rank_points=EXCLUDED.rank_points,queued_at=EXCLUDED.queued_at",(u,me["rank_points"],now))
    else:
        # Só continua elegível quem ainda está consultando a fila ativamente.
        c.execute("UPDATE ranked_queue SET queued_at=%s,rank_points=%s WHERE username=%s",(now,me["rank_points"],u))
    queued=c.execute("SELECT 1 FROM ranked_queue WHERE username=%s",(u,)).fetchone()
    if not queued:
        return {"queued":False,"match_found":False}
    opponent=c.execute("""SELECT q.username,q.rank_points,p.role
        FROM ranked_queue q JOIN players p ON p.username=q.username
        WHERE q.username<>%s
          AND q.queued_at>%s
          AND COALESCE(p.last_seen,0)>%s
          AND LOWER(q.username) NOT IN ('bot','supercopa_bot','npc','cpu','ia')
          AND LOWER(q.username) !~ '^(bot|cpu|npc|ia|ai)[_-]?'
          AND COALESCE(LOWER(p.role),'player') IN ('player','owner')
          AND COALESCE(p.profile->>'is_bot','false')<>'true'
          AND COALESCE(p.profile->>'bot','false')<>'true'
          AND (%s='owner' OR p.role='owner' OR ABS(q.rank_points-%s)<=250)
        ORDER BY CASE WHEN %s='owner' OR p.role='owner' THEN 0 ELSE 1 END,
                 ABS(q.rank_points-%s),q.queued_at
        LIMIT 1 FOR UPDATE OF q SKIP LOCKED""",
        (u,now-60,now-45,me["role"],me["rank_points"],me["role"],me["rank_points"])).fetchone()
    if not opponent:
        return {"queued":True,"rank":rank_for(me["rank_points"]),"match_found":False,"message":"Na fila 1v1 • esperando outro jogador (sem bots)."}
    mid=secrets.token_hex(12)
    c.execute("DELETE FROM ranked_queue WHERE username IN (%s,%s)",(u,opponent["username"]))
    initial={"a":{"x":180,"y":325},"b":{"x":820,"y":325},"ball":{"x":500,"y":325,"vx":0,"vy":0},"ball_owner_side":None,"ball_authority_side":"a","score":[0,0],"time":180,"last_update":now}
    c.execute("INSERT INTO ranked_matches(id,player_a,player_b,status,state) VALUES(%s,%s,%s,'playing',%s::jsonb)",(mid,u,opponent["username"],json.dumps(initial)))
    with RANKED_CACHE_LOCK:
        RANKED_CACHE[mid]={"player_a":u,"player_b":opponent["username"],"status":"playing","state":copy.deepcopy(initial),"persist_at":time.monotonic()}
    return {"queued":False,"match_found":True,"match_id":mid,"opponent":opponent["username"],"side":"a","message":"Partida 1v1 encontrada!"}

@app.post("/ranked/queue")
def ranked_join(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        c.execute("SELECT pg_advisory_xact_lock(%s)",(20261205,))
        return _ranked_try_match(c,u,enqueue=True)

@app.get("/ranked/status")
def ranked_status(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        c.execute("SELECT pg_advisory_xact_lock(%s)",(20261205,))
        return _ranked_try_match(c,u,enqueue=False)


@app.get("/ranked/state/{match_id}")
def ranked_state_get(match_id:str,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        row=c.execute("SELECT player_a,player_b,status,state FROM ranked_matches WHERE id=%s",(match_id,)).fetchone()
        if not row or u not in (row["player_a"],row["player_b"]):
            raise HTTPException(404,"Partida n?o encontrada")
        return {"status":row["status"],"side":"a" if u==row["player_a"] else "b","state":copy.deepcopy(row["state"] or {})}

def _ranked_merge_state(state,side,data,now):
    state=copy.deepcopy(state or {})
    state.setdefault("a",{"x":180.0,"y":325.0})
    state.setdefault("b",{"x":820.0,"y":325.0})
    state.setdefault("ball",{"x":500.0,"y":325.0,"vx":0.0,"vy":0.0})
    state.setdefault("score",[0,0]);state.setdefault("time",180.0)
    state.setdefault("ball_authority_side","a");state.setdefault("ball_owner_side",None)
    state[side]={"x":float(data.x),"y":float(data.y),"updated":now}
    if side=="a":
        state["score"]=[int(data.score_a),int(data.score_b)]
        state["time"]=float(data.remaining);state["last_update"]=now
        owner=data.ball_owner_side
        incoming_setpiece_at=float(data.setpiece.get("at",0) or 0) if data.setpiece else 0.0
        current_setpiece_at=float((state.get("setpiece") or {}).get("at",0) or 0)
        if data.setpiece and incoming_setpiece_at>current_setpiece_at:
            state["setpiece"]=dict(data.setpiece)
            state["ball"]={"x":float(data.setpiece.get("x",500.0)),"y":float(data.setpiece.get("y",325.0)),"vx":0.0,"vy":0.0}
            state["ball_owner_side"]=None;state["ball_authority_side"]="a"
        elif owner=="a":
            state["ball"]={"x":float(data.ball_x),"y":float(data.ball_y),"vx":float(data.ball_vx),"vy":float(data.ball_vy)}
            state["ball_owner_side"]="a";state["ball_authority_side"]="a"
        elif owner=="b":
            state["ball_owner_side"]="b";state["ball_authority_side"]="b"
        elif state.get("ball_authority_side","a")=="a":
            state["ball"]={"x":float(data.ball_x),"y":float(data.ball_y),"vx":float(data.ball_vx),"vy":float(data.ball_vy)}
            state["ball_owner_side"]=None
        if data.last_touch_side:state["last_touch_side"]=data.last_touch_side
    else:
        owner=data.ball_owner_side
        if owner=="b":
            state["ball"]={"x":float(data.ball_x),"y":float(data.ball_y),"vx":float(data.ball_vx),"vy":float(data.ball_vy)}
            state["ball_owner_side"]="b";state["ball_authority_side"]="b"
            if data.last_touch_side:state["last_touch_side"]=data.last_touch_side
        elif owner=="a":
            state["ball_owner_side"]="a";state["ball_authority_side"]="a"
        elif owner is None and state.get("ball_authority_side","a")=="b":
            state["ball"]={"x":float(data.ball_x),"y":float(data.ball_y),"vx":float(data.ball_vx),"vy":float(data.ball_vy)}
            state["ball_owner_side"]=None
        if data.kick_power is not None:
            state["kick_seq"]=int(state.get("kick_seq",0))+1
            state["kick"]={"seq":state["kick_seq"],"side":"b","x":float(data.ball_x),"y":float(data.ball_y),"dx":float(data.kick_dx or 0.0),"dy":float(data.kick_dy or 0.0),"power":float(data.kick_power),"at":now}
            state["ball"]={"x":float(data.ball_x),"y":float(data.ball_y),"vx":float(data.ball_vx),"vy":float(data.ball_vy)}
            state["ball_owner_side"]=None;state["ball_authority_side"]="b";state["last_touch_side"]="b"
    state["server_updated"]=now
    return state

@app.post("/ranked/state/{match_id}")
def ranked_state_put(match_id:str,data:RankedStateUpdate,authorization:Optional[str]=Header(None)):
    u=current_user(authorization);now=time.time()
    with db() as c:
        row=c.execute("SELECT player_a,player_b,status,state FROM ranked_matches WHERE id=%s FOR UPDATE",(match_id,)).fetchone()
        if not row or u not in (row["player_a"],row["player_b"]):
            raise HTTPException(404,"Partida n?o encontrada")
        side="a" if u==row["player_a"] else "b"
        if row["status"]!="playing":
            if row["status"]=="completed":
                mr=c.execute("SELECT winner,loser,winner_delta,loser_delta FROM match_results WHERE id=%s",(match_id,)).fetchone()
                player=c.execute("SELECT rank_points FROM players WHERE username=%s",(u,)).fetchone()
                delta=(mr["winner_delta"] if mr and (mr["winner"]==u or mr["winner"]=="draw") else mr["loser_delta"] if mr and mr["loser"]==u else 0)
                return {"saved":False,"side":side,"status":"completed","state":copy.deepcopy(row["state"] or {}),"result":{"points_delta":delta,"rank":rank_for(player["rank_points"]) if player else {}}}
            raise HTTPException(409,"Partida encerrada")
        state=_ranked_merge_state(row["state"],side,data,now)
        c.execute("UPDATE ranked_matches SET state=%s::jsonb,updated_at=NOW() WHERE id=%s AND status='playing'",(json.dumps(state,separators=(",",":")),match_id))
        c.execute("UPDATE players SET last_seen=%s WHERE username=%s",(now,u))
    return {"saved":True,"side":side,"status":"playing","state":state}

@app.post("/ranked/finish/{match_id}")
def ranked_finish(match_id:str,authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:
        m=c.execute("SELECT player_a,player_b,status,state FROM ranked_matches WHERE id=%s FOR UPDATE",(match_id,)).fetchone()
        if not m or u!=m["player_a"]:raise HTTPException(403,"Somente o servidor da partida pode finalizar")
        if m["status"]=="completed":
            mr=c.execute("SELECT winner,loser,winner_delta,loser_delta FROM match_results WHERE id=%s",(match_id,)).fetchone()
            player=c.execute("SELECT rank_points FROM players WHERE username=%s",(u,)).fetchone()
            delta=(mr["winner_delta"] if mr and (mr["winner"]==u or mr["winner"]=="draw") else mr["loser_delta"] if mr and mr["loser"]==u else 0)
            return {"completed":True,"already_finished":True,"score":(m["state"] or {}).get("score",[0,0]),"points_delta":delta,"rank":rank_for(player["rank_points"]) if player else {} }
        if m["status"]!="playing":raise HTTPException(409,"Partida nÃ£o estÃ¡ ativa")
        state=m["state"] or {};score=state.get("score",[0,0]);a,b=int(score[0]),int(score[1])
        if abs(a-b)<7 and float(state.get("time",180))>0:
            raise HTTPException(409,"A partida ainda nÃ£o terminou")
        if a>b:da,dbp=25,-15
        elif b>a:da,dbp=-15,25
        else:da=dbp=5
        c.execute("UPDATE players SET rank_points=GREATEST(0,rank_points+%s) WHERE username=%s",(da,m["player_a"]))
        c.execute("UPDATE players SET rank_points=GREATEST(0,rank_points+%s) WHERE username=%s",(dbp,m["player_b"]))
        for player_name in (m["player_a"],m["player_b"]):
            row=c.execute("SELECT profile FROM players WHERE username=%s FOR UPDATE",(player_name,)).fetchone()
            profile=dict((row or {}).get("profile") or {})
            profile["matches"]=int(profile.get("matches",0))+1
            won=((a>b and player_name==m["player_a"]) or (b>a and player_name==m["player_b"]))
            if won:
                profile["wins"]=int(profile.get("wins",0))+1
                opponent=m["player_b"] if player_name==m["player_a"] else m["player_a"]
                opponent_role=c.execute("SELECT role FROM players WHERE username=%s",(opponent,)).fetchone()
                if opponent_role and opponent_role["role"]=="owner":
                    badges=set(profile.get("badges") or []);badges.add("OWNER_1V1");profile["badges"]=sorted(badges)
            c.execute("UPDATE players SET profile=%s::jsonb WHERE username=%s",(json.dumps(profile),player_name))
        c.execute("INSERT INTO match_results(id,winner,loser,winner_delta,loser_delta) VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",(match_id,m["player_a"] if a>b else m["player_b"] if b>a else "draw",m["player_b"] if a>b else m["player_a"] if b>a else "draw",da if a>b else dbp if b>a else 5,dbp if a>b else da if b>a else 5))
        c.execute("UPDATE ranked_matches SET state=%s::jsonb,status='completed',updated_at=NOW() WHERE id=%s",(json.dumps(state,separators=(",",":")),match_id))
        player=c.execute("SELECT rank_points FROM players WHERE username=%s",(u,)).fetchone()
        delta=da if u==m["player_a"] else dbp
    return {"completed":True,"score":[a,b],"points_delta":delta,"points_by_side":{"a":da,"b":dbp},"rank":rank_for(player["rank_points"]) if player else {}}

@app.post("/ranked/leave")
def ranked_leave(authorization:Optional[str]=Header(None)):
    u=current_user(authorization)
    with db() as c:c.execute("DELETE FROM ranked_queue WHERE username=%s",(u,))
    return {"queued":False}

@app.post("/ranked/result")
def ranked_result(data:MatchResult,authorization:Optional[str]=Header(None)):
    current_user(authorization)
    raise HTTPException(501,"Resultado ranqueado bloqueado atÃ© existir validaÃ§Ã£o autoritativa da partida no servidor. Isso evita manipulaÃ§Ã£o de pontos pelo cliente.")

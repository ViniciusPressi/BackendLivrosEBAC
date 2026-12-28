# API DE LIVROS

#POST - adicionar livros (Create)
#GET- buscar dados dos livros (Read)
#PUT - atualizar info dos livros (Update)
# DELETE - Deletar info (Delete)
#CRUD
#poetry init
#poetry add fastapi
#poetry run fastapi dev "arquivo"
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
from typing import Optional
import secrets
import os
import asyncio
import redis
import json
import time
from fastapi import BackgroundTasks
from tasks import fatorial, soma
from celery_app import celery_app
from celery.result import AsyncResult
from kafka_producer import enviar_evento

from sqlalchemy import create_engine, Integer, Column, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit = False, autoflush = False, bind = engine)
Base = declarative_base()

#CONFIGURAÇÃO REDIS

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = os.getenv("REDIS_PORT","6379")

redis_client = redis.Redis(
    host=REDIS_HOST ,
    port=REDIS_PORT,
    db=0,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
)

app = FastAPI(
    title="API de Livros",
    description="API para gerenciar catálogo de livros",
    version="1.0.0",
    contact={"name":"Vinicius", "email":"xxxx@gmail.com"}
)

meu_usuario = os.getenv("meu_usuario")
minha_senha= os.getenv("minha_senha")

security = HTTPBasic()

meus_livros = {}

def autenticar_usuario(credentials: HTTPBasicCredentials = Depends(security)):
    is_username_correct = secrets.compare_digest(credentials.username, meu_usuario)
    is_password_correct= secrets.compare_digest(credentials.password, minha_senha)

    if not (is_username_correct and is_password_correct):
        raise HTTPException(
            status_code=401,
            detail="Usuário ou senha incorretos",
            headers={"WWW-Authenticate" : "Basic"}
        )
            
class LivroDB(Base):
   __tablename__ = "Livros"
   id = Column(Integer,primary_key=True, index=True)
   nome = Column(String, index=True)
   autor = Column(String, index=True)
   ano = Column(Integer)

class Livro(BaseModel):
    nome: str
    autor: str
    ano: int 

Base.metadata.create_all(bind = engine)

async def salvar_livros_redis(
    livros: list[dict] | dict,
    chave: str = "livros",
    ttl: int = 30,
):
    await asyncio.to_thread(
        redis_client.set,
        chave,
        json.dumps(livros),
        ex=ttl,
    )

async def deletar_livros_redis(livros: list[Livro]):
    chaves = await asyncio.to_thread(redis_client.keys, "livros:*")
    chaves.append("livros")
    if chaves:
        await asyncio.to_thread(redis_client.delete, *chaves)

def salvar_livro_redis(livro_id: int, livro:Livro):
    redis_client.set(f"livro:{livro_id}", json.dumps(livro.dict()))

def deletar_livro_redis(livro_id: int):
    redis_client.delete(f"livro:{livro_id}")

def sessao_db():
    db= SessionLocal()
    try:
        yield db
    finally:
        db.close


@app.post("/calcular/soma")
def calcular_soma(a: int, b: int):
   tarefa = soma.delay(a,b)
   redis_client.lpush("tarefas_ids",tarefa.id)
   redis_client.ltrim("tarefas_ids",0,49)
   return {"task_id":tarefa.id,
           "message":"Tarefa de soma enviada para execução"}

@app.post("/calcular/fatorial")
def calcular_fatorial(a: int):
    tarefa = fatorial.delay(a)
    redis_client.lpush("tarefas_ids",tarefa.id)
    redis_client.ltrim("tarefas_ids",0,49)
    return {"task_id":tarefa.id,
           "message":"Tarefa de fatorial enviada para execução"}

@app.get("/tarefas/recentes")
def listar_tarefas_recentes():
    ids = redis_client.lrange("tarefas_ids",0,-1)
    tarefas = []
    for task_id in ids:
        resultado = AsyncResult(task_id, app =celery_app)
        tarefas.append({
            "task_id": task_id,
            "status": resultado.status,
            "resultado": resultado.result if resultado.successful() else None
        })

    return {"tarefas": tarefas}



@app.get("/debug/redis")
def ver_livros_redis():
    chaves = redis_client.keys("livros:*")
    livros = []
    for chave in chaves:
        valor=redis_client.get(chave)
        ttl = redis_client.ttl(chave)

        livros.append({"chave":chave, "valor": json.loads(valor), "ttl":ttl})

    return livros 


@app.get("/livros")
async def get_livros( page: int = 1, limit: int = 10, db: Session = Depends(sessao_db), credentials: HTTPBasicCredentials= Depends(autenticar_usuario)):
   if page < 1 or limit <1: 
       raise HTTPException(status_code=400, detail="Page ou limit inválidos!")

   cache_key = f"livros:page={page}&limite={limit}"
   inicio = time.perf_counter()
   cached = redis_client.get(cache_key)
   if cached:
       tempo_com_cache = time.perf_counter() - inicio
       print(f"Segunda chamada (com cache): {tempo_com_cache * 1000:.2f} ms") # Tempo de execução COM cache
       return json.loads(cached)

   livros_db = db.query(LivroDB).offset((page-1)*limit).limit(limit).all()
   if not livros_db:
       resposta = {"message": "Não existem livros!"}
       await salvar_livros_redis(resposta, chave=cache_key)
       return resposta

   total_livros = db.query(LivroDB).count()

   resposta = {
       "page":page,
       "limit":limit,
       "total": total_livros,
       "livros": [{
           "id": livro.id,
           "nome": livro.nome,
           "autor": livro.autor,
           "ano": livro.ano,
       } for livro in livros_db],
   }
   tempo_sem_cache = time.perf_counter() - inicio
   print(f"Primeira chamada (sem cache): {tempo_sem_cache * 1000:.2f} ms") # Tempo de execução SEM cache
   await salvar_livros_redis(resposta, chave=cache_key)

   return resposta


# id, nome, autor, ano de lançamento
@app.post("/adicionar")
async def post_livros( livro: Livro,db: Session = Depends(sessao_db), credentials: HTTPBasicCredentials = Depends(security)):
    db_livro = db.query(LivroDB).filter(LivroDB.nome==livro.nome, LivroDB.autor == livro.autor).first()
    if db_livro:
        raise HTTPException(status_code=400, detail="Esse livro já existe no banco de dados.")

    novo_livro = LivroDB(nome = livro.nome, autor = livro.autor, ano = livro.ano) 
    db.add(novo_livro)
    db.commit()
    db.refresh(novo_livro)

    #salvar_livro_redis(novo_livro.id, livro)
    await deletar_livros_redis([livro])

    return {"message" : "Livro adicionado com sucesso!"}

@app.put("/atualizar/{id}")
async def put_livros(id: int, livro: Livro,db: Session = Depends(sessao_db), credentials: HTTPBasicCredentials = Depends(security)):
    db_livro = db.query(LivroDB).filter(LivroDB.id==id).first()
    if not db_livro:
        raise HTTPException(status_code=404, detail="Livro não encontrado no banco de dados.")

    db_livro.nome = livro.nome
    db_livro.autor = livro.autor
    db_livro.ano = livro.ano

    db.commit()
    db.refresh(db_livro)
    #salvar_livro_redis(db_livro.id,livro)
    await deletar_livros_redis([livro])

    return {"message" : "Livro atualizado com sucesso!"}

@app.delete("/deletar/{id}")
async def delete_livro(id: int,db: Session = Depends(sessao_db), credentials: HTTPBasicCredentials = Depends(security)):
    db_livro = db.query(LivroDB).filter(LivroDB.id==id).first()
    if not db_livro:
        raise HTTPException(status_code=404, detail="Livro não encontrado no banco de dados.")

    livro_removido = Livro(
        nome=db_livro.nome,
        autor=db_livro.autor,
        ano=db_livro.ano,
    )
    db.delete(db_livro)
    db.commit()
    #deletar_livro_redis(id)
    await deletar_livros_redis([livro_removido])
    return {"message": "Livro deletado com sucesso!"}

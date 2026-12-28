# Backend Livros EBAC

API REST para gerenciamento de livros, desenvolvida com **Python**, **FastAPI** e **Poetry**, utilizando **podman Compose** para facilitar a construção e execução da aplicação em containers.

## Tecnologias utilizadas

- Python 3.13+
- FastAPI
- Poetry
- Uvicorn
- podman / Podman
- podman Compose

## Pré-requisitos

Antes de começar, você precisa ter instalado:

- Git
- Docker e Docker Compose, ou Podman e podman-compose.

## 1. Clonar o repositório

Abra o terminal e execute:

```bash
git clone https://github.com/ViniciusPressi/BackendLivrosEBAC
```

Entre na pasta do projeto:

```bash
cd backendLivrosEBAC
```

## 2. Configurar as variáveis de ambiente

Crie um arquivo .env na raiz do projeto, no mesmo diretório do docker-compose.yml.
As variáveis definidas nesse arquivo serão carregadas no container através da propriedade env_file do Docker Compose.

Exemplo de configuração:

```env
DATABASE_URL=sqlite:///./livros.db
REDIS_HOST=redis
meu_usuario=seu_usuario
minha_senha=sua_senha
```

O valor `REDIS_HOST=redis` corresponde ao nome do serviço Redis no `docker-compose.yml`.
Importante: não compartilhe informações sensíveis, como senhas e tokens, no repositório.

## 3. Construir e iniciar a aplicação

Para construir a imagem e iniciar a aplicação em segundo plano, execute:

```bash
podman-compose up --build -d
```

Esse comando realiza três operações:

- Constrói a imagem da aplicação conforme o dockerfile.
- Cria e inicia o container.
- Executa a aplicação em segundo plano.

## 4. Acessar a aplicação

Após iniciar o container, a API estará disponível em:

- **API:** http://localhost:8000
- **Documentação Swagger:** http://localhost:8000/docs
- **Documentação ReDoc:** http://localhost:8000/redoc

## 5. Executar tarefas assíncronas com Celery

O serviço `celery` do Compose inicia o worker junto com a API e o Redis. O worker usa a configuração de `celery_app.py`, que importa as tarefas definidas em `tasks.py`. Para iniciar ou reconstruir os serviços:

```bash
podman-compose up --build -d
```

Confira se o worker iniciou, conectou ao Redis e registrou `tasks.somar` e `tasks.fatorial`:

```bash
podman-compose logs -f celery
```

Em outro terminal, envie tarefas. Os endpoints retornam um `task_id` imediatamente; o cálculo acontece em background:

```bash
curl -X POST "http://localhost:8000/calcular/soma?a=2&b=3"
curl -X POST "http://localhost:8000/calcular/fatorial?a=5"
```

Consulte o status e o resultado usando o endpoint de tarefas recentes:

```bash
curl "http://localhost:8000/tarefas/recentes"
```

Enquanto o worker processa, o status pode aparecer como `PENDING` ou `STARTED`. Após a conclusão, deve aparecer `SUCCESS`; para os exemplos acima, os resultados esperados são `5` e `120`. O worker também registra nos logs as tarefas recebidas e concluídas.

Uma captura de respostas da API e logs do worker está em [`evidencia-celery.txt`](evidencia-celery.txt). Para salvar uma nova captura apenas dos logs do worker:

```bash
podman-compose logs --no-color --tail=200 celery > evidencia-worker-celery.txt
```

## 6. Testar o cache do Redis

O endpoint `GET /livros` mantém cada página em cache no Redis por 30 segundos. Para ver a diferença, primeiro remova a chave da página 1 (se existir):

```bash
podman-compose exec redis redis-cli DEL "livros:page=1&limite=10"
```

Em seguida, faça duas chamadas seguidas, usando as credenciais configuradas no `.env`:

```bash
curl -u seu_usuario:sua_senha "http://localhost:8000/livros?page=1&limit=10"
curl -u seu_usuario:sua_senha "http://localhost:8000/livros?page=1&limit=10"
```

Para observar os tempos registrados pela API, acompanhe os logs em outro terminal:

```bash
podman-compose logs -f app
```

A primeira chamada deve mostrar `Primeira chamada (sem cache)` e consultar o banco. A segunda deve mostrar `Segunda chamada (com cache)` e retornar a resposta armazenada no Redis. Os tempos variam conforme o ambiente. Se o catálogo estiver vazio, adicione ao menos um livro antes do teste.

## 7. Derrubar a aplicação

Para parar e remover os containers e a rede criada pelo podman Compose, execute:

```bash
podman-compose down
```

## 8. Reiniciar a aplicação

Para iniciar novamente os containers sem reconstruir a imagem:

```bash
podman-compose up -d
```

Para reconstruir a imagem e iniciar a aplicação:

```bash
podman-compose up --build -d
```

---

**Desenvolvido como projeto de estudos do curso de Desenvolvimento Full Stack Python da EBAC.**

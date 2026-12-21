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

## 5. Testar o cache do Redis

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

## 6. Derrubar a aplicação

Para parar e remover os containers e a rede criada pelo podman Compose, execute:

```bash
podman-compose down
```

## 7. Reiniciar a aplicação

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

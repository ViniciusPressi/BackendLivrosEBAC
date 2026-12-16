# Explicação do diagrama da API de Livros

O diagrama `diagrama-arquitetura-api.png` mostra como o código-fonte da API é empacotado em uma imagem Docker, como o Docker Compose inicia a aplicação em um container e como as requisições chegam à API e ao banco de dados.

## Componentes

### Código-fonte (`main.py`)

O arquivo `main.py` implementa a API com FastAPI. Nele estão definidas as rotas para listar, adicionar, atualizar e excluir livros, além da autenticação HTTP Basic e do acesso ao banco usando SQLAlchemy.

### `Dockerfile` e imagem Docker

O `Dockerfile` descreve como preparar o ambiente da aplicação: usa uma imagem base com Python 3.13, configura o diretório `/app`, instala o Poetry e as dependências do projeto e copia os arquivos do projeto para a imagem. Essa cópia inclui o `main.py`.

Ao executar o build, por exemplo com `docker compose up --build`, o Docker usa o `Dockerfile` e os arquivos do projeto como contexto para gerar a imagem. A imagem contém o ambiente, as dependências e o código necessários para executar a API.

### `docker-compose.yml` e container

O arquivo `docker-compose.yml` define o serviço `app` e as configurações usadas ao iniciar a aplicação. Neste projeto, ele:

- Constrói a imagem a partir do `Dockerfile` (`build: .`).
- Cria o container chamado `livros-api`.
- Publica a porta da aplicação no host (`8000:8000`).
- Monta a pasta do projeto em `/app` (`.:/app`).
- Carrega as variáveis definidas no arquivo `.env`.
- Inicia o Uvicorn, que serve a aplicação FastAPI na porta 8000.

O container é a instância em execução criada a partir da imagem. O Docker Compose coordena sua configuração e inicialização.

### Cliente e mapeamento de portas

Um cliente, como um navegador ou outro serviço, envia uma requisição HTTP para a máquina host, por exemplo `http://localhost:8000/livros`. O mapeamento `8000:8000` encaminha essa conexão da porta **8000 do host** para a porta **8000 do container**, onde o Uvicorn entrega a requisição à aplicação FastAPI.

### SQLite e SQLAlchemy

Quando uma rota precisa consultar ou alterar os livros, a aplicação usa o SQLAlchemy para interagir com o banco SQLite, armazenado no arquivo `livros.db`. Os resultados retornam pela API ao cliente.

O SQLite é um arquivo acessado pela aplicação; no `docker-compose.yml` atual não existe um serviço de banco de dados separado em outro container.

## Fluxos representados

1. **Build:** arquivos do projeto, incluindo `main.py`, são copiados e empacotados pelo processo definido no `Dockerfile`, gerando a imagem Docker.
2. **Execução:** o Docker Compose usa as configurações de `docker-compose.yml` para construir/iniciar o container da API.
3. **Requisição:** cliente → porta 8000 do host → porta 8000 do container → Uvicorn/FastAPI → SQLAlchemy/SQLite, quando necessário. A resposta retorna pela API ao cliente.

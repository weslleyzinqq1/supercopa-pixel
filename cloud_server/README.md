# Supercopa Pixel Cloud API

API HTTP em FastAPI com PostgreSQL.

## Variáveis obrigatórias

Configure estas variáveis no painel do serviço (não coloque valores reais no Git):

- `DATABASE_URL`: URL de conexão PostgreSQL fornecida pelo provedor.
- `TOKEN_SECRET`: segredo aleatório forte e privado usado para assinar sessões.

Um exemplo de nomes, sem credenciais reais, está em `.env.example`.

## Executar localmente

Na pasta `cloud_server`:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:DATABASE_URL = "postgresql://usuario:senha@localhost:5432/supercopa_pixel"
$env:TOKEN_SECRET = "substitua-por-um-segredo-aleatorio-longo"
uvicorn app:app --host 127.0.0.1 --port 10000
```

Health check: `GET /health`.

## Docker

O Dockerfile desta pasta instala as dependências e inicia Uvicorn na porta indicada pela variável `PORT` (padrão 10000).

## Render Blueprint

O arquivo `../render.yaml` descreve a API e um banco PostgreSQL. Antes de confirmar a criação dos recursos no painel, confira o plano e o preço exibidos pelo provedor. O serviço web gratuito pode entrar em suspensão e o banco configurado no Blueprint não é gratuito.

1. Conecte o repositório GitHub ao Render.
2. Crie um **Blueprint** e selecione este repositório.
3. Revise os recursos e custos antes de aplicar.
4. Aguarde o deploy e teste `https://SUA-API/health`.
5. Copie a URL HTTPS base para **CONFIGURAR SERVIDOR ONLINE** no jogo.

## Limitações conhecidas

A fila ranqueada ainda é uma fila de espera; não existe partida multiplayer sincronizada nem validação de resultado no servidor. O endpoint de resultado ranqueado retorna 501 de propósito para impedir que o cliente invente vitórias. Faça uma revisão de segurança e testes antes de abrir a API ao público.

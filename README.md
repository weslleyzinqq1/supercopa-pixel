# Supercopa Pixel

Jogo de futebol em pixel art para Windows, feito em Python/Tkinter, com modo local, personalização, progressão e recursos de conta online.

## Executar no Windows (pacote 3.3.1)

1. Baixe `SupercopaPixel-Windows-3.3.1.zip` na área Releases e extraia a pasta completa.
2. Abra `JOGAR.vbs` ou `SupercopaPixel.exe`.
3. O executável usa janela gráfica, sem abrir PowerShell/Prompt. O Discord Rich Presence funciona em segundo plano; mantenha o aplicativo Discord aberto.

Para desenvolvimento a partir do código-fonte, instale Python 3.10 ou superior e execute `JOGAR.bat`.

## Estrutura

- `supercopa_pixel.py`: jogo principal.
- `assets/`: sprites, acessórios, escudos e recursos visuais.
- `discord_presence.py`: integração local com Discord Rich Presence.
- `cloud_server/`: API FastAPI e integração PostgreSQL.
- `render.yaml`: Blueprint de hospedagem da API e banco no Render.
- `online_host.py`: protótipo de transporte TCP para salas; ainda não conectado ao fluxo de partidas do jogo.

## API online

A API fica em `cloud_server/`. Consulte [cloud_server/README.md](cloud_server/README.md) para variáveis de ambiente e publicação.

Depois de publicar a API, copie a URL HTTPS pública e configure-a no botão **CONFIGURAR SERVIDOR ONLINE** da tela de login do jogo.

## Estado honesto dos recursos online

O backend contém cadastro/login, perfis, presença, curtidas, amizade, squads, convites, leaderboard e fila de espera ranqueada. A fila não inicia partidas multiplayer: sincronização em tempo real de jogadores/bola e validação autoritativa de resultados ainda não estão implementadas. Não considere partidas ranqueadas ou progressão competitiva online como prontas.

## Segurança

- Nunca envie `.env`, senhas, tokens, chaves privadas ou credenciais do banco ao Git.
- Defina `DATABASE_URL` e `TOKEN_SECRET` nas variáveis de ambiente do provedor.
- Use HTTPS e um banco PostgreSQL persistente.
- Faça backup do banco antes de mudanças de esquema.

## Desenvolvimento

Verificação rápida de sintaxe:

```powershell
py -m py_compile supercopa_pixel.py discord_presence.py cloud_server/app.py
```

Projeto em desenvolvimento. Consulte o histórico de commits do GitHub para acompanhar alterações.

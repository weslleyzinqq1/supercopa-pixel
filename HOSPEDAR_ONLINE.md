# Supercopa Pixel — servidor e recursos online

## Estado atual
O cliente já possui:
- Configuração da URL HTTPS da API pela tela de login.
- Registro e login de contas no servidor quando a URL está configurada.
- Sincronização do perfil e progresso para PostgreSQL.
- Tela Central Online: jogadores ativos, patente/pontos, fila de espera, criar squad, convidar para squad, aceitar convite, adicionar/aceitar amigos e abrir perfil público com insígnias e curtidas.

O servidor já possui API FastAPI + PostgreSQL para contas, perfis, presença, curtidas únicas por jogador, amizade, squads, convites, leaderboard e seis patentes (Bronze, Prata, Ouro, Platina, Diamante e Elite), cada uma com III, II e I.

**Ainda não é um lançamento multiplayer completo:** a fila ranqueada ainda é somente uma fila/espera; não há servidor de partida em tempo real, sincronização dos jogadores/bola, nem validação oficial de resultados e ganho/perda de pontos. O endpoint de resultado está bloqueado para impedir que clientes inventem vitórias. As patentes são exibidas, mas não sobem ainda por partidas reais. Também falta uma interface de lista de amigos com ações mais completas e testes com várias contas/dispositivos.

## Publicar no Render
1. Crie uma conta no GitHub e um repositório privado chamado `supercopa-pixel`.
2. Envie os arquivos do projeto para o repositório, incluindo `cloud_server`, `render.yaml`, `Dockerfile` e `requirements.txt`. Não envie tokens privados ou senhas reais.
3. Crie uma conta em https://render.com e conecte o GitHub.
4. No Render, escolha **New → Blueprint** e selecione o repositório.
5. Confira os recursos definidos em `render.yaml`: serviço web e PostgreSQL. O Render gera `TOKEN_SECRET` e injeta `DATABASE_URL`.
6. Aguarde o deploy. Abra a URL do serviço terminando em `/health`. Deve retornar `"ok": true`.
7. Copie a URL HTTPS do serviço.

## Conectar o jogo ao servidor
1. Abra o Supercopa Pixel.
2. Na tela de login, clique em **CONFIGURAR SERVIDOR ONLINE**.
3. Cole a URL HTTPS do Render (sem `/health`) e confirme.
4. Na mesma tela, escolha **CRIAR CONTA** para registrar uma conta na nuvem ou **ENTRAR** para uma conta já registrada.
5. Contas antigas que só existem neste PC podem ser migradas: configure o servidor e use **CRIAR CONTA** com o mesmo nome; o perfil local existente é enviado ao servidor no primeiro login/criação. Use senha com pelo menos 6 caracteres.

O jogo mantém uma cópia local de segurança em `%USERPROFILE%\supercopa_pixel_career.json`. Com servidor configurado, o perfil também é sincronizado para a nuvem sempre que é salvo.

## Como atualizar para todo mundo
Conecte o Render ao GitHub. Quando publicar alterações na branch configurada, o Render pode fazer deploy automático. O banco PostgreSQL fica separado do código e mantém os dados entre atualizações do serviço.

## Custos e disponibilidade do Render
- O `render.yaml` atual usa o Postgres `basic-256mb`, que aparece na tabela atual do Render por US$ 6/mês.
- O serviço web está no plano gratuito: ele pode dormir após 15 minutos sem tráfego e levar cerca de um minuto para acordar.
- O Postgres gratuito do Render expira após 30 dias; não use essa opção para guardar contas permanentemente.
- Para API sempre ligada, o plano web pago começa em US$ 7/mês. Não publique nem escolha um plano pago sem conferir e aceitar o valor no painel.

## Antes de abrir publicamente
Configure CORS para o necessário, backups, limites de requisição, moderação e recuperação de conta. Não compartilhe `TOKEN_SECRET` nem a URL privada do banco. Consulte os limites atuais antes de publicar.

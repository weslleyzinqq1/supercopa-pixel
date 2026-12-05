## Versao 4.8.1

- Corrigidos os limites de velocidade e potencia da bola na API para aceitar chutes carregados de ate 1.280.
- API 1.14.1.

## Versao 4.8.0

- Reconstruido o protocolo ranqueado 1v1 com PostgreSQL como estado unico compartilhado entre todas as instancias da Fly.io.
- Atualizacao atomica por jogador, com protecao contra sobrescrita da posicao do adversario.
- Autoridade explicita da bola durante posse, chute e bola livre; lado A nao apaga mais o chute do lado B.
- Saida apos gol idempotente, sincronizada para os dois clientes.
- Resultado final e variacao de pontos retornados aos dois jogadores.
- Corrigida a atribuicao de gols/assistencias antes de limpar o ultimo toque.

## Versao 4.7.2

- Ajustes finais de acentuacao no inventario, Card Market, nomes de clubes e selecoes.
- API 1.13.4.

## Versao 4.7.1

- Corrigidos textos quebrados e raridades das cartas no cliente e na API.
- Cartas redesenhadas com moldura metalica, retrato do jogador, selo de overall, faixa de raridade e paineis de gols, assistencias e defesas.
- Inventario agora mostra um provador visual do personagem com cabelo, camisa e acessorio equipado.
- Arraste o boneco ou use os controles de giro para conferir frente e costas.
- API 1.13.3.

## Versao 4.7.0

- Corrigido o empacotamento do Pillow (PIL) no executavel Windows.
- Inventario por acessorios, dribles, cabelos, emotes e reacoes, com equipamento direto.
- Card Market online com 120 cartas de clubes e selecoes, tres edicoes por equipe e compra validada na API.
- Carta OWNER exclusiva e revelacao de carta apos gol com gols, assistencias e defesas.

## Versao 4.6.1

- Precos, moedas/rubis e raridades agora sao enviados pela API e usados tanto na exibicao quanto na compra.
- Rotacao seleciona ofertas por tipo sem depender de acentos nos nomes das categorias.
- Pacotes de rubis exibidos com transparencia; checkout real ainda aguarda integracao de pagamento.

## Versao 4.6.0

- Loja rotativa online com catalogo de 100 cosmeticos em cinco categorias: acessorios, dribles, cabelos, emotes e reacoes.
- Vitrine global com 24 ofertas por rotacao, renovada a cada 2 horas e igual para todos os jogadores.
- Estoque ilimitado; compras validadas e descontadas no servidor Fly.io, com protecao contra saldo sobrescrito por sincronizacao local.
- Itens comuns custam moedas; itens premium selecionados custam rubis.
- Pacotes de rubis (25, 60, 140 e 320) preparados na interface; pagamento Pix/cartao permanece desativado ate configurar um provedor e suas credenciais.

## v4.5.0 ? Super Update: ranqueada, goleiros e sa?da (2026-12-05)

- A fila renova a presen?a do jogador em cada consulta e s? aceita advers?rio que tamb?m renovou fila e presen?a nos ?ltimos 8 segundos.
- Ao iniciar nova busca, partidas antigas em aberto da conta s?o canceladas; a fila n?o reaproveita partidas antigas com advers?rio AFK.
- Ap?s cada gol ranqueado, os dois jogadores e os goleiros voltam ?s posi??es de sa?da; o time que sofreu o gol recebe a bola no meio.
- Goleiros ranqueados ficam na linha do gol e limitados ? pequena ?rea; n?o perseguem jogadores que carregam a bola.
- API 1.11.0.

## v4.4.8 — Ranqueada humana, cronômetro e goleiros (2026-12-05)

- Partidas antigas com adversário sem heartbeat recente são canceladas; a fila exige outro jogador consultando ativamente, com presença recente e conta de jogador/OWNER.
- Cronômetro local segue nos dois clientes; o lado B calcula o tempo restante usando o horário da última atualização autoritativa do servidor.
- Goleiros da ranqueada têm deslocamento mais lento, menor alcance de defesa e só iniciam mergulho quando a bola se aproxima da área do gol.
- API 1.10.5.

## v4.4.6 — Fila humana ativa e bola sem rollback (2026-12-05)

- Ranqueada só pareia com outra conta que esteja procurando partida ativamente; fila expirada não entra no pareamento.
- Jogadores precisam ter heartbeat recente, e perfis marcados como bot/NPC são excluídos.
- Cliente não aplica snapshots atrasados sobre a bola que ele próprio está controlando.
- Transição da posse do lado B para bola livre agora é sincronizada corretamente.
- API 1.10.4.

## v4.4.5 — Fila humana e bola sincronizada (2026-12-05)

- Ranqueada só encontra adversários humanos com conta ativa e presença recente; nunca completa a fila com bots.
- Corrigida a validação SQL da fila para manter a busca por jogadores reais sem erro.
- Sincronização da posse e movimento da bola nos dois lados da partida.

## v4.4.4 — Correção da ranqueada (2026-12-05)

- Bloqueio de contas bot na fila e sincronização da posse da bola nos dois lados.

## v4.4.3 ? Revis?o de textos (2026-12-05)

- Corre??o de acentos e caracteres corrompidos em mensagens da interface.
- Mantidas as corre??es de fila ranqueada, sincronizacao e FPS da v4.4.2.

## v4.4.2 ? Corre??es da ranqueada (2026-12-05)

- Fila ranqueada sincronizada: consultas de status tamb?m tentam parear jogadores j? aguardando.
- Prote??o transacional contra duas partidas criadas simultaneamente para a mesma fila.
- Prote??o no cliente contra solicita??es repetidas e inicializa??o duplicada da mesma partida.
- Menor press?o de sincronizacao de estado durante a partida para reduzir engasgos de rede.
- FPS sempre vis?vel durante a ranqueada.
- Textos de interface revisados; modo mobile n?o foi alterado.

# SuperCopa Pixel

## Versão 4.4.1
- Fly.io em São Paulo passa a ser o servidor principal da nuvem e das partidas ranqueadas.
- Seletor no login para alternar entre Fly.io e Render; cada opção é validada pelo endpoint de saúde antes de salvar.
- Instalações antigas configuradas no Render migram para Fly.io automaticamente.
- Mantém conexões HTTPS persistentes e a sincronização ranqueada existente; o cliente permanece no mesmo servidor durante a partida.

## Versao 4.4.0
- Ranqueada usa o mesmo motor de jogo, controles, f?sica, stamina, colis?es, goleiros, escanteios, tiros de meta e apresenta??o da partida normal.
- Cada lado tem um jogador humano; somente os dois goleiros s?o controlados pela IA.

## Versão 4.3.6
- Estado da partida ranqueada fica em memória no servidor durante o jogo; o PostgreSQL recebe snapshots em segundo plano, fora do caminho crítico de cada pacote.
- A leitura do estado também usa o cache da partida, reduzindo consultas ao banco em cada sincronização.
- Cliente envia atualizações com cadência máxima de 120 ms, sem acumular requisições simultâneas.

## Versao 4.3.5
- Cliente Windows reutiliza conex?es HTTPS com pool keep-alive; evita novo handshake TCP/TLS a cada pacote de sincronizacao da ranqueada.
- Mant?m PING de rede e SYNC da partida separados no HUD.

## Versao 4.3.4
- A fila OWNER permite testar uma ranqueada com um ?nico advers?rio humano, mesmo fora da faixa normal de 250 pontos; nenhum bot de linha ? criado.
- A medi??o PING usa uma rota autenticada leve, sem consulta ao PostgreSQL, para mostrar a latencia HTTP/rede ate a API.
- A interface tamb?m mostra SYNC separadamente, medindo quanto a atualiza??o completa do estado da partida demora.

## Versão 4.3.3
- Ranqueada mantém apenas os dois jogadores humanos, com um goleiro automático em cada gol (sem bots de linha).
- Gols alinhados às duas traves, defesas de goleiro, escanteios e tiros de meta sincronizados.
- Torcida e redes/traves também aparecem na arena ranqueada.
- Sincronização de estado da ranqueada usa atualização atômica no banco para reduzir contenção entre os dois jogadores.

## Versão 4.3.2
- Atualizador automático para Windows: verifica novas versões no GitHub e instala o pacote com confirmação do jogador.
- Ping da ranqueada agora mede somente a sincronização de estado, sem somar a chamada de encerramento da partida; usa mediana móvel para reduzir picos visuais.
- API reutiliza conexões PostgreSQL por pool, reduzindo o custo de abrir uma conexão nova em cada atualização de estado.

## Versão 4.3.0
- Novo logo Supercopa Pixel 2 aplicado ao ícone da janela.
- Discord Rich Presence mostra patente e divisão, pontos atuais e progresso até a próxima divisão/patente.
- Insígnias visuais geradas para Bronze, Prata, Ouro, Platina, Diamante e Elite; envie-as como assets do Rich Presence no Developer Portal.

## Versão 4.2.0
- Central de notifica??es no lobby para presentes do OWNER, pedidos de amizade e convites/pedidos de squad.
- Presentes do OWNER agora ficam pendentes ate o jogador clicar em RESGATAR.
- Novas ins?gnias especiais: vencer o OWNER em ranqueada 1v1, fazer parte do squad liderado pelo OWNER e ter o OWNER como amigo.

# Supercopa Pixel

## v4.6.0 — Loja rotativa
- Catálogo de 100 cosméticos em cinco categorias: dribles, acessórios, cabelos, emotes e reações.
- Vitrine com 24 itens e rotação automática a cada 2 horas, sem limite de estoque.
- Compras validadas no servidor, com moedas para itens comuns e rubis para itens raros.
- Saldo e coleções protegidos contra sobrescrita por sincronizações antigas do perfil.


Jogo de futebol em pixel art para Windows, com conta online, perfis públicos, comunidade e personalização.

## Versão 4.1.1

- Corrigido o encerramento pelo Mercy Rule no modo normal para abrir a tela de resultado sem travar após o sétimo gol de diferença.
- Corrigida a finalização da ranqueada para usar o placar recém-sincronizado e exibir o resultado com Rank Points e opções de revanche ou lobby.

## Versão 4.1.0

- Mercy Rule nas partidas normais e ranqueadas: diferença de 7 gols encerra a partida.
- Partidas normais agora exibem placar e resultado antes de sair, com opções de revanche imediata ou lobby.
- Partidas ranqueadas exibem a variação de Rank Points e a patente atual antes de sair.
- Revanche ranqueada sem precisar retornar ao lobby.
- Corrigido o relógio para nunca ficar negativo e a finalização normal não pula mais direto para o lobby.
- Entrada de teclado reforçada com foco automático e captura global durante partidas ranqueadas.
- Vitórias e partidas ranqueadas são registradas no perfil da nuvem.

## Versão 4.0.0

- Textura procedural leve no gramado, pré-renderizada para não pesar no ciclo de frames.
- Sombras dinâmicas para jogadores e bola, melhorando a leitura de profundidade.
- Mantém as animações, os cosméticos, as comemorações, o sistema social e os presentes OWNER da versão 3.5.0.
- Ajustes de apresentação e identificação da Super Update 4.0.

### Recursos mantidos da versão 3.5.0

- Central exclusiva OWNER no lobby.
- Presentear qualquer jogador com Hubi/moedas e rubis em quantidades definidas pelo OWNER.
- Enviar acessórios, comemorações/emotes, dribles e reações/emoji.
- Histórico dos presentes enviados.
- Confirmação antes da entrega e validação de permissão no servidor.
- O cargo OWNER é conferido na API e no banco; não depende de uma variável local do executável.
- Os presentes atualizam o perfil persistido na nuvem do destinatário.

## Executar no Windows

1. Baixe e extraia o pacote `SupercopaPixel-Windows-4.1.1.zip`.
2. Abra `JOGAR.vbs` ou `SupercopaPixel.exe`.
3. Entre com a conta online OWNER para ver o botão **OWNER • PRESENTEAR JOGADOR** no lobby.

## API online

A API FastAPI/PostgreSQL fica em `cloud_server/`. O deploy do Render acompanha o branch `main`. A inicialização cria a tabela de histórico de presentes automaticamente.

## Segurança

- Somente o cargo `owner` armazenado no PostgreSQL pode enviar presentes.
- A API valida destinatário, tipo e catálogo do item.
- Quantidade de moeda/rubis: de 1 até 1.000.000.000 por envio.
- Itens cosméticos e reações são entregues individualmente.
- Cada entrega é registrada no histórico.
- Nunca publique `.env`, senhas, tokens ou credenciais do banco.

## Desenvolvimento

```powershell
py -3 -m py_compile supercopa_pixel.py cloud_server/app.py
py -3 -m PyInstaller --noconfirm --clean SupercopaPixel.spec
```

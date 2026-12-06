 # Supercopa Pixel Mobile (Android)

**Versão mobile atual: 1.0.4**

Cliente Android separado da versao Windows. O app usa Kivy/SDL2, orientacao horizontal, controles multitouch, joystick virtual, corrida alternavel por toque, chute carregado, passe, drible, carrinho, troca de jogador e pausa.

## Recursos do cliente
- Login e cadastro na API atual do Supercopa Pixel.
- Sessao salva no armazenamento privado do app (token de acesso; nao salva a senha).
- Lobby mobile com acesso a partida, perfil, loja, central online, ranqueada e tops globais.
- Rankings globais de gols, assistencias, defesas, dribles, tempo jogado e vitorias.
- Perfil sincronizado com a nuvem, XP, moedas, inventario e compra/equipamento de cosmeticos.
- Partida mobile 5v5 contra IA, goleiros, stamina, particulas, placar, cronometro e comemoracao.
- Animacoes de corrida mais suaves, movimento corporal, sombra dinamica, rastro da bola e torcida pixelada animada nas arquibancadas.
- Tiros de meta corrigidos: goleiros da IA soltam a bola automaticamente para os dois lados, sem travar a partida; goleiro escolhido pelo jogador continua controlavel.
- Faltas com cobranca livre, penalti quando a infracao acontece dentro da area, escanteio e tiro de meta conforme o ultimo toque.
- A IA tambem pode cometer faltas; o jogo congela durante a cobranca e mostra o tipo de reinicio.
- Efeito sonoro de apito para faltas, penaltis e reinicios.
- Configuracao de musica, efeitos, vibracao, acessibilidade e limite de FPS.
- Tela cheia imersiva e orientacao horizontal no Android.

## FPS
O limite de software inicia em modo ilimitado. A taxa real depende da frequencia suportada pela tela, do Android, do driver e da carga grafica. O app nao consegue obrigar um painel de 60 Hz a operar em 120/144 Hz.

## Gerar APK
O workflow GitHub Actions em .github/workflows/android.yml compila o APK automaticamente quando mobile/** muda na branch main.

1. Abra o repositorio no GitHub.
2. Entre em Actions e selecione Build Android APK.
3. Aguarde o job terminar.
4. Baixe o artefato SupercopaPixel-Mobile-Android.

Tambem e possivel compilar localmente em Linux com Buildozer 1.5.0:

    cd mobile
    pip install "Cython==0.29.36" "buildozer==1.5.0"
    buildozer android debug

## Atualizacao 1.0.4
- Cliente Android passa a usar a API principal do Fly.io, alinhada ao servidor atual do jogo.
- Versao do APK e identificacao visual no lobby atualizadas para 1.0.4.

## Atualizacao 1.0.1
Corrige a reposicao em tiros de meta, impede movimentacao durante faltas e reinicios, adiciona faltas, penaltis, escanteios e reposicao de goleiro para os dois lados.

## Observacoes da primeira versao
O cliente Android e um port nativo independente e ainda nao substitui todas as telas e sistemas exclusivos do executavel Windows. A fila ranqueada e a consulta de status estao conectadas; a partida ranqueada sincronizada em tempo real, acessorios 3D completos, editor de avatar completo e equivalencia de todas as telas do PC precisam de uma etapa adicional. Nao instale APK de fontes desconhecidas; use o artefato produzido pelo workflow do repositorio.

<!-- Build Android APK solicitado pelo projeto -->


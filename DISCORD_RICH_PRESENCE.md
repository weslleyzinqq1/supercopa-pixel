# Discord Rich Presence — Supercopa Pixel

O jogo usa o Discord Rich Presence para aparecer no perfil como **Jogando Supercopa Pixel**.

## Dados do aplicativo
- Application ID: `1578180953866506280`
- A chave pública informada não é usada pelo Rich Presence.
- Não é necessário token de bot. Nunca coloque token de bot dentro do jogo ou compartilhe esse segredo.

## Preparar o Discord Developer Portal
1. Abra https://discord.com/developers/applications e entre na conta que criou o aplicativo.
2. Abra o aplicativo cujo Application ID é `1578180953866506280`.
3. Em **General Information**, confira se o Application ID corresponde exatamente ao número acima.
4. O Discord para computador precisa estar instalado e aberto na mesma máquina em que o Supercopa Pixel estiver rodando.
5. Em **Rich Presence / Art Assets** (se essa seção estiver disponível), você pode enviar imagens para usar como ícones grandes e pequenos. O jogo, nesta versão, funciona sem imagens personalizadas.

## Como deixar aparecendo como online / jogando
1. Abra o Discord para computador e faça login.
2. Nas configurações do Discord, em **Activity Privacy**, habilite a opção para compartilhar sua atividade atual.
3. Feche e abra o Supercopa Pixel pelo arquivo `JOGAR.bat`.
4. O status deve mostrar **Jogando Supercopa Pixel**. No lobby mostra que está no lobby; durante a partida mostra que está jogando; durante o gol mostra que está comemorando.
5. Se não aparecer, confirme que o Discord Desktop está aberto (o Discord no navegador não oferece o mesmo IPC local), que o Application ID está correto e que o jogo foi iniciado depois do Discord.

## Instalação da dependência
Na pasta do jogo, abra o CMD e execute:
```bat
python -m pip install -r requirements-desktop.txt
```
Depois abra `JOGAR.bat`.

## Importante
- Isso é **Rich Presence do jogador**, não a presença de um bot dentro de um servidor. A atividade aparece na conta Discord da pessoa que está jogando.
- O bot não precisa ficar hospedado para o Rich Presence funcionar; o Discord Desktop e o jogo precisam estar abertos no mesmo PC.
- A chave pública é usada em verificações de assinatura de interações HTTP de bots, não nesta integração.
- Não compartilhe o token do bot. Se ele for publicado por engano, regenere-o no Developer Portal.

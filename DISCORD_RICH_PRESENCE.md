# Discord Rich Presence — Supercopa Pixel 4.3.0

A atividade do Discord agora mostra o logo principal e a patente ranqueada.

## Chaves de imagens do Discord Developer Portal

No aplicativo com Application ID `1578180953866506280`, abra **Rich Presence → Art Assets** e cadastre:

| Arquivo local em assets | Chave (nome do asset) | Uso |
|---|---|---|
| `supercopapixel2.png` | `supercopapixel2` | Logo grande |
| `rank_bronze.png` | `rank_bronze` | Insígnia Bronze |
| `rank_prata.png` | `rank_prata` | Insígnia Prata |
| `rank_ouro.png` | `rank_ouro` | Insígnia Ouro |
| `rank_platina.png` | `rank_platina` | Insígnia Platina |
| `rank_diamante.png` | `rank_diamante` | Insígnia Diamante |
| `rank_elite.png` | `rank_elite` | Insígnia Elite |

O código usa a chave sem a extensão `.png`. O Discord não recebe imagens locais automaticamente: cada arquivo precisa ser enviado uma vez no Developer Portal com a chave indicada.

## O que aparece na atividade

- Logo Supercopa Pixel como imagem grande.
- Insígnia da patente atual como imagem pequena.
- Nome da patente e divisão (ex.: Bronze I).
- Pontos atuais e quantos faltam para a próxima divisão/patente.
- Atualização dos dados da nuvem a cada 60 segundos.

## Requisitos

- Discord Desktop aberto e atividade compartilhada habilitada.
- Application ID: `1578180953866506280`.
- Não é necessário token de bot.

# ProjetoTPJ

Protótipo inicial de um plataformer feito com Pygame. Controla a bola
com as setas ou com A/D: ela salta automaticamente ao aterrar e destrói a
plataforma atingida.

## Executar

Instala as dependências e inicia o jogo:

```bash
python -m pip install -r requirements.txt
python main.py
```
## Mapas

O mapa é lido de `game/mapas/mapa1.bmp`. Cada píxel é uma célula (80×65 no
jogo) e a cor, que tem de ser exata, define o tipo:

| Cor | RGB | Célula |
| --- | --- | --- |
| Branco | (255, 255, 255) | Vazio |
| Azul | (0, 0, máscara × 17) | Plataforma dos jogadores da máscara 1-15 |
| Cinza | (128, 128, 128) | Plataforma comum (início) |
| Amarelo | (255, 255, 0) | Plataforma de vitória |
| Vermelho | (255, 0, 0) | Laser |

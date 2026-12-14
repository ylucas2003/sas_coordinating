# Ilustrações do hub de Administração

Uma por card do hub (`web/src/telas/Administracao/HubAdministracao.tsx`), mais a do
card "Entrar como um aluno" (`web/src/telas/EntrarComoAluno/EntrarComoAluno.tsx`).
Entraram em 14/12/2026, junto com os quatro grupos — a decisão está no brief da
coordenação (§Anatomia do card de campo e §7).

**Elas moram no S3, não no repositório:**
`s3://ita-por-assunto/imagens/interface/administracao/`, lidas pelo endereço público.
Os endereços estão num lugar só, `web/src/dados/ilustracoes.ts`, que também diz por
que esse bucket e essa pasta (a política de leitura pública e a CSP de produção).

**A régua é a da cor**: só três cores, e por isso UM arquivo serve aos dois temas.

| Cor | Papel na ilustração |
|---|---|
| `#2E6BE6` (DADO) | todo contorno e as formas escuras |
| `#7FB6FF` | os preenchimentos |
| `#FFFFFF` | só superfícies internas pequenas e brilho |

Navy some sobre a superfície escura; preto mancha a clara; ouro é a régua e não
enfeita nada. Sem texto, sem marca de terceiro (Canvas, YouTube, OBS, OpenAI),
sem pessoa.

## Como gerar uma nova

Foram geradas no ChatGPT, todas na mesma conversa, para o traço sair igual. Cole
o bloco abaixo trocando só a linha `Subject:`. Se o estilo começar a variar,
anexe uma das imagens já publicadas e escreva `Match this image's style exactly.`

```
Flat vector spot illustration for a school coordination web app. Square 1024×1024, transparent background (real PNG alpha — no checkerboard pattern drawn in, no backdrop, no circle behind the object, no ground line, no frame).

Subject: <o assunto>

Palette — exactly these three colors and nothing else:
• medium blue #2E6BE6 — every outline and the darker solid shapes
• light blue #7FB6FF — the main fills
• white #FFFFFF — only small inner surfaces and highlights
No navy, black, gray, yellow, gold, red, green or any other color.

Drawing: one object (or a tight group) centered, filling about 75% of the canvas. Thick uniform outlines, about 36 px, with rounded caps and joins. Simple geometric shapes, few large parts, little detail — it must still read when shrunk to 56×56 px. Straight front view, no perspective. No gradients, shadows, glow, texture, 3D or shine.

Forbidden: text, letters, numbers, logos, brand marks, people, faces, hands.
```

Os assuntos usados:

| Arquivo | `Subject:` |
|---|---|
| `contas` | a key ring with three keys of different shapes hanging from one round ring, the keys fanned out slightly |
| `cadastro-canvas` | an enrollment form — a sheet of paper with a small graduation cap at the top and three short horizontal lines below it; a round badge with a plus sign overlaps the sheet's bottom-right corner |
| `entrar-como-aluno` | a browser window (rounded rectangle with a top bar holding three small dots) with one large open eye in the middle of the window |
| `cantina` | a cafeteria tray seen from directly above, holding a round plate, a cup, and a fork and knife side by side |
| `aulas-gravadas` | a video camera on a short tripod, and beside it a cloud with an upward arrow inside it (upload). No play-button triangle anywhere |
| `estudio` | two monitor screens overlapping diagonally (one back-left, one front-right), with a circular two-arrow swap symbol between them |
| `conexoes-de-ia` | a power plug whose cable leads into a neat stack of three documents, with a small four-pointed sparkle star above the documents |
| `auditoria` | a clipboard holding a checklist of three lines with small checked boxes, and a round clock overlapping the clipboard's bottom-right corner |
| `calibracao` | a balance scale with two hanging pans; the left pan holds a tall stack of worn exam sheets with folded corners, the right pan a short stack of crisp new sheets; the beam tilts so the right pan sits slightly lower. The scale is blue like everything else, never gold |
| `captacao` | a small telescope on a tripod pointing up and to the right, toward a round medal with a ribbon floating in the upper-right corner. The medal is blue like everything else, never gold |
| `simulados` | an open archive box filled with upright exam booklets, one booklet sticking up higher than the others, with a small bookmark ribbon on it |

`simulados` é o 11º card ("Simulados · Que simulados já temos prontos?", do
PR #150, docs/51), que correu em paralelo aos grupos e entrou em **Decisões**,
entre a Calibração e a Captação.

## A saída do ChatGPT NÃO entra crua

O PNG que ele devolve tem três defeitos, todos medidos nas dez primeiras:

1. **Opacidade 254, não 255**, no desenho inteiro — no tema escuro o fundo
   apareceria por baixo.
2. **Milhares de pontinhos de opacidade baixa** em volta do desenho (até ~23 mil
   pixels na balança). Invisíveis sobre branco, aparecem sobre navy.
3. **Cor deslocada**: o azul sai `#2860F0`, o branco `#F8F8F8`.

O tratamento: corta a opacidade em 50% (tudo acima vira 255, o resto some — os
pontinhos estão todos abaixo), leva cada pixel à cor da paleta mais próxima,
pinta o transparente com o azul do contorno (para a redução não puxar halo
escuro), recorta pelo desenho, centraliza num quadrado com o desenho ocupando
90% e exporta WebP sem perda de 256px (2× os 96px do card, ~10–22 KB cada).
Precisa de Pillow e NumPy:

```python
import numpy as np
from PIL import Image

PALETA = np.array([[46, 107, 230], [127, 182, 255], [255, 255, 255]], dtype=float)

def tratar(origem: str, destino: str) -> None:
    a = np.asarray(Image.open(origem).convert('RGBA')).astype(float)
    mascara = a[..., 3] > 128
    dist = ((a[..., :3][:, :, None, :] - PALETA[None, None]) ** 2).sum(-1)
    rgb = PALETA[dist.argmin(-1)]
    rgb[~mascara] = PALETA[0]
    img = Image.fromarray(np.dstack([rgb, np.where(mascara, 255, 0)]).astype(np.uint8))
    ys, xs = np.nonzero(mascara)
    img = img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    escala = 1024 * 0.90 / max(img.size)
    img = img.resize((round(img.width * escala), round(img.height * escala)), Image.LANCZOS)
    tela = Image.new('RGBA', (1024, 1024), (46, 107, 230, 0))
    tela.paste(img, ((1024 - img.width) // 2, (1024 - img.height) // 2), img)
    tela.resize((256, 256), Image.LANCZOS).save(destino, 'WEBP', lossless=True, method=6)
```

Antes de pôr no card, olhe a imagem a 56px sobre `#F4F7FC` e sobre `#0C1530`
(as duas superfícies do card): é o tamanho do celular, e é onde um desenho com
detalhe demais deixa de ser reconhecível.

## Subir para o S3

Com o perfil `sas` da AWS, e SEMPRE com nome novo quando for troca de imagem
(`contas-2.webp`): o cache é de sete dias, e sobrescrever o mesmo nome deixaria quem
já abriu o hub vendo a antiga.

```sh
aws s3 cp contas-2.webp s3://ita-por-assunto/imagens/interface/administracao/contas-2.webp \
  --profile sas --content-type image/webp --cache-control "public, max-age=604800"
curl -sI https://ita-por-assunto.s3.us-east-1.amazonaws.com/imagens/interface/administracao/contas-2.webp
```

O `curl` sem credencial tem de dar 200: é assim que o navegador busca. Depois, o
endereço novo em `web/src/dados/ilustracoes.ts`.

Os originais do ChatGPT e as versões de 1024px ficam fora do repositório, na
máquina de quem gerou (em 14/12, `~/Documents/sas-imagens-administracao/`).

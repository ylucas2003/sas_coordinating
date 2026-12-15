"""
recortar_questoes.py — Etapa 2 do pipeline.

Objetivo: para cada questão já identificada no JSON, gerar uma IMAGEM PNG
contendo o enunciado + alternativas + figuras (tudo junto, como aparece no PDF).

Estratégia:
  1. Em cada página, localizar as ocorrências de "Questão N." (onde N está
     na faixa da matéria) e suas coordenadas (bounding boxes) na página.
  2. Para cada questão N:
       - Determinar a página e o Y inicial (topo do "Questão N.").
       - Determinar o Y final:
           * se a próxima questão está na MESMA página: topo de "Questão N+1"
           * se a próxima questão está em OUTRA página: onde o conteúdo da
             página atual acaba (sem o número da página) + o topo da próxima
             página até "Questão N+1", se ali houver tinta.
       - Renderizar o(s) recorte(s) em alta resolução e salvar como PNG.
  3. Atualizar o JSON da questão com o caminho da imagem.

Para páginas escaneadas, usamos OCR para localizar as marcas "Questão N".

Uso:
    python recortar_questoes.py <prova_id>
    ex: python recortar_questoes.py ita_2019_fase1
"""

import argparse
import io
import json
import os
import re
from pathlib import Path
from typing import Optional
import fitz  # PyMuPDF

try:
    import pytesseract
    from PIL import Image
    OCR_DISPONIVEL = True
except ImportError:
    OCR_DISPONIVEL = False

try:
    import boto3
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    _S3_KEY    = os.getenv("AWS_ACCESS_KEY_ID")
    _S3_SECRET = os.getenv("AWS_SECRET_ACCESS_KEY")
    _S3_REGION = os.getenv("AWS_REGION", "us-east-1")
    _S3_BUCKET = os.getenv("S3_BUCKET")
    S3_DISPONIVEL = bool(_S3_KEY and _S3_SECRET and _S3_BUCKET)
except ImportError:
    S3_DISPONIVEL = False


# ============================================================================
# CONFIGURAÇÃO
# ============================================================================

PROJETO_ROOT = Path(__file__).resolve().parent.parent
DIR_PDFS = PROJETO_ROOT / "pdfs_originais"
DIR_QUESTOES_JSON = PROJETO_ROOT / "questoes_json"
DIR_IMAGENS = PROJETO_ROOT / "imagens"

# DPI alto para que a imagem final renderize com nitidez em qualquer tela.
# 200 dpi é bom para tela; 300 dpi se você quer imprimir.
DPI_RECORTE = 200

# Margem (em pontos PDF) acima do "Questão N" para não cortar letra.
# 1 ponto ≈ 0.35mm; 5 pontos é quase imperceptível mas evita cortes feios.
MARGEM_TOPO = 5
MARGEM_LATERAL = 15  # corta cabeçalhos/rodapés laterais


# ============================================================================
# LOCALIZAÇÃO DE "QUESTÃO N." EM PÁGINAS NATIVAS
# ============================================================================

# Para páginas nativas, usamos page.search_for() — busca exata de strings.
# O ITA compõe em LaTeX, então "Quest˜ao" ou "Questão" podem aparecer.
# Tentamos várias variantes e pegamos a que funcionar.

VARIANTES_QUESTAO_ITA = [
    "Questão {n}.",
    "Questão {n} .",
    "Quest˜ao {n}.",   # com til combinante
    "Quest˜ao {n} .",
    "Questao {n}.",    # sem acento
    # Matemática da 2ª fase de 2027 numera com zero à esquerda ("Questão 01.").
    # Ficam no fim da lista para não mudar o que os anos anteriores já acham.
    "Questão {n:02d}.",
    "Quest˜ao {n:02d}.",
]

VARIANTES_QUESTAO_IME = [
    "{n}ª QUESTÃO",
    "{n}ª Questão",
    "{n}a QUESTÃO",    # ª pode ser encodado como 'a' em alguns PDFs
    "{n}ª questão",
    "{n}ª QUEST \u02dcAO",  # IME 2020: til separado (U+02DC) após espaço
    "{n}ª QUEST ˜AO",       # literal (mesma variante acima)
]

# retrocompatibilidade
VARIANTES_QUESTAO = VARIANTES_QUESTAO_ITA


# Leitura de tinta: a região é renderizada a 72 dpi, então 1 pixel = 1 ponto.
_TINTA_LIMIAR = 160      # cinza abaixo disso é tinta; acima, papel ou sujeira clara
_TINTA_MIN_PIXELS = 3    # linha com menos pixels escuros que isso é sujeira de scan
_TINTA_FOLGA = 6         # linhas em branco que ainda contam como a mesma faixa


def _faixa_da_tinta(
    page: fitz.Page, y_top: float, y_bot: float, folga: float = 0
) -> Optional[tuple[float, float]]:
    """Primeira e última linha com tinta em [y_top, y_bot], ou None se está em branco.

    `folga` estica o fim (respiro abaixo da última linha), mas nunca até o
    número de página descartado: os 6 pt de folga deixavam o topo do "22" no pé
    dos recortes do IME que viram a página.

    Pela tinta, e não pelos blocos de texto: o PDF do ITA desenha as letras como
    curvas e não tem camada de texto, e a figura (embutida ou vetorial) não é
    bloco de texto — medir pelo texto e pelas imagens embutidas cortou a q14 do
    ITA 2027 logo abaixo da figura, sem o fim do enunciado e sem as alternativas
    (docs/23 §24). A faixa mais baixa sai quando tem cara de número de página:
    baixa, estreita, centrada e longe do resto.
    """
    largura = page.rect.width
    clip = fitz.Rect(MARGEM_LATERAL, y_top, largura - MARGEM_LATERAL, y_bot)
    if clip.height < 1:
        return None
    pix = page.get_pixmap(dpi=72, clip=clip, colorspace=fitz.csGRAY, alpha=False)
    amostras, passo = pix.samples, pix.stride
    por_linha = [
        [
            x
            for x, v in enumerate(amostras[y * passo : y * passo + pix.width])
            if v < _TINTA_LIMIAR
        ]
        for y in range(pix.height)
    ]
    # Moldura não é conteúdo. O IME põe cada questão numa caixa: as laterais
    # descem até o fundo e o fundo é um traço de largura toda, e contá-los
    # levaria o recorte até o fim da caixa com todo o branco de dentro. Coluna
    # escura em 60% das linhas é lateral; linha escura em 80% da largura é traço.
    lateral: set[int] = set()
    if pix.height >= 40:
        contagem = [0] * pix.width
        for escuros in por_linha:
            for x in escuros:
                contagem[x] += 1
        for x, c in enumerate(contagem):
            if c >= 0.6 * pix.height:
                lateral.update((x - 1, x, x + 1))
    faixas: list[list[int]] = []  # [y0, y1, x0, x1], em pixels do recorte
    for y, escuros in enumerate(por_linha):
        escuros = [x for x in escuros if x not in lateral]
        if len(escuros) < _TINTA_MIN_PIXELS or len(escuros) >= 0.8 * pix.width:
            continue
        if faixas and y - faixas[-1][1] <= _TINTA_FOLGA:
            f = faixas[-1]
            f[1], f[2], f[3] = y, min(f[2], escuros[0]), max(f[3], escuros[-1])
        else:
            faixas.append([y, y, escuros[0], escuros[-1]])
    if not faixas:
        return None
    # O número da página pode vir partido em mais de uma faixa: a 72 dpi o traço
    # fino do "3" só tem tinta bastante em duas linhas, 7 pt uma da outra (ITA
    # 2026, Física da 2ª fase). Junta as faixas estreitas e próximas do pé antes
    # de julgar.
    def estreita(f: list[int]) -> bool:
        return f[3] - f[2] <= 80

    teto = y_bot
    k = len(faixas) - 1
    if estreita(faixas[k]):
        while k > 0 and estreita(faixas[k - 1]) and faixas[k][0] - faixas[k - 1][1] < 16:
            k -= 1
    if k > 0 and estreita(faixas[k]):
        pe = faixas[k:]
        y0, y1 = pe[0][0], pe[-1][1]
        x0, x1 = min(f[2] for f in pe), max(f[3] for f in pe)
        centro = MARGEM_LATERAL + (x0 + x1) / 2
        respiro = y0 - faixas[k - 1][1]
        # No rodapé basta um respiro pequeno: na q09 de Matemática do ITA 2027 o
        # "3" fica a 8 pt da última linha, que é a da questão que vira a página.
        no_rodape = y_top + y0 >= page.rect.height - 72
        if (
            y1 - y0 <= 14
            and x1 - x0 <= 80
            and abs(centro - largura / 2) <= 0.08 * largura
            and (respiro >= 24 or (no_rodape and respiro >= 4))
        ):
            teto = y_top + y0 - 5  # 5 pt: a 72 dpi a haste do "1" não conta como tinta
            del faixas[k:]
    return y_top + faixas[0][0], min(teto, y_top + faixas[-1][1] + 1 + folga)


def _mesmo_desenho(a: fitz.Page, b: fitz.Page, y0: float, y1: float) -> bool:
    """As duas páginas têm o mesmo desenho em [y0, y1]: o cabeçalho que se repete.

    Página escaneada nunca coincide pixel a pixel, e aí a resposta é "não" — o
    recorte fica como antes.
    """
    clip = fitz.Rect(MARGEM_LATERAL, y0, a.rect.width - MARGEM_LATERAL, y1)
    pa = a.get_pixmap(dpi=72, clip=clip, colorspace=fitz.csGRAY, alpha=False)
    pb = b.get_pixmap(dpi=72, clip=clip, colorspace=fitz.csGRAY, alpha=False)
    if (pa.width, pa.height) != (pb.width, pb.height):
        return False
    diferentes = sum(1 for x, y in zip(pa.samples, pb.samples) if abs(x - y) > 64)
    return diferentes <= 0.01 * len(pa.samples)


def _topo_da_linha(page: fitz.Page, y_marcador: float) -> float:
    """Fronteira acima do marcador "Questão N": a primeira linha sem tinta acima dele.

    O retângulo do marcador é o da palavra "Questão", e uma fração ou raiz na
    mesma linha sobe acima dela: com o corte fixo de 5 pt, a q06 de Matemática
    do ITA 2027 perdia o topo dos numeradores e a q05 levava esse pedaço no pé
    (docs/23 §24). Sobe até 24 pt procurando a linha em branco; quando não há
    nada alto na linha do marcador, fica nos 5 pt de sempre.
    """
    padrao = max(0.0, y_marcador - MARGEM_TOPO)
    topo = max(0.0, y_marcador - 24)
    clip = fitz.Rect(MARGEM_LATERAL, topo, page.rect.width - MARGEM_LATERAL, y_marcador)
    if clip.height < 1:
        return padrao
    # A 144 dpi e contando o cinza claro: a 72 dpi o traço fino do numerador
    # quase não escurece pixel, e a linha no meio do "3" parecia em branco.
    pix = page.get_pixmap(dpi=144, clip=clip, colorspace=fitz.csGRAY, alpha=False)
    amostras, passo = pix.samples, pix.stride
    for y in range(pix.height - 1, -1, -1):
        linha = amostras[y * passo : y * passo + pix.width]
        if sum(1 for v in linha if v < 200) < 2:
            return min(padrao, topo + y / 2)
    return padrao


def _fim_na_pagina(page: fitz.Page, y_inicio: float) -> Optional[float]:
    """Onde a tinta acaba abaixo de `y_inicio`, com 6 pt de respiro e sem o número da
    página; None se não há tinta.

    Para a questão que não tem outra embaixo na mesma página (a última da
    matéria, ou a que vira a página). A margem fixa de 80 pt que vinha antes
    comia a alternativa (E) da q40 do IME 2026, a 60 pt do pé (docs/23 §23).
    """
    tinta = _faixa_da_tinta(page, y_inicio, page.rect.height, folga=6)
    return tinta[1] if tinta else None


def localizar_questoes_pagina_nativa(
    page: fitz.Page, numeros: list[int], vestibular: str = "ITA"
) -> dict[int, fitz.Rect]:
    """
    Dada uma página nativa e uma lista de números de questão esperados,
    retorna um dict {numero: Rect} com o bounding box do texto "Questão N."
    na página. Ignora números que não estão na página.
    """
    variantes = VARIANTES_QUESTAO_IME if vestibular.upper() == "IME" else VARIANTES_QUESTAO_ITA
    achados = {}
    for n in numeros:
        for variante in variantes:
            termo = variante.format(n=n)
            rects = page.search_for(termo)
            if rects:
                achados[n] = rects[0]
                break
    return achados


# ============================================================================
# LOCALIZAÇÃO EM PÁGINAS ESCANEADAS (via OCR com coordenadas)
# ============================================================================

def _ocr_procurar_marcadores(data, fator, numeros, is_ime, achados):
    """Percorre tokens OCR e adiciona posições de marcadores ainda não achados."""
    tokens = data["text"]
    for i, tok in enumerate(tokens):
        tok_limpo = tok.strip().lower().replace("ã", "a").replace("˜a", "a")
        if is_ime:
            tok_sem_suffix = tok_limpo.rstrip("aº°ª")
            if tok_sem_suffix.isdigit():
                num = int(tok_sem_suffix)
                for j in range(i + 1, min(i + 3, len(tokens))):
                    prox = tokens[j].strip().lower().replace("ã", "a")
                    if prox in ("questao", "questão", "quest"):
                        if num in numeros and num not in achados:
                            x = data["left"][i] * fator
                            y = data["top"][i] * fator
                            w = data["width"][i] * fator
                            h = data["height"][i] * fator
                            achados[num] = fitz.Rect(x, y, x + w, y + h)
                        break
        else:
            if tok_limpo in ("questão", "questao", "quest"):
                for j in range(i + 1, min(i + 4, len(tokens))):
                    prox = tokens[j].strip().rstrip(".")
                    if prox.isdigit():
                        num = int(prox)
                        if num in numeros and num not in achados:
                            x = data["left"][i] * fator
                            y = data["top"][i] * fator
                            w = data["width"][i] * fator
                            h = data["height"][i] * fator
                            achados[num] = fitz.Rect(x, y, x + w, y + h)
                        break


def localizar_questoes_pagina_escaneada(
    page: fitz.Page, numeros: list[int], dpi: int = DPI_RECORTE, vestibular: str = "ITA"
) -> dict[int, fitz.Rect]:
    """
    Para páginas escaneadas, renderiza a página e usa Tesseract com
    `image_to_data` (que retorna posições dos tokens) para encontrar onde
    está cada "Questão N" e converter de volta para coordenadas PDF.

    Tenta múltiplos PSM (6 → 11 → 3) para cobrir layouts onde o cabeçalho
    da questão está isolado no topo da página e o modo 6 não segmenta bem.
    """
    if not OCR_DISPONIVEL:
        return {}

    pix = page.get_pixmap(dpi=dpi)
    img_path = "/tmp/_ocr_page.png"
    pix.save(img_path)
    img = Image.open(img_path)

    fator = 72.0 / dpi
    is_ime = vestibular.upper() == "IME"
    achados: dict[int, fitz.Rect] = {}

    for psm in (6, 11, 3):
        if set(numeros).issubset(achados.keys()):
            break
        data = pytesseract.image_to_data(
            img, lang="por", output_type=pytesseract.Output.DICT,
            config=f"--psm {psm}",
        )
        _ocr_procurar_marcadores(data, fator, numeros, is_ime, achados)

    # Fallback IME: para cada "QUESTÃO" isolado que não foi pareado com um
    # número, re-OCR da região imediatamente à esquerda usando whitelist
    # numérica (casos em que o tesseract lê "4º" como "dE").
    if is_ime and not set(numeros).issubset(achados.keys()):
        for psm in (6, 11, 3):
            if set(numeros).issubset(achados.keys()):
                break
            data = pytesseract.image_to_data(
                img, lang="por", output_type=pytesseract.Output.DICT,
                config=f"--psm {psm}",
            )
            tokens = data["text"]
            for i, tok in enumerate(tokens):
                tok_up = tok.strip().upper().replace("Ã", "A")
                if tok_up not in ("QUESTAO", "QUESTÃO"):
                    continue
                prev = tokens[i - 1].strip().lower().replace("ã", "a") if i > 0 else ""
                if prev.rstrip("aº°ª").isdigit():
                    continue
                left = data["left"][i]
                top = data["top"][i]
                height = data["height"][i]
                crop_box = (max(0, left - 140), max(0, top - 5),
                            left, top + height + 5)
                crop = img.crop(crop_box)
                # Coleta candidatos de vários PSMs e escolhe um que bata com
                # os números esperados da prova.
                candidatos = []
                for psm_fb in (8, 7, 10, 13):
                    txt_fb = pytesseract.image_to_string(
                        crop, lang="por",
                        config=f"--psm {psm_fb} -c tessedit_char_whitelist=0123456789ºª°",
                    ).strip()
                    for grupo in re.findall(r"\d+", txt_fb):
                        candidatos.append(int(grupo))
                num = next((c for c in candidatos if c in numeros), None)
                if num is None:
                    continue
                if num in numeros and num not in achados:
                    x = left * fator
                    y = top * fator
                    w = data["width"][i] * fator
                    h = height * fator
                    achados[num] = fitz.Rect(x, y, x + w, y + h)

    return achados


# ============================================================================
# RECORTE E COMPOSIÇÃO DAS IMAGENS
# ============================================================================

def recortar_regiao_pagina(
    page: fitz.Page, y_top: float, y_bot: float, dpi: int = DPI_RECORTE
):
    """
    Renderiza a região [y_top, y_bot] da página (mantendo largura quase
    total) e retorna um objeto Pixmap.

    y_top e y_bot são em coordenadas PDF (pontos).
    """
    page_rect = page.rect
    # Clip: margens laterais pequenas para remover cabeçalho/rodapé se
    # eles forem visuais de margem. Mas na prova do ITA o texto ocupa
    # quase toda a largura, então cortamos só um pouquinho.
    x0 = MARGEM_LATERAL
    x1 = page_rect.width - MARGEM_LATERAL
    clip = fitz.Rect(x0, y_top, x1, y_bot)
    pix = page.get_pixmap(dpi=dpi, clip=clip)
    return pix


def compor_verticalmente(pixmaps: list) -> fitz.Pixmap:
    """
    Quando uma questão atravessa páginas, temos vários Pixmaps e precisamos
    empilhá-los verticalmente em uma única imagem. PyMuPDF não faz isso
    nativamente; usamos PIL.
    """
    if len(pixmaps) == 1:
        return pixmaps[0]

    imagens_pil = []
    for pix in pixmaps:
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        imagens_pil.append(img)

    largura = max(img.width for img in imagens_pil)
    altura_total = sum(img.height for img in imagens_pil)

    nova = Image.new("RGB", (largura, altura_total), "white")
    y = 0
    for img in imagens_pil:
        nova.paste(img, (0, y))
        y += img.height

    return nova  # retorna PIL Image (será salvo com .save)


# ============================================================================
# PIPELINE PRINCIPAL DE RECORTE
# ============================================================================

def processar_recortes(prova_id: str):
    """
    Lê todos os JSONs da prova e recorta cada questão como uma imagem PNG.
    Atualiza os JSONs com o caminho da imagem gerada.
    """
    dir_questoes = DIR_QUESTOES_JSON / prova_id
    if not dir_questoes.exists():
        raise FileNotFoundError(
            f"Pasta {dir_questoes} não existe. Rode extrair_prova.py antes."
        )

    dir_img_prova = DIR_IMAGENS / prova_id

    # Carrega relatório para saber qual PDF
    relatorio_path = dir_questoes / "_relatorio.json"
    with open(relatorio_path, encoding="utf-8") as f:
        relatorio = json.load(f)
    pdf_path = Path(relatorio["pdf"])

    # Detecta vestibular a partir do primeiro JSON de questão
    vestibular = "ITA"
    jsons_questao = sorted(dir_questoes.glob("q*.json"))
    if jsons_questao:
        with open(jsons_questao[0], encoding="utf-8") as f:
            vestibular = json.load(f).get("prova", {}).get("vestibular", "ITA")

    # Coleta todos os JSONs de questão (ordenados)
    questoes_por_pagina: dict[int, list[tuple[int, Path]]] = {}
    for jp in jsons_questao:
        with open(jp, encoding="utf-8") as f:
            q = json.load(f)
        pag = q["fonte"]["pagina"]
        questoes_por_pagina.setdefault(pag, []).append((q["numero"], jp))

    # Ordena as listas por número dentro de cada página
    for pag in questoes_por_pagina:
        questoes_por_pagina[pag].sort()

    doc = fitz.open(pdf_path)

    # S3 client (criado uma vez por prova)
    s3_client = None
    if S3_DISPONIVEL:
        s3_client = boto3.client(
            "s3",
            aws_access_key_id=_S3_KEY,
            aws_secret_access_key=_S3_SECRET,
            region_name=_S3_REGION,
        )
    else:
        dir_img_prova.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Localiza posição de cada "Questão N" na página onde ela está,
    # e também da próxima questão (para saber onde a anterior termina).
    # ------------------------------------------------------------------
    posicoes: dict[int, tuple[int, fitz.Rect]] = {}  # num -> (pagina_idx, rect)

    # Precisamos localizar TODAS as questões da matéria em todo o doc
    # (não só as que o JSON diz — porque uma questão pode "terminar" na
    # página seguinte, e precisamos saber onde a próxima começa).
    numeros_todos = [q["numero"] for q in relatorio["questoes_extraidas"]]

    for num_pag, page in enumerate(doc, start=1):
        info_pag = relatorio["paginas"][num_pag - 1]
        if info_pag["tipo"] == "nativa":
            achados = localizar_questoes_pagina_nativa(page, numeros_todos, vestibular=vestibular)
        else:
            achados = localizar_questoes_pagina_escaneada(page, numeros_todos, vestibular=vestibular)

        for n, rect in achados.items():
            if n not in posicoes:  # só a primeira ocorrência
                posicoes[n] = (num_pag, rect)

    # ------------------------------------------------------------------
    # Para cada questão, determina janela de recorte e salva PNG.
    # ------------------------------------------------------------------
    numeros_ordenados = sorted(posicoes.keys())
    avisos = []

    for i, num in enumerate(numeros_ordenados):
        pag_inicio, rect_inicio = posicoes[num]
        y_inicio = _topo_da_linha(doc[pag_inicio - 1], rect_inicio.y0)

        # Determina onde a questão termina. A fronteira com a seguinte é a mesma
        # que ela usa para começar: o que sobe acima do marcador dela é dela.
        if i + 1 < len(numeros_ordenados):
            proximo = numeros_ordenados[i + 1]
            pag_prox, rect_prox = posicoes[proximo]
            fronteira = _topo_da_linha(doc[pag_prox - 1], rect_prox.y0)
        else:
            # Última questão da matéria; termina no fim da sua página
            # (ou onde a próxima matéria começa — mas isso é mais complexo;
            #  por ora, cortamos no fim da página atual).
            pag_prox = pag_inicio
            rect_prox = fitz.Rect(0, doc[pag_inicio - 1].rect.height, 0, 0)
            fronteira = rect_prox.y0 - 2

        pixmaps = []

        if pag_prox == pag_inicio:
            # Caso simples: mesma página.
            y_fim = fronteira
            # Se não há questão seguinte na mesma página (última da matéria),
            # aplica margem inferior para evitar capturar rodapé/número de página —
            # mas só se isso não colidir com o início da própria questão (caso de
            # provas de 2ª fase em que a última questão está no fim da página).
            altura_pag = doc[pag_inicio - 1].rect.height
            if i + 1 == len(numeros_ordenados):
                # Corta onde a tinta acaba (docs/23 §23 e §24).
                fim = _fim_na_pagina(doc[pag_inicio - 1], y_inicio)
                candidato = altura_pag - 80
                if fim is not None:
                    y_fim = min(altura_pag - 2, fim)
                elif candidato > y_inicio + 20:
                    y_fim = min(y_fim, candidato)
                else:
                    y_fim = altura_pag - 2
            pix = recortar_regiao_pagina(doc[pag_inicio - 1], y_inicio, y_fim)
            pixmaps.append(pix)
        else:
            # Caso complexo: questão atravessa páginas.
            # Corte 1: do Y_inicio até onde o conteúdo da página acaba — não até
            # o pé, que trazia o número da página e o branco até a borda; na 2ª
            # fase do ITA, o espaço de resposta inteiro (docs/23 §24).
            pag = doc[pag_inicio - 1]
            fim = _fim_na_pagina(pag, y_inicio)
            y1 = fim if fim is not None else pag.rect.height
            pix1 = recortar_regiao_pagina(pag, y_inicio, y1)
            pixmaps.append(pix1)

            # Corte(s) intermediário(s): se questão pula mais de uma página,
            # precisamos incluir páginas inteiras no meio. Raro mas possível.
            for pmid in range(pag_inicio + 1, pag_prox):
                pag_m = doc[pmid - 1]
                pix_m = recortar_regiao_pagina(pag_m, 0, pag_m.rect.height)
                pixmaps.append(pix_m)

            # Corte final: do topo da última página até onde a próxima questão começa
            # Se a questão não continua ali, o topo da página até a próxima
            # questão é só margem, e fica de fora. Também não é continuação a
            # tinta colada no marcador seguinte (a borda de cima da caixa em que
            # o IME põe cada questão, que viraria um traço solto no pé) nem a
            # que repete a página onde a questão começou (o "QUÍMICA" sublinhado
            # no alto de cada página da 2ª fase do ITA 2026).
            pag_final = doc[pag_prox - 1]
            y_fim = fronteira
            tinta = _faixa_da_tinta(pag_final, 0, y_fim)
            if (
                tinta is not None
                and tinta[0] < y_fim - 12
                and not _mesmo_desenho(pag_final, doc[pag_inicio - 1], *tinta)
            ):
                y0 = max(0, tinta[0] - MARGEM_TOPO)
                pixmaps.append(recortar_regiao_pagina(pag_final, y0, y_fim))

        # Compõe PNG em memória
        nome_arquivo = f"{prova_id}_q{num:02d}.png"
        buf = io.BytesIO()
        if len(pixmaps) == 1:
            buf.write(pixmaps[0].tobytes("png"))
        else:
            img_final = compor_verticalmente(pixmaps)
            img_final.save(buf, format="PNG")
        png_bytes = buf.getvalue()

        # Salva: S3 se disponível, disco caso contrário
        json_path = dir_questoes / f"q{num:02d}.json"
        with open(json_path, encoding="utf-8") as f:
            q = json.load(f)

        if s3_client:
            s3_key = f"imagens/{prova_id}/{nome_arquivo}"
            s3_client.put_object(
                Bucket=_S3_BUCKET,
                Key=s3_key,
                Body=png_bytes,
                ContentType="image/png",
            )
            q["imagem_questao_url"] = (
                f"https://{_S3_BUCKET}.s3.{_S3_REGION}.amazonaws.com/{s3_key}"
            )
            q.pop("imagem_questao", None)
        else:
            destino = dir_img_prova / nome_arquivo
            destino.write_bytes(png_bytes)
            q["imagem_questao"] = str(destino.relative_to(PROJETO_ROOT))

        q["usa_imagem_no_render"] = True
        q["status"]["figuras_recortadas"] = True
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(q, f, ensure_ascii=False, indent=2)

        print(f"  ✓ Q{num:02d} → {'s3://' + _S3_BUCKET + '/' if s3_client else ''}{nome_arquivo}")

    # Questões que não foram localizadas
    nao_localizadas = set(numeros_todos) - set(posicoes.keys())
    if nao_localizadas:
        avisos.append(
            f"Não localizei o marcador de {len(nao_localizadas)} questões: "
            f"{sorted(nao_localizadas)}. Pode ser falha de OCR ou padrão de texto diferente."
        )

    return {"recortadas": len(posicoes), "avisos": avisos}


def main():
    parser = argparse.ArgumentParser(description="Recorta questões como imagens.")
    parser.add_argument("prova_id", help="Ex: ita_2019_fase1")
    args = parser.parse_args()

    print(f"\n=== Recortando questões de {args.prova_id} ===\n")
    resultado = processar_recortes(args.prova_id)
    print(f"\nTotal recortado: {resultado['recortadas']}")
    if resultado["avisos"]:
        print("\n⚠ Avisos:")
        for a in resultado["avisos"]:
            print(f"  - {a}")


if __name__ == "__main__":
    main()

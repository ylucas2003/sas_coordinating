#!/usr/bin/env python3
"""Carga dos simulados que a coordenação produz (docs/51, 0092).

Os simulados moram em `livros-rag/simulados/` (fora do git), uma pasta por
simulado aprovado, dentro de `definitivos/` (Física) e
`matematica/definitivos/` (Matemática). Cada pasta tem:

  * `prova.pdf` e `resolucao.pdf`, o que a coordenação abre;
  * os `.tex`, as figuras e o `estilo-ita.sty`, que viram a fonte LaTeX (.zip);
  * o `fontes.md`, com a tabela `| Q | Tópicos | Fonte | Adaptação |`, de onde
    saem os tópicos de cada questão. A coluna de fonte NÃO vai para o banco:
    o PDF não cita livro (pedido de 07/10/2026), e a tela também não. Ela vai
    só no .zip, que é o backup.

O que não está em arquivo nenhum (quando foi aprovado, se é dos difíceis, de
que provas vem a estatística) está em `catalogo.json`, na raiz da pasta de
simulados. É ele que diz QUAIS simulados entram: uma pasta de `definitivos/`
fora do catálogo não sobe, e a saída avisa.

Dois passos, como as outras cargas (`carregar_notas_sas.py`):

  1. `--empacotar PASTA`, no computador que tem a pasta: lê o catálogo e as
     pastas e escreve UM JSON no stdout, com os arquivos em base64.
  2. `--entrada -`, no servidor: lê esse JSON por stdin, grava os três
     arquivos de cada simulado no Storage e as linhas em `simulado_produzido`
     e `simulado_produzido_questao`.

A carga PARA, sem escrever nada, quando: falta arquivo; um PDF não é PDF; a
tabela do fontes.md não existe ou pula uma questão; uma questão fica sem
tópico; o nome da pasta não segue `ita-2fase-fisica-08`; o catálogo repete um
simulado ou dá nível ou data inválidos; ou quando o banco já tem OUTRO
simulado com o mesmo vestibular, fase, matéria e número.

Sem `--aplicar`, só diz o que faria. Rodar de novo atualiza as mesmas linhas
pelo identificador (o nome da pasta) e SUBSTITUI os arquivos no Storage: é
assim que uma resolução corrigida chega. Simulado que está no banco e não está
no pacote fica onde está: tirar um simulado é outra decisão, e a saída lista
quais são.

Uso (a partir de api/):
    # No computador que tem a pasta:
    python -m scripts.carregar_simulados_produzidos \\
        --empacotar ../livros-rag/simulados > simulados.json

    # Local (docker compose):
    docker compose exec -T api python -m scripts.carregar_simulados_produzidos \\
        --entrada - < simulados.json                                   # ensaio

    # No servidor, a carga chega por stdin, sem arquivo no container:
    ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m \\
        scripts.carregar_simulados_produzidos --entrada -' < simulados.json           # ensaio
    ssh <vps> 'cd /opt/sas/infra/vps && docker compose exec -T api python -m \\
        scripts.carregar_simulados_produzidos --entrada - --aplicar' < simulados.json # grava
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import re
import sys
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

#: A versão do formato do pacote. Sobe quando o JSON mudar de forma, para um
#: pacote velho parar no servidor em vez de ser lido errado.
VERSAO_DO_PACOTE = 1

#: "ita-2fase-fisica-08" → vestibular, fase, matéria, número.
PADRAO_DA_PASTA = re.compile(r"^(ita|ime)-([12])fase-([a-z]+)-(\d{2,3})$")

#: Como a matéria aparece no nome da pasta → como o banco a guarda (CHECK da 0092).
MATERIAS_DA_PASTA: dict[str, str] = {
    "matematica": "Matemática",
    "fisica": "Física",
    "quimica": "Química",
    "ingles": "Inglês",
    "portugues": "Português",
}

NIVEIS = ("padrao", "dificil")

#: Os três arquivos de cada simulado, pelo nome que têm no Storage. É o mesmo
#: conjunto de `app/storage.py::ARQUIVOS_DE_SIMULADO_PRODUZIDO`, conferido em
#: teste: aqui ele não é importado para o passo 1 rodar sem a configuração da API.
ARQUIVOS = ("prova.pdf", "resolucao.pdf", "fonte-latex.zip")

#: O que fica FORA do .zip: os dois PDFs (já sobem à parte) e o lixo de
#: compilação e de sistema.
_FORA_DO_ZIP_NA_RAIZ = {"prova.pdf", "resolucao.pdf"}
_LIXO = re.compile(r"(^\.DS_Store$|\.(aux|log|out|fls|fdb_latexmk|synctex\.gz|toc)$)")

#: Data fixa nas entradas do .zip, para o mesmo conteúdo dar os mesmos bytes:
#: empacotar duas vezes sem mudar nada não "atualiza" a fonte no Storage.
_DATA_NO_ZIP = (2026, 1, 1, 0, 0, 0)


class ErroDeCarga(Exception):
    """A carga para. A mensagem diz o simulado e o que está errado."""


@dataclass
class SimuladoDoPacote:
    identificador: str
    vestibular: str
    fase: int
    materia: str
    numero: int
    nivel: str
    base_estatistica: str
    aprovado_em: str
    questoes: list[dict[str, Any]]
    arquivos: dict[str, bytes]

    @property
    def chave_de_numero(self) -> tuple[str, int, str, int]:
        return (self.vestibular, self.fase, self.materia, self.numero)

    @property
    def rotulo(self) -> str:
        return f"{self.materia} {self.numero:02d} · {self.vestibular} {self.fase}ª fase"


# ─── Passo 1: ler a pasta ────────────────────────────────────────────────────


def partes_do_identificador(identificador: str) -> tuple[str, int, str, int]:
    """("ITA", 2, "Física", 8) a partir de "ita-2fase-fisica-08"."""
    achado = PADRAO_DA_PASTA.match(identificador)
    if not achado:
        raise ErroDeCarga(
            f"{identificador}: o nome da pasta não segue o padrão ita-2fase-fisica-08."
        )
    vestibular, fase, materia, numero = achado.groups()
    if materia not in MATERIAS_DA_PASTA:
        raise ErroDeCarga(f"{identificador}: matéria desconhecida no nome da pasta ({materia}).")
    return vestibular.upper(), int(fase), MATERIAS_DA_PASTA[materia], int(numero)


def ler_topicos(fontes_md: str, identificador: str) -> list[dict[str, Any]]:
    """As questões e os tópicos da tabela `| Q | Tópicos | … |` do fontes.md.

    Lê só as duas primeiras colunas. Os tópicos são separados por ";" e
    guardados como estão, com o assunto entre parênteses quando há
    ("Física Quântica (corpo negro)"). Para se a tabela não existe, se uma
    questão não tem tópico, ou se a numeração não é 1, 2, …, N: uma questão
    pulada ou repetida quer dizer que a tabela foi editada pela metade.
    """
    linhas = fontes_md.splitlines()
    inicio = next(
        (
            i
            for i, linha in enumerate(linhas)
            if [c.strip() for c in linha.strip().strip("|").split("|")][:2] == ["Q", "Tópicos"]
        ),
        None,
    )
    if inicio is None:
        raise ErroDeCarga(f"{identificador}: o fontes.md não tem a tabela | Q | Tópicos |.")

    questoes = []
    # `inicio + 2`: pula o cabeçalho e a linha de traços.
    for linha in linhas[inicio + 2 :]:
        if not linha.strip().startswith("|"):
            break
        celulas = [c.strip() for c in linha.strip().strip("|").split("|")]
        if len(celulas) < 2 or not celulas[0].isdigit():
            raise ErroDeCarga(f"{identificador}: linha da tabela de tópicos ilegível: {linha!r}")
        topicos = [t.strip() for t in celulas[1].split(";") if t.strip()]
        if not topicos:
            raise ErroDeCarga(f"{identificador}: a questão {celulas[0]} não tem tópico.")
        questoes.append({"numero": int(celulas[0]), "topicos": topicos})

    numeros = [q["numero"] for q in questoes]
    if not numeros or numeros != list(range(1, len(numeros) + 1)):
        raise ErroDeCarga(
            f"{identificador}: a tabela de tópicos não numera as questões de 1 a N ({numeros})."
        )
    return questoes


def montar_zip(pasta: Path, identificador: str) -> bytes:
    """A fonte LaTeX: tudo da pasta, menos os dois PDFs da raiz e o lixo.

    Dentro do .zip, os arquivos ficam numa pasta com o nome do simulado: quem
    descompacta dois na mesma pasta não mistura um `prova.tex` com o outro.
    """
    arquivos = sorted(
        p
        for p in pasta.rglob("*")
        if p.is_file()
        and not _LIXO.search(p.name)
        and not (p.parent == pasta and p.name in _FORA_DO_ZIP_NA_RAIZ)
    )
    if not any(p.suffix == ".tex" for p in arquivos):
        raise ErroDeCarga(f"{identificador}: a pasta não tem .tex para a fonte LaTeX.")
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in arquivos:
            info = zipfile.ZipInfo(f"{identificador}/{p.relative_to(pasta).as_posix()}", _DATA_NO_ZIP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    return saida.getvalue()


def _ler_pdf(caminho: Path, identificador: str) -> bytes:
    if not caminho.is_file():
        raise ErroDeCarga(f"{identificador}: falta {caminho.name}.")
    conteudo = caminho.read_bytes()
    if not conteudo.startswith(b"%PDF-"):
        raise ErroDeCarga(f"{identificador}: {caminho.name} não é um PDF.")
    return conteudo


def _conferir_catalogo(entrada: dict[str, Any], onde: str) -> tuple[str, str, str]:
    nivel = entrada.get("nivel", "padrao")
    if nivel not in NIVEIS:
        raise ErroDeCarga(f"{onde}: nível {nivel!r} inválido (use {' ou '.join(NIVEIS)}).")
    try:
        aprovado_em = date.fromisoformat(str(entrada.get("aprovado_em"))).isoformat()
    except ValueError:
        raise ErroDeCarga(f"{onde}: aprovado_em precisa ser AAAA-MM-DD.") from None
    base = str(entrada.get("base_estatistica") or "").strip()
    if not base:
        raise ErroDeCarga(f"{onde}: falta base_estatistica no catálogo.")
    return nivel, aprovado_em, base


def empacotar(raiz: Path) -> tuple[dict[str, Any], list[str]]:
    """Lê o catálogo e as pastas; devolve o pacote e as linhas do relatório."""
    caminho_catalogo = raiz / "catalogo.json"
    if not caminho_catalogo.is_file():
        raise ErroDeCarga(f"falta {caminho_catalogo}.")
    catalogo = json.loads(caminho_catalogo.read_text(encoding="utf-8"))

    simulados: list[dict[str, Any]] = []
    vistas: set[Path] = set()
    for entrada in catalogo.get("simulados", []):
        relativa = str(entrada.get("pasta") or "")
        pasta = (raiz / relativa).resolve()
        onde = f"catalogo.json, {relativa or '(sem pasta)'}"
        if not relativa or not pasta.is_dir() or not pasta.is_relative_to(raiz.resolve()):
            raise ErroDeCarga(f"{onde}: a pasta não existe dentro de {raiz}.")
        vistas.add(pasta)
        identificador = pasta.name
        partes_do_identificador(identificador)
        nivel, aprovado_em, base = _conferir_catalogo(entrada, onde)
        fontes = pasta / "fontes.md"
        if not fontes.is_file():
            raise ErroDeCarga(f"{identificador}: falta fontes.md.")
        simulados.append(
            {
                "identificador": identificador,
                "nivel": nivel,
                "base_estatistica": base,
                "aprovado_em": aprovado_em,
                "questoes": ler_topicos(fontes.read_text(encoding="utf-8"), identificador),
                "arquivos": {
                    "prova.pdf": _b64(_ler_pdf(pasta / "prova.pdf", identificador)),
                    "resolucao.pdf": _b64(_ler_pdf(pasta / "resolucao.pdf", identificador)),
                    "fonte-latex.zip": _b64(montar_zip(pasta, identificador)),
                },
            }
        )

    pacote = {"versao": VERSAO_DO_PACOTE, "simulados": simulados}
    # Confere o pacote com as MESMAS regras do servidor, antes de ele viajar.
    lidos = ler_pacote(pacote)
    relatorio = [f"  {s.identificador:<28} {s.rotulo} · {len(s.questoes)} questões" for s in lidos]

    fora = sorted(
        p.name
        for p in raiz.rglob("definitivos/*")
        if p.is_dir() and p.resolve() not in vistas
    )
    if fora:
        relatorio.append(
            f"  ⚠ {len(fora)} pasta(s) em definitivos/ fora do catálogo, NÃO empacotadas: "
            + ", ".join(fora)
        )
    return pacote, relatorio


def _b64(conteudo: bytes) -> str:
    return base64.b64encode(conteudo).decode("ascii")


# ─── Passo 2: ler o pacote e gravar ─────────────────────────────────────────


def ler_pacote(dados: Any) -> list[SimuladoDoPacote]:
    """Confere o pacote inteiro antes de qualquer escrita."""
    if not isinstance(dados, dict) or dados.get("versao") != VERSAO_DO_PACOTE:
        raise ErroDeCarga(
            f"o pacote não é da versão {VERSAO_DO_PACOTE}: empacote de novo com este script."
        )
    lidos: list[SimuladoDoPacote] = []
    for bruto in dados.get("simulados") or []:
        identificador = str(bruto.get("identificador") or "")
        vestibular, fase, materia, numero = partes_do_identificador(identificador)
        nivel, aprovado_em, base = _conferir_catalogo(bruto, identificador)
        questoes = bruto.get("questoes") or []
        numeros = [q.get("numero") for q in questoes]
        if not numeros or numeros != list(range(1, len(numeros) + 1)):
            raise ErroDeCarga(f"{identificador}: as questões não vão de 1 a N ({numeros}).")
        if any(not q.get("topicos") for q in questoes):
            raise ErroDeCarga(f"{identificador}: há questão sem tópico.")
        arquivos_brutos = bruto.get("arquivos") or {}
        if set(arquivos_brutos) != set(ARQUIVOS):
            raise ErroDeCarga(
                f"{identificador}: o pacote precisa de exatamente {', '.join(ARQUIVOS)}."
            )
        try:
            arquivos = {nome: base64.b64decode(v, validate=True) for nome, v in arquivos_brutos.items()}
        except (ValueError, TypeError):
            raise ErroDeCarga(f"{identificador}: arquivo com base64 inválido.") from None
        for nome in ("prova.pdf", "resolucao.pdf"):
            if not arquivos[nome].startswith(b"%PDF-"):
                raise ErroDeCarga(f"{identificador}: {nome} não é um PDF.")
        if not zipfile.is_zipfile(io.BytesIO(arquivos["fonte-latex.zip"])):
            raise ErroDeCarga(f"{identificador}: fonte-latex.zip não é um .zip.")
        lidos.append(
            SimuladoDoPacote(
                identificador=identificador,
                vestibular=vestibular,
                fase=fase,
                materia=materia,
                numero=numero,
                nivel=nivel,
                base_estatistica=base,
                aprovado_em=aprovado_em,
                questoes=[
                    {"numero": int(q["numero"]), "topicos": [str(t) for t in q["topicos"]]}
                    for q in questoes
                ],
                arquivos=arquivos,
            )
        )

    if not lidos:
        raise ErroDeCarga("o pacote não tem simulado nenhum.")
    for atributo, nome in (("identificador", "identificador"), ("chave_de_numero", "número")):
        valores = [getattr(s, atributo) for s in lidos]
        repetidos = {v for v in valores if valores.count(v) > 1}
        if repetidos:
            raise ErroDeCarga(f"o pacote repete {nome}: {sorted(map(str, repetidos))}.")
    return lidos


def _no_banco(cliente) -> list[dict[str, Any]]:
    return (
        cliente.table("simulado_produzido")
        .select("id, identificador, vestibular, fase, materia, numero")
        .execute()
        .data
        or []
    )


def conferir_contra_o_banco(
    lidos: list[SimuladoDoPacote], no_banco: list[dict[str, Any]]
) -> None:
    """Para se o banco já tem OUTRO simulado com o mesmo número.

    É o caso de uma pasta renomeada (`ita-2fase-fisica-08` virou
    `ita-2fase-fisica-08b`): a carga criaria uma segunda linha, e o UNIQUE da
    0092 a recusaria no meio, com metade dos arquivos já gravados.
    """
    por_numero = {
        (s["vestibular"], int(s["fase"]), s["materia"], int(s["numero"])): s["identificador"]
        for s in no_banco
    }
    for s in lidos:
        outro = por_numero.get(s.chave_de_numero)
        if outro is not None and outro != s.identificador:
            raise ErroDeCarga(
                f"{s.identificador}: o banco já tem {outro} como {s.rotulo}. "
                "Renomear um simulado é decisão à parte; a carga não troca um pelo outro."
            )


def aplicar_carga(
    cliente,
    lidos: list[SimuladoDoPacote],
    salvar: Callable[..., str],
) -> None:
    """Grava os arquivos ANTES da linha, para nenhuma linha apontar para um
    arquivo que ainda não existe. As questões são trocadas inteiras: a tabela
    do fontes.md é a verdade, e uma questão que saiu dela sai do banco."""
    agora = datetime.now(UTC).isoformat()
    for s in lidos:
        chaves = {
            nome: salvar(identificador=s.identificador, nome_arquivo=nome, conteudo=conteudo)
            for nome, conteudo in s.arquivos.items()
        }
        linha = (
            cliente.table("simulado_produzido")
            .upsert(
                {
                    "identificador": s.identificador,
                    "vestibular": s.vestibular,
                    "fase": s.fase,
                    "materia": s.materia,
                    "numero": s.numero,
                    "nivel": s.nivel,
                    "base_estatistica": s.base_estatistica,
                    "aprovado_em": s.aprovado_em,
                    "prova_storage": chaves["prova.pdf"],
                    "resolucao_storage": chaves["resolucao.pdf"],
                    "fonte_latex_storage": chaves["fonte-latex.zip"],
                    "carregado_em": agora,
                },
                on_conflict="identificador",
            )
            .execute()
            .data[0]
        )
        cliente.table("simulado_produzido_questao").delete().eq(
            "simulado_produzido_id", linha["id"]
        ).execute()
        cliente.table("simulado_produzido_questao").insert(
            [
                {"simulado_produzido_id": linha["id"], "numero": q["numero"], "topicos": q["topicos"]}
                for q in s.questoes
            ]
        ).execute()


def _tamanho(s: SimuladoDoPacote) -> str:
    total = sum(len(c) for c in s.arquivos.values())
    return f"{total / 1_000_000:.1f} MB".replace(".", ",")


def carregar(
    cliente,
    dados: Any,
    *,
    aplicar: bool,
    salvar: Callable[..., str] | None = None,
    saida=sys.stdout,
) -> int:
    try:
        lidos = ler_pacote(dados)
        no_banco = _no_banco(cliente)
        conferir_contra_o_banco(lidos, no_banco)
    except ErroDeCarga as erro:
        print(f"PARADO: {erro}", file=saida)
        return 2

    existentes = {s["identificador"] for s in no_banco}
    print(f"{len(lidos)} simulados no pacote:", file=saida)
    for s in lidos:
        acao = "atualiza" if s.identificador in existentes else "novo"
        print(
            f"  {acao:<8} {s.identificador:<28} {s.rotulo} · {len(s.questoes)} questões · "
            f"{_tamanho(s)}",
            file=saida,
        )
    fora = sorted(existentes - {s.identificador for s in lidos})
    if fora:
        print(f"No banco e fora do pacote (ficam como estão): {', '.join(fora)}", file=saida)

    if not aplicar:
        print("Ensaio: nada foi gravado. Rode com --aplicar para gravar.", file=saida)
        return 0

    if salvar is None:
        from app.storage import salvar_arquivo_de_simulado_produzido

        salvar = salvar_arquivo_de_simulado_produzido
    aplicar_carga(cliente, lidos, salvar)
    print(f"Gravado: {len(lidos)} simulados, {len(lidos) * len(ARQUIVOS)} arquivos.", file=saida)
    return 0


def _ler_json(caminho: str) -> Any:
    if caminho == "-":
        return json.load(sys.stdin)
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def main() -> int:
    p = argparse.ArgumentParser(description="Carga dos simulados produzidos (docs/51).")
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument("--empacotar", metavar="PASTA", help="livros-rag/simulados, com o catalogo.json")
    modo.add_argument("--entrada", help="o pacote JSON ('-' lê de stdin)")
    p.add_argument("--aplicar", action="store_true", help="com --entrada: grava; sem isto, só ensaia")
    args = p.parse_args()

    if args.empacotar:
        try:
            pacote, relatorio = empacotar(Path(args.empacotar))
        except ErroDeCarga as erro:
            print(f"PARADO: {erro}", file=sys.stderr)
            return 2
        print(f"Empacotados {len(pacote['simulados'])} simulados:", file=sys.stderr)
        for linha in relatorio:
            print(linha, file=sys.stderr)
        json.dump(pacote, sys.stdout)
        print(file=sys.stdout)
        return 0

    from dotenv import load_dotenv

    # Só rodando como script (tests/test_scripts_sem_efeito_no_import.py).
    load_dotenv()
    from app.supabase_client import get_supabase

    return carregar(get_supabase(), _ler_json(args.entrada), aplicar=args.aplicar)


if __name__ == "__main__":
    sys.exit(main())

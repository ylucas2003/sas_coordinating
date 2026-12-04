#!/usr/bin/env python3
"""Cria, liga ou desativa uma conta da coordenação SAS (docs/47 §10).

A coordenação SAS entra pelo Canvas, como o aluno SAS (pedido de 04/12/2026), e
não tem senha. A conta tem até duas portas, e precisa de pelo menos uma (0084):

  * `--canvas-user-id`: entra pelo botão do Canvas com essa conta do Canvas;
  * `--ligar-a EMAIL`: é a MESMA pessoa de uma conta da coordenação do Ari de
    Sá. Entra pela senha de lá e, ao entrar, escolhe para que lado vai.

Uso (a partir de api/):
    python -m scripts.criar_coordenador_sas --listar
    python -m scripts.criar_coordenador_sas --nome "Ana" --canvas-user-id 6145
    python -m scripts.criar_coordenador_sas --ligar-a leo@aridesa.com.br
    python -m scripts.criar_coordenador_sas --canvas-user-id 6145 --desativar

O nome da conta ligada vem da conta do Ari de Sá quando `--nome` não é dado.

⚠️ **A conta SAS existente é ATUALIZADA, e mantém o `id`**, pelo motivo de
`criar_coordenador.py`: a trilha de auditoria aponta para ele. Ela é achada por
qualquer uma das duas portas dadas; se as duas portas apontarem para contas
DIFERENTES, o script para, porque juntar duas contas é decisão de pessoa.

Não há senha para sortear nem arquivo para entregar: quem entra pelo Canvas usa
a senha do Canvas, e quem é ligado usa a do Ari de Sá.
"""

from __future__ import annotations

import argparse
import sys

TABELA = "usuario_coordenacao_sas"
_COLUNAS = "id, nome, ativo, canvas_user_id, usuario_coordenacao_id"


def _mascarar_email(email: str | None) -> str:
    local, _, dominio = (email or "").partition("@")
    return f"{local[:2]}***@{dominio}" if dominio else "—"


def _listar(cliente) -> int:
    contas = (
        cliente.table(TABELA)
        .select(f"{_COLUNAS}, ultimo_login_em")
        .order("nome")
        .execute()
        .data
        or []
    )
    if not contas:
        print("Nenhuma conta da coordenação SAS.")
        return 0
    ids_ari = [c["usuario_coordenacao_id"] for c in contas if c.get("usuario_coordenacao_id")]
    email_do_ari = {}
    if ids_ari:
        email_do_ari = {
            linha["id"]: linha.get("email")
            for linha in (
                cliente.table("usuario_coordenacao").select("id, email").in_("id", ids_ari).execute().data
                or []
            )
        }
    print(f"{'ATIVO':<6} {'NOME':<28} {'CANVAS':<10} {'LIGADA AO ARI DE SÁ':<28} ÚLTIMO LOGIN")
    for c in contas:
        ligada = c.get("usuario_coordenacao_id")
        print(
            f"{('sim' if c.get('ativo') else 'não'):<6} "
            f"{(c.get('nome') or '')[:28]:<28} "
            f"{(c.get('canvas_user_id') or '—'):<10} "
            f"{(_mascarar_email(email_do_ari.get(ligada)) if ligada else '—'):<28} "
            f"{(c.get('ultimo_login_em') or '—')[:19]}"
        )
    print(f"\n{len(contas)} conta(s).")
    return 0


def _conta_do_ari(cliente, email: str) -> dict | None:
    linhas = (
        cliente.table("usuario_coordenacao")
        .select("id, nome, ativo")
        .eq("email", email.strip().lower())
        .limit(1)
        .execute()
        .data
    )
    return linhas[0] if linhas else None


def _achar(cliente, coluna: str, valor: str) -> dict | None:
    linhas = cliente.table(TABELA).select(_COLUNAS).eq(coluna, valor).limit(1).execute().data
    return linhas[0] if linhas else None


def gravar(
    cliente,
    *,
    nome: str | None,
    canvas_user_id: str | None,
    ligar_a: str | None,
    desativar: bool = False,
) -> int:
    if not canvas_user_id and not ligar_a:
        print("Informe --canvas-user-id, --ligar-a ou os dois: a conta precisa de uma porta.")
        return 1
    if canvas_user_id is not None and not canvas_user_id.isdigit():
        print("--canvas-user-id é o número da conta no Canvas.")
        return 1

    ari = None
    if ligar_a:
        ari = _conta_do_ari(cliente, ligar_a)
        if not ari:
            print(f"{_mascarar_email(ligar_a)} não é conta da coordenação do Ari de Sá.")
            return 1

    pela_porta_canvas = _achar(cliente, "canvas_user_id", canvas_user_id) if canvas_user_id else None
    pela_porta_ari = _achar(cliente, "usuario_coordenacao_id", ari["id"]) if ari else None
    if pela_porta_canvas and pela_porta_ari and pela_porta_canvas["id"] != pela_porta_ari["id"]:
        print("O Canvas e a conta do Ari de Sá já são de DUAS contas SAS diferentes. Nada foi gravado.")
        return 1
    existente = pela_porta_canvas or pela_porta_ari

    if desativar:
        if not existente:
            print("Não há conta SAS com essa porta.")
            return 1
        cliente.table(TABELA).update({"ativo": False}).eq("id", existente["id"]).execute()
        print(f"Conta SAS de {existente['nome']} desativada. A sessão aberta vale até expirar (8h).")
        return 0

    nome_final = (nome or "").strip() or (existente or {}).get("nome") or (ari or {}).get("nome")
    if not nome_final:
        print("--nome é obrigatório para conta nova só com Canvas.")
        return 1

    dados: dict = {"nome": nome_final, "ativo": True}
    if canvas_user_id:
        dados["canvas_user_id"] = canvas_user_id
    if ari:
        dados["usuario_coordenacao_id"] = ari["id"]

    if existente:
        cliente.table(TABELA).update(dados).eq("id", existente["id"]).execute()
        acao = "atualizada"
    else:
        cliente.table(TABELA).insert(dados).execute()
        acao = "criada"

    portas = []
    if canvas_user_id or (existente or {}).get("canvas_user_id"):
        portas.append(f"Canvas {canvas_user_id or existente['canvas_user_id']}")
    if ari or (existente or {}).get("usuario_coordenacao_id"):
        portas.append("senha do Ari de Sá, com escolha de lado")
    print(f"Conta SAS {acao}: {nome_final} — entra por: {', '.join(portas)}.")
    if ari and not ari.get("ativo"):
        print("⚠️ A conta do Ari de Sá ligada está DESATIVADA: por essa porta ninguém entra.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Contas da coordenação SAS (docs/47 §10).")
    p.add_argument("--listar", action="store_true")
    p.add_argument("--nome")
    p.add_argument("--canvas-user-id", help="a conta do Canvas que entra pelo botão do Canvas")
    p.add_argument("--ligar-a", metavar="EMAIL",
                   help="e-mail da conta do Ari de Sá da mesma pessoa (entra pela senha e escolhe)")
    p.add_argument("--desativar", action="store_true")
    args = p.parse_args()

    from dotenv import load_dotenv

    # Só rodando como script (tests/test_scripts_sem_efeito_no_import.py).
    load_dotenv()
    from app.supabase_client import get_supabase

    cliente = get_supabase()
    if args.listar:
        return _listar(cliente)
    return gravar(
        cliente,
        nome=args.nome,
        canvas_user_id=args.canvas_user_id,
        ligar_a=args.ligar_a,
        desativar=args.desativar,
    )


if __name__ == "__main__":
    sys.exit(main())

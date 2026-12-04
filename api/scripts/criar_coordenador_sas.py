#!/usr/bin/env python3
"""Cria, liga ou desativa uma conta da coordenação SAS (docs/47 §10).

A coordenação SAS entra como a do Ari de Sá, com e-mail e senha, pela mesma
tela (0085). A conta tem UMA de duas portas:

  * `--email` (com `--nome`): e-mail e senha próprios. A senha é a de `--senha`
    ou, sem ela, sorteada e gravada num arquivo, como em `criar_coordenador.py`;
  * `--ligar-a EMAIL`: é a MESMA pessoa de uma conta da coordenação do Ari de
    Sá. Entra pela senha de lá e, ao entrar, escolhe para que lado vai.

Uso (a partir de api/):
    python -m scripts.criar_coordenador_sas --listar
    python -m scripts.criar_coordenador_sas --email ana@escola.com --nome "Ana"
    python -m scripts.criar_coordenador_sas --email ana@escola.com --nome "Ana" --senha -   # lê do stdin
    python -m scripts.criar_coordenador_sas --ligar-a leo@aridesa.com.br
    python -m scripts.criar_coordenador_sas --email ana@escola.com --desativar

`--senha -` lê a senha da entrada padrão: no servidor, uma senha na linha de
comando aparece na lista de processos de quem estiver olhando.

O e-mail não pode ser de conta do Ari de Sá: o login procura lá primeiro, e a
conta SAS nunca seria achada (quem é dos dois lados usa `--ligar-a`).

⚠️ **A conta SAS existente é ATUALIZADA, e mantém o `id`**, pelo motivo de
`criar_coordenador.py`: a trilha de auditoria aponta para ele. Rodar de novo
com `--email` troca o nome e a senha.
"""

from __future__ import annotations

import argparse
import secrets
import sys

TABELA = "usuario_coordenacao_sas"
_COLUNAS = "id, nome, ativo, email, usuario_coordenacao_id"
SENHA_MINIMA = 12  # a mesma régua de criar_coordenador.py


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
    print(f"{'ATIVO':<6} {'NOME':<28} {'ENTRA COM':<42} ÚLTIMO LOGIN")
    for c in contas:
        ligada = c.get("usuario_coordenacao_id")
        porta = (
            f"senha do Ari de Sá ({_mascarar_email(email_do_ari.get(ligada))})"
            if ligada
            else f"e-mail e senha ({_mascarar_email(c.get('email'))})"
        )
        print(
            f"{('sim' if c.get('ativo') else 'não'):<6} "
            f"{(c.get('nome') or '')[:28]:<28} "
            f"{porta[:42]:<42} "
            f"{(c.get('ultimo_login_em') or '—')[:19]}"
        )
    print(f"\n{len(contas)} conta(s).")
    return 0


def _conta_do_ari(cliente, email: str) -> dict | None:
    linhas = (
        cliente.table("usuario_coordenacao")
        .select("id, nome, ativo")
        .eq("email", email)
        .limit(1)
        .execute()
        .data
    )
    return linhas[0] if linhas else None


def _achar(cliente, coluna: str, valor: str) -> dict | None:
    linhas = cliente.table(TABELA).select(_COLUNAS).eq(coluna, valor).limit(1).execute().data
    return linhas[0] if linhas else None


def gravar_por_email(
    cliente,
    *,
    email: str,
    nome: str | None,
    senha: str | None,
    desativar: bool = False,
) -> int:
    """Conta SAS com e-mail e senha próprios. Devolve o código de saída."""
    from app.auth import hash_senha

    email = email.strip().lower()
    if "@" not in email:
        print("--email precisa ser um e-mail.")
        return 1
    existente = _achar(cliente, "email", email)

    if desativar:
        if not existente:
            print(f"Não há conta SAS com {_mascarar_email(email)}.")
            return 1
        cliente.table(TABELA).update({"ativo": False}).eq("id", existente["id"]).execute()
        print(f"Conta SAS de {existente['nome']} desativada. A sessão aberta vale até expirar (8h).")
        return 0

    if _conta_do_ari(cliente, email):
        print(
            f"{_mascarar_email(email)} é conta da coordenação do Ari de Sá: o login acha a de lá "
            "primeiro, e esta nunca seria usada. Para quem é dos dois lados, use --ligar-a."
        )
        return 1
    nome_final = (nome or "").strip() or (existente or {}).get("nome")
    if not nome_final:
        print("--nome é obrigatório para conta nova.")
        return 1

    sorteada = senha is None
    if sorteada:
        senha = secrets.token_urlsafe(12)
    elif len(senha) < SENHA_MINIMA:
        print(f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres.")
        return 1

    destino = None
    if sorteada:
        # Resolvido e testado ANTES do banco, pelo motivo de criar_coordenador.py:
        # uma senha sorteada gravada só como hash fica perdida para sempre.
        from scripts.criar_coordenador import _destino_da_senha

        destino = _destino_da_senha(f"senha-coord-sas-{email.split('@')[0]}.txt")

    dados = {"email": email, "nome": nome_final, "senha_hash": hash_senha(senha), "ativo": True}
    if existente:
        # Com geração nova: a senha nova encerra as sessões abertas (docs/48 §3.2).
        from app.senha_da_conta import trocar_geracao

        trocar_geracao(cliente, TABELA, existente["id"], dados)
        acao = "atualizada (nome e senha)"
    else:
        cliente.table(TABELA).insert(dados).execute()
        acao = "criada"
    print(f"Conta SAS {acao}: {nome_final} — entra com {_mascarar_email(email)} e senha.")
    if destino:
        destino.write_text(f"{email}\t{senha}\n", encoding="utf-8")
        print(f"Senha gravada em {destino} (chmod 600).")
        print("Entregue pelo canal do colégio e APAGUE o arquivo.")
    return 0


def gravar_ligada(cliente, *, ligar_a: str, nome: str | None, desativar: bool = False) -> int:
    """Conta SAS da mesma pessoa de uma conta do Ari de Sá. Devolve o código de saída."""
    ari = _conta_do_ari(cliente, ligar_a.strip().lower())
    if not ari:
        print(f"{_mascarar_email(ligar_a)} não é conta da coordenação do Ari de Sá.")
        return 1
    existente = _achar(cliente, "usuario_coordenacao_id", ari["id"])

    if desativar:
        if not existente:
            print("Não há conta SAS ligada a essa conta do Ari de Sá.")
            return 1
        cliente.table(TABELA).update({"ativo": False}).eq("id", existente["id"]).execute()
        print(f"Conta SAS de {existente['nome']} desativada. A sessão aberta vale até expirar (8h).")
        return 0

    nome_final = (nome or "").strip() or (existente or {}).get("nome") or ari.get("nome")
    dados = {"nome": nome_final, "ativo": True, "usuario_coordenacao_id": ari["id"]}
    if existente:
        cliente.table(TABELA).update(dados).eq("id", existente["id"]).execute()
        acao = "atualizada"
    else:
        cliente.table(TABELA).insert(dados).execute()
        acao = "criada"
    print(f"Conta SAS {acao}: {nome_final} — entra pela senha do Ari de Sá e escolhe o lado.")
    if not ari.get("ativo"):
        print("⚠️ A conta do Ari de Sá ligada está DESATIVADA: por essa porta ninguém entra.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Contas da coordenação SAS (docs/47 §10).")
    p.add_argument("--listar", action="store_true")
    p.add_argument("--email", help="e-mail de login da conta SAS (conta com senha própria)")
    p.add_argument("--nome")
    p.add_argument("--senha", help="a senha; '-' lê do stdin; sem ela, uma é sorteada")
    p.add_argument("--ligar-a", metavar="EMAIL",
                   help="e-mail da conta do Ari de Sá da mesma pessoa (entra pela senha e escolhe)")
    p.add_argument("--desativar", action="store_true")
    args = p.parse_args()

    if not args.listar and bool(args.email) == bool(args.ligar_a):
        p.error("informe --email OU --ligar-a (uma conta tem uma porta só)")
    if args.ligar_a and args.senha:
        p.error("conta ligada não tem senha própria: usa a do Ari de Sá")

    senha = args.senha
    if senha == "-":
        senha = sys.stdin.readline().rstrip("\n")

    from dotenv import load_dotenv

    # Só rodando como script (tests/test_scripts_sem_efeito_no_import.py).
    load_dotenv()
    from app.supabase_client import get_supabase

    cliente = get_supabase()
    if args.listar:
        return _listar(cliente)
    if args.ligar_a:
        return gravar_ligada(cliente, ligar_a=args.ligar_a, nome=args.nome, desativar=args.desativar)
    return gravar_por_email(
        cliente, email=args.email, nome=args.nome, senha=senha, desativar=args.desativar
    )


if __name__ == "__main__":
    sys.exit(main())

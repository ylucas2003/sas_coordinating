#!/usr/bin/env python3
"""Cria ou atualiza um usuário da coordenação (docs/15 §Etapa 7, item 7.1).

Substitui a credencial única de COORDENADOR_EMAIL/COORDENADOR_SENHA por uma
conta por pessoa, na tabela `usuario_coordenacao` (migration 0021), com o
`papel` da 0045 dizendo o que ela pode a mais (docs/35 §11).

Uso (a partir de api/):
    python -m scripts.criar_coordenador --listar
    python -m scripts.criar_coordenador --email leo@aridesa.com --nome "Leonardo"
    python -m scripts.criar_coordenador --email leo@aridesa.com --nome "Leonardo" --senha "..."
    python -m scripts.criar_coordenador --email leo@aridesa.com --nome "Leonardo" --papel administrador
    python -m scripts.criar_coordenador --email leo@aridesa.com --desativar
    python -m scripts.criar_coordenador --sas --listar
    python -m scripts.criar_coordenador --sas --email ana@escola.com --nome "Ana"

Com `--sas`, a conta é da coordenação SAS (`usuario_coordenacao_sas`, 0083,
docs/47 §8.1): mesma porta de e-mail e senha, outro casco. Ela não tem papel —
administrador é só do Ari de Sá —, então `--sas` recusa `--papel`.

⚠️ **Um e-mail pertence a um lado só.** O login procura primeiro no Ari de Sá
(`routes/auth.py::login`): uma conta SAS com e-mail que também está em
`usuario_coordenacao` nunca entraria, e uma conta do Ari de Sá criada com o
e-mail de uma SAS tomaria a porta dela calada. O script recusa os dois casos.

Sem --senha, uma é sorteada. Ela NÃO vai para o stdout: num Job de cluster o
stdout é capturado pelo coletor de logs e retido pela política padrão. Vai para
um arquivo com chmod 600, que quem provisiona lê e apaga.

⚠️ **Quando o e-mail já existe, este script ATUALIZA a linha e mantém o `id`.**
Isso não é conveniência: `evento_auditoria.ator_id` aponta para esse id, e uma
conta nova deixaria a trilha inteira da pessoa órfã (docs/35 §11.2). É por isso
que promover o administrador é `--papel administrador` na conta que já existe,
e nunca criar outra.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import secrets
import sys
import tempfile

from dotenv import load_dotenv

# Só rodando como script: importado por um teste, despejaria o .env real no
# os.environ da suíte inteira (tests/test_scripts_sem_efeito_no_import.py).
if __name__ == "__main__":
    load_dotenv()

from postgrest.exceptions import APIError

from app.auth import hash_senha
from app.supabase_client import get_supabase

SENHA_MINIMA = 12   # esta conta lê a base toda — e a de administrador também escreve nota

PAPEIS = ("coordenador", "administrador")

TABELA_ARI_DE_SA = "usuario_coordenacao"
TABELA_SAS = "usuario_coordenacao_sas"


def _destino_da_senha(nome_arquivo: str) -> pathlib.Path:
    """Escolhe onde gravar a senha, e prova que dá para escrever ANTES do banco.

    A imagem de produção roda como uid 10001 e não é dona de /app: gravar no
    diretório de trabalho levanta PermissionError. Se isso acontecesse DEPOIS
    do update no banco — que era o caso — uma senha sorteada ficaria gravada
    como hash e perdida para sempre, sem ninguém conseguir entrar.

    Por isso: resolve o destino, testa a escrita, e só então o chamador toca no
    banco. `SAS_SAIDA_SENHA` permite apontar para um volume montado.
    """
    base = pathlib.Path(os.environ.get("SAS_SAIDA_SENHA", tempfile.gettempdir()))
    base.mkdir(parents=True, exist_ok=True)
    destino = base / nome_arquivo
    destino.touch()          # levanta aqui, antes de qualquer escrita no banco
    destino.chmod(0o600)
    return destino


def _mascarar_email(email: str) -> str:
    local, _, dominio = (email or "").partition("@")
    return f"{local[:2]}***@{dominio}" if dominio else "—"


def _outro_lado(tabela: str) -> str:
    return TABELA_SAS if tabela == TABELA_ARI_DE_SA else TABELA_ARI_DE_SA


def _email_no_outro_lado(cliente, tabela: str, email: str) -> bool:
    """O e-mail já é de uma conta do OUTRO lado? (ver o ⚠️ do topo)

    Sem a tabela SAS (base sem a 0083) não há outro lado, e o Ari de Sá
    continua criando conta como sempre.
    """
    try:
        return bool(
            cliente.table(_outro_lado(tabela)).select("id").eq("email", email).limit(1).execute().data
        )
    except APIError:
        if tabela == TABELA_ARI_DE_SA:
            return False
        raise


def _listar(cliente, tabela: str) -> int:
    # A tabela SAS não tem `papel`: pedi-lo faria o PostgREST recusar o select.
    colunas = "email, nome, ativo, criado_em, ultimo_login_em"
    if tabela == TABELA_ARI_DE_SA:
        colunas += ", papel"
    linhas = (
        cliente.table(tabela)
        .select(colunas)
        .order("nome")
        .execute()
        .data
        or []
    )
    if not linhas:
        print("Nenhum usuário de coordenação. O login da coordenação NÃO vai funcionar.")
        print("Crie o primeiro com --email e --nome.")
        return 0
    print(f"{'ATIVO':<6} {'PAPEL':<14} {'NOME':<28} {'E-MAIL':<28} ÚLTIMO LOGIN")
    for u in linhas:
        print(
            f"{('sim' if u.get('ativo') else 'não'):<6} "
            f"{(u.get('papel') or ('—' if tabela == TABELA_SAS else 'coordenador')):<14} "
            f"{(u.get('nome') or '')[:28]:<28} "
            f"{_mascarar_email(u.get('email')):<28} "
            f"{(u.get('ultimo_login_em') or '—')[:19]}"
        )
    print(f"\n{len(linhas)} usuário(s).")
    return 0


def _gravar(
    cliente,
    email: str,
    nome: str,
    senha: str | None,
    desativar: bool,
    papel: str | None,
    tabela: str = TABELA_ARI_DE_SA,
) -> int:
    email = email.strip().lower()
    sas = tabela == TABELA_SAS
    existente = (
        cliente.table(tabela)
        .select("id, nome" if sas else "id, nome, papel")
        .eq("email", email)
        .limit(1)
        .execute()
        .data
    )

    if desativar:
        if not existente:
            print(f"{email} não existe.")
            return 1
        cliente.table(tabela).update({"ativo": False}).eq("id", existente[0]["id"]).execute()
        print(f"{email} desativado. Os tokens já emitidos continuam valendo até expirar (8h).")
        return 0

    if _email_no_outro_lado(cliente, tabela, email):
        lado = "do Ari de Sá" if sas else "da coordenação SAS"
        print(f"{email} já é de uma conta {lado}. Um e-mail pertence a um lado só (ver o topo).")
        return 1

    if senha is None:
        senha = secrets.token_urlsafe(12)
    elif len(senha) < SENHA_MINIMA:
        print(f"A senha precisa ter pelo menos {SENHA_MINIMA} caracteres.")
        return 1

    # Destino resolvido e testado ANTES do banco (ver _destino_da_senha).
    prefixo = "senha-coord-sas" if sas else "senha-coord"
    destino = _destino_da_senha(f"{prefixo}-{email.split('@')[0]}.txt")

    dados = {"email": email, "nome": nome, "senha_hash": hash_senha(senha), "ativo": True}
    if sas:
        if existente:
            cliente.table(tabela).update(dados).eq("id", existente[0]["id"]).execute()
            acao = "atualizado"
        else:
            cliente.table(tabela).insert(dados).execute()
            acao = "criado"
        papel_final = "coordenação SAS"
    elif existente:
        # `papel` só entra no UPDATE quando foi PEDIDO. Mandar o default junto
        # rebaixaria o administrador a coordenador toda vez que alguém rodasse
        # o script para trocar a senha dele — silenciosamente, e o sintoma
        # apareceria só quando a pessoa clicasse em algo e levasse 403.
        if papel is not None:
            dados["papel"] = papel
        cliente.table("usuario_coordenacao").update(dados).eq("id", existente[0]["id"]).execute()
        acao = "atualizado"
        papel_final = papel or existente[0].get("papel") or "coordenador"
    else:
        # Na criação o default vale: conta nova nasce coordenador.
        dados["papel"] = papel or "coordenador"
        cliente.table("usuario_coordenacao").insert(dados).execute()
        acao = "criado"
        papel_final = dados["papel"]

    destino.write_text(f"{email}\t{senha}\n", encoding="utf-8")
    print(f"Usuário {acao}: {nome} <{email}> — papel: {papel_final}")
    print(f"Senha gravada em {destino} (chmod 600).")
    print("Entregue pelo canal do colégio e APAGUE o arquivo.")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Usuários da coordenação do SAS.")
    p.add_argument("--listar", action="store_true")
    p.add_argument("--email")
    p.add_argument("--nome")
    p.add_argument("--senha")
    # Sem default no argparse de propósito: `None` significa "não mexa no
    # papel", e é o que distingue criar (nasce coordenador) de atualizar
    # (mantém o que era). Ver o comentário em _gravar.
    p.add_argument("--papel", choices=PAPEIS, default=None,
                   help="coordenador (padrão ao criar) ou administrador")
    p.add_argument("--desativar", action="store_true")
    p.add_argument("--sas", action="store_true",
                   help="conta da coordenação SAS (usuario_coordenacao_sas, docs/47 §8.1)")
    args = p.parse_args()
    if args.sas and args.papel:
        p.error("--papel não vale com --sas: a coordenação SAS não tem papel")
    tabela = TABELA_SAS if args.sas else TABELA_ARI_DE_SA

    cliente = get_supabase()
    if args.listar:
        return _listar(cliente, tabela)
    if not args.email:
        p.error("informe --listar ou --email")
    if not args.nome and not args.desativar:
        p.error("--nome é obrigatório ao criar ou atualizar")
    return _gravar(
        cliente, args.email, args.nome or "", args.senha, args.desativar, args.papel, tabela
    )


if __name__ == "__main__":
    sys.exit(main())

"""Registro do aceite dos Termos de Uso e da Política de Privacidade do site
GPS da Mente, com o consentimento para dados sensíveis (LGPD art. 8º § 2º
e art. 11, I). Adicionado em 2026-11-06.

Tabela `aceites` no Supabase do Mentor, compartilhada com o Parceiro (coluna
`app`). O SQL para criá-la está em parceiro/aceite.py (repositório do
Parceiro) e na resposta do Claude de 2026-11-06:

    create table aceites (
        id bigint generated always as identity primary key,
        app text not null,
        usuario_id text not null,
        versao_termos text not null,
        versao_politica text not null,
        maior_e_residente boolean not null,
        consentimento_sensiveis boolean not null,
        consentimento_exterior boolean not null default false,
        lingua text,
        aceito_em timestamptz not null default now()
    );
    create index on aceites (app, usuario_id);
    alter table aceites enable row level security;

Coluna consentimento_exterior (2026-11-16, caixa separada para o envio aos
EUA, art. 33, VIII):

    alter table aceites add column consentimento_exterior boolean not null default false;

Sem Supabase configurado (dev local), o aceite vale só para a sessão.
Mudou a versão dos Termos ou da Política no site: mude VERSAO_* aqui, e todos
aceitam de novo no próximo acesso.
"""

from datetime import datetime, timezone

import requests

from config import get_supabase_config

VERSAO_TERMOS = "3"
VERSAO_POLITICA = "3"
URL_TERMOS = "https://gpsdamente.com.br/termos.html"
URL_POLITICA = "https://gpsdamente.com.br/privacidade.html"
EMAIL_CONTATO = "contato@gpsdamente.com.br"

# Contas novas pausadas (31/12/2026): o site passou a mostrar só a página de abertura, sem
# termos.html/privacidade.html no ar, enquanto a empresa (SLU) não existe. Sem essas páginas,
# quem está criando conta não consegue ler o que está aceitando — por isso a aba "Criar conta"
# fica desativada até aqui voltar a True. Quem já tem conta (aceite anterior) não é afetado.
NOVAS_CONTAS_ABERTAS = False

_TABELA = "aceites"
_APP = "mentor"


class AceiteIndisponivel(Exception):
    """Não deu para consultar ou gravar o aceite — na dúvida, o app não abre
    (sem o registro, não há como provar o consentimento)."""


def _destino() -> tuple[str, dict] | None:
    config = get_supabase_config()
    if not config:
        return None
    url, chave = config
    url = url.strip().rstrip("/").removesuffix("/rest/v1")
    return f"{url}/rest/v1/{_TABELA}", {
        "apikey": chave.strip(), "Authorization": f"Bearer {chave.strip()}", "Content-Type": "application/json"}


def ja_aceitou(usuario_id: str) -> bool:
    """O usuário já aceitou as versões em vigor? Sem Supabase, False (a sessão decide)."""
    destino = _destino()
    if destino is None:
        return False
    url, headers = destino
    try:
        resp = requests.get(url, headers=headers, timeout=10, params={
            "app": f"eq.{_APP}", "usuario_id": f"eq.{usuario_id}",
            "versao_termos": f"eq.{VERSAO_TERMOS}", "versao_politica": f"eq.{VERSAO_POLITICA}",
            "select": "id", "limit": "1"})
        resp.raise_for_status()
        return bool(resp.json())
    except requests.RequestException as e:
        raise AceiteIndisponivel from e


def registrar_aceite(usuario_id: str, lingua: str = "pt") -> bool:
    """Grava o aceite. False sem Supabase; erro levanta AceiteIndisponivel."""
    destino = _destino()
    if destino is None:
        return False
    url, headers = destino
    try:
        resp = requests.post(url, timeout=10, headers={**headers, "Prefer": "return=minimal"}, json={
            "app": _APP, "usuario_id": usuario_id,
            "versao_termos": VERSAO_TERMOS, "versao_politica": VERSAO_POLITICA,
            "maior_e_residente": True, "consentimento_sensiveis": True, "consentimento_exterior": True,
            "lingua": lingua,
            "aceito_em": datetime.now(timezone.utc).isoformat()})
        resp.raise_for_status()
        return True
    except requests.RequestException as e:
        raise AceiteIndisponivel from e

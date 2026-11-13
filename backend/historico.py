"""Histórico guardado das consultas, só com consentimento (2026-11-13).

Feedback dos testadores: poder ver consultas anteriores e continuar a partir
delas. Perguntas sobre fé, saúde e vida pessoal são dados sensíveis (LGPD
art. 11): só guardamos se a pessoa ligar "Lembrar minhas consultas", com
consentimento específico e destacado, registrado com data. Desligar apaga
tudo. Separado por app (coluna app): ligar no Mentor não liga no Parceiro.

Tabelas no Supabase Educador (SQL em supabase_tabelas.sql), com RLS ligado e
sem políticas: só a chave service_role (Secrets do app) lê e grava.

Sem Supabase configurado (dev local), nada é guardado e a opção não aparece.
Erro de rede nunca derruba a conversa: quem chama trata HistoricoIndisponivel.
"""

from datetime import datetime, timezone

import requests

from config import get_supabase_config

_APP = "mentor"
LIMITE_LISTA = 30


class HistoricoIndisponivel(Exception):
    """Não deu para ler ou gravar no Supabase."""


def disponivel() -> bool:
    return get_supabase_config() is not None


def _base() -> tuple[str, dict]:
    url, chave = get_supabase_config()
    url = url.strip().rstrip("/").removesuffix("/rest/v1")
    return f"{url}/rest/v1", {"apikey": chave.strip(), "Authorization": f"Bearer {chave.strip()}",
                              "Content-Type": "application/json"}


def _pedir(metodo: str, tabela: str, **kwargs) -> requests.Response:
    base, headers = _base()
    headers = {**headers, **kwargs.pop("headers", {})}
    try:
        resp = requests.request(metodo, f"{base}/{tabela}", headers=headers, timeout=10, **kwargs)
        resp.raise_for_status()
        return resp
    except requests.RequestException as e:
        raise HistoricoIndisponivel from e


def consentiu(usuario_id: str) -> datetime | None:
    """Data em que ligou, ou None se não ligou (ou desligou)."""
    linhas = _pedir("GET", "historico_consentimento", params={
        "app": f"eq.{_APP}", "usuario_id": f"eq.{usuario_id}", "select": "ligado,alterado_em"}).json()
    if linhas and linhas[0]["ligado"]:
        return datetime.fromisoformat(linhas[0]["alterado_em"])
    return None


def ligar(usuario_id: str) -> None:
    _pedir("POST", "historico_consentimento", headers={"Prefer": "resolution=merge-duplicates"},
           json={"app": _APP, "usuario_id": usuario_id, "ligado": True,
                 "alterado_em": datetime.now(timezone.utc).isoformat()})


def desligar_e_apagar(usuario_id: str) -> None:
    """Apaga todas as consultas guardadas e registra que desligou."""
    _pedir("DELETE", "consultas", params={"app": f"eq.{_APP}", "usuario_id": f"eq.{usuario_id}"})
    _pedir("POST", "historico_consentimento", headers={"Prefer": "resolution=merge-duplicates"},
           json={"app": _APP, "usuario_id": usuario_id, "ligado": False,
                 "alterado_em": datetime.now(timezone.utc).isoformat()})


def guardar(usuario_id: str, turno: dict) -> None:
    _pedir("POST", "consultas", json={
        "app": _APP, "usuario_id": usuario_id,
        "pergunta": turno["pergunta"], "resposta": turno["resposta"], "nivel": turno.get("nivel"),
        "dados": {k: turno.get(k) for k in ("classificacao", "chunks_usados", "relacoes_estruturais")},
    })


def listar(usuario_id: str) -> list[dict]:
    """As consultas mais recentes primeiro, no formato de um turno da conversa."""
    linhas = _pedir("GET", "consultas", params={
        "app": f"eq.{_APP}", "usuario_id": f"eq.{usuario_id}",
        "select": "id,pergunta,resposta,nivel,dados,criado_em",
        "order": "criado_em.desc", "limit": str(LIMITE_LISTA)}).json()
    return [{"id": l["id"], "pergunta": l["pergunta"], "resposta": l["resposta"],
             "nivel": l["nivel"] or 1, "criado_em": datetime.fromisoformat(l["criado_em"]),
             **(l.get("dados") or {})} for l in linhas]

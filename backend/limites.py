"""Proteção de custo para uso público do app — teto de gasto diário na chave
da OpenRouter. Antes desta camada, qualquer pessoa com o link do app
consumia a chave pessoal do usuário sem limite nenhum (cada pergunta faz 3+
chamadas: tradução, classificação, geração).

A OpenRouter devolve o custo real em dólar de cada chamada (`usage.cost` na
resposta) — o teto é rastreado com esse valor real, não estimado por token.

Migração 2026-08-12: portado do padrão já validado no Mashpia — Supabase
como backend principal (achado real, 2026-08-10: arquivo local não
sobrevive a reboot/redeploy no Streamlit Community Cloud), com fallback pro
arquivo local quando Supabase não está configurado (dev local, scripts como
medir_tokens.py).
"""

import json
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import sentry_sdk

from config import DATA_DIR, get_supabase_config

TETO_CUSTO_DIARIO_USD = 5.0

_ARQUIVO_USO = DATA_DIR / "uso_diario.json"
_TABELA_SUPABASE = "uso_diario"


class TetoDeCustoAtingido(Exception):
    """Levantada quando o gasto acumulado do dia já bateu o teto —
    interrompe ANTES de gastar mais, não depois."""


def _supabase_headers(chave: str) -> dict:
    return {"apikey": chave, "Authorization": f"Bearer {chave}", "Content-Type": "application/json"}


def _carregar_estado() -> dict:
    """Lê do Supabase quando configurado. Sem Supabase configurado (dev
    local, scripts), cai no arquivo local — mesmo comportamento de antes."""
    # Dia de Brasília, como o limite por pessoa (04/12/2026: era date.today(),
    # o relógio do servidor em UTC, e o teto zerava às 21h de Brasília).
    hoje = _hoje().isoformat()
    config_supabase = get_supabase_config()

    if config_supabase:
        url, chave = config_supabase
        resp = requests.get(
            f"{url}/rest/v1/{_TABELA_SUPABASE}",
            headers=_supabase_headers(chave),
            params={"data": f"eq.{hoje}", "select": "custo_acumulado_usd"},
            timeout=10,
        )
        resp.raise_for_status()
        linhas = resp.json()
        if linhas:
            return {"data": hoje, "custo_acumulado_usd": float(linhas[0]["custo_acumulado_usd"])}
        return {"data": hoje, "custo_acumulado_usd": 0.0}

    if _ARQUIVO_USO.exists():
        estado = json.loads(_ARQUIVO_USO.read_text(encoding="utf-8"))
        if estado.get("data") == hoje:
            try:
                estado["custo_acumulado_usd"] = float(estado.get("custo_acumulado_usd", 0.0))
            except (TypeError, ValueError):
                estado["custo_acumulado_usd"] = 0.0
            return estado
    return {"data": hoje, "custo_acumulado_usd": 0.0}


def _salvar_estado(estado: dict) -> None:
    config_supabase = get_supabase_config()

    if config_supabase:
        url, chave = config_supabase
        headers = _supabase_headers(chave)
        headers["Prefer"] = "resolution=merge-duplicates"
        resp = requests.post(
            f"{url}/rest/v1/{_TABELA_SUPABASE}",
            headers=headers,
            params={"on_conflict": "data"},
            json={
                "data": estado["data"],
                "custo_acumulado_usd": estado["custo_acumulado_usd"],
                "ultima_atualizacao": datetime.now(timezone.utc).isoformat(),
            },
            timeout=10,
        )
        resp.raise_for_status()
        return

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _ARQUIVO_USO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


def custo_hoje() -> float:
    return _carregar_estado()["custo_acumulado_usd"]


def teto_atingido() -> bool:
    return custo_hoje() >= TETO_CUSTO_DIARIO_USD


def verificar_teto() -> None:
    """Chamar ANTES de iniciar uma pergunta nova (antes de qualquer chamada
    à OpenRouter) — levanta TetoDeCustoAtingido se já bateu o teto.

    Diferente de registrar_custo() (best-effort, nunca derruba uma resposta
    já paga): aqui, se não der pra consultar o Supabase (ex.: chave
    rotacionada, instabilidade), a checagem falha FECHADA — bloqueia a
    pergunta em vez de deixar passar sem nenhum controle de custo."""
    try:
        atingido = teto_atingido()
    except requests.RequestException as e:
        sentry_sdk.capture_exception(e)
        raise TetoDeCustoAtingido(
            "Não foi possível verificar o limite de uso agora (instabilidade temporária). "
            "Tente novamente em alguns instantes."
        ) from e

    if atingido:
        raise TetoDeCustoAtingido(
            f"O limite diário de uso deste app (US$ {TETO_CUSTO_DIARIO_USD:.2f}) já foi "
            "atingido. Volte amanhã ou entre em contato com o responsável pelo projeto."
        )


def registrar_custo(usd: float) -> None:
    """Soma ao acumulado do dia — chamado depois de CADA chamada bem-sucedida
    à OpenRouter."""
    if not usd:
        return
    estado = _carregar_estado()
    estado["custo_acumulado_usd"] = estado.get("custo_acumulado_usd", 0.0) + usd
    estado["ultima_atualizacao"] = datetime.now(timezone.utc).isoformat()
    _salvar_estado(estado)


# --- Limites de perguntas por usuário, conforme o plano ---------------------
# (2026-11-06; substitui o teto de 5 por dia da tabela perguntas_por_usuario,
# 2026-08-09). Por IDENTIDADE do usuário, não por sessão: persiste entre
# sessões. O mês tem uma cota por nível de resposta, porque o custo muda com o
# nível (medido em 2026-11-06: Completo US$ 0,057, Resumido 0,032, Essência
# prática 0,025 por pergunta). O dia vira à meia-noite de Brasília.
#
# Tabela `uso` no Supabase do Mentor, compartilhada com o Parceiro (coluna
# `app`); uma linha por usuário, dia e nível. SQL para criá-la:
#
#     create table uso (
#         app text not null,
#         usuario_id text not null,
#         data date not null,
#         nivel smallint not null default 0,
#         quantidade integer not null default 0,
#         atualizado_em timestamptz not null default now(),
#         primary key (app, usuario_id, data, nivel)
#     );
#     alter table uso enable row level security;
#
# Sem Supabase configurado (dev local), conta num arquivo local, como o teto
# de custo acima.

# Decididos pelo autor para o lançamento (começar baixo, subir depois).
# "cota": perguntas por nível; "periodo": "mes" renova no dia 1º, "total" não
# renova. O teste (2026-11-08, no lugar do plano grátis mensal) é uma vez só:
# 2 perguntas em cada nível, sem limite por dia além do total.
LIMITES = {
    "assinante": {"dia": 3, "cota": {1: 10, 2: 15, 3: 25}, "periodo": "mes"},
    "teste": {"dia": 6, "cota": {1: 2, 2: 2, 3: 2}, "periodo": "total"},
    # Testadores convidados (lista `testadores` nos Secrets, 09/11): sem limite de vezes.
    # O uso continua registrado, e o teto de gasto diário continua valendo.
    "livre": {"dia": None, "cota": {1: None, 2: None, 3: None}, "periodo": "mes"},
}
FUSO_HORARIO = ZoneInfo("America/Sao_Paulo")
URL_PLANOS = "https://bussoladamente.com.br/#planos"

_APP = "mentor"
_TABELA_USO = "uso"
_ARQUIVO_USO_USUARIOS = DATA_DIR / "uso_por_usuario.json"


class LimiteIndisponivel(Exception):
    """Não foi possível consultar o uso do usuário — falha fechada, a pergunta
    não é processada (mesma política de verificar_teto())."""


class LimiteAtingido(Exception):
    """A cota acabou. `motivo`: "dia" (as do dia), "nivel" (as deste nível,
    no mês ou no teste) ou "fim" (todas as do plano, só no teste)."""

    def __init__(self, motivo: str):
        super().__init__(motivo)
        self.motivo = motivo


def _hoje() -> date:
    return datetime.now(FUSO_HORARIO).date()


def _ler_arquivo_usuarios() -> dict:
    if _ARQUIVO_USO_USUARIOS.exists():
        try:
            return json.loads(_ARQUIVO_USO_USUARIOS.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, ValueError):
            return {}
    return {}


def _linhas(usuario_id: str, periodo: str = "mes") -> list[dict]:
    """[{data, nivel, quantidade}] do mês corrente (periodo "mes") ou de sempre
    ("total"). Erro de rede propaga."""
    inicio = _hoje().replace(day=1).isoformat() if periodo == "mes" else ""
    config_supabase = get_supabase_config()
    if config_supabase:
        url, chave = config_supabase
        params = {"app": f"eq.{_APP}", "usuario_id": f"eq.{usuario_id}",
                  "select": "data,nivel,quantidade"}
        if inicio:
            params["data"] = f"gte.{inicio}"
        resp = requests.get(
            f"{url}/rest/v1/{_TABELA_USO}",
            headers=_supabase_headers(chave),
            params=params,
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()
    por_dia = _ler_arquivo_usuarios().get(usuario_id, {})
    return [{"data": d, "nivel": int(n), "quantidade": q}
            for d, niveis in por_dia.items() if d >= inicio for n, q in niveis.items()]


def contagem(usuario_id: str, plano: str) -> dict:
    """{"dia": perguntas de hoje (todos os níveis), "cota": {nível: perguntas
    do período do plano}}. Levanta LimiteIndisponivel se não der para consultar."""
    try:
        linhas = _linhas(usuario_id, LIMITES[plano]["periodo"])
    except requests.RequestException as e:
        sentry_sdk.capture_exception(e)
        raise LimiteIndisponivel from e
    hoje = _hoje().isoformat()
    cota = {1: 0, 2: 0, 3: 0}
    for l in linhas:
        cota[int(l["nivel"])] = cota.get(int(l["nivel"]), 0) + int(l["quantidade"])
    return {"dia": sum(int(l["quantidade"]) for l in linhas if l["data"] == hoje), "cota": cota}


def teste_terminou(plano: str, uso: dict) -> bool:
    """No teste, já usou todas as perguntas de todos os níveis?"""
    maximos = LIMITES[plano]
    return maximos["periodo"] == "total" and all(
        uso["cota"].get(n, 0) >= maximos["cota"][n] for n in maximos["cota"])


def verificar_limite(usuario_id: str, plano: str, nivel: int) -> dict:
    """Chamar ANTES de processar uma pergunta nova. Devolve a contagem atual;
    levanta LimiteAtingido ou LimiteIndisponivel."""
    maximos = LIMITES[plano]
    if maximos["dia"] is None:
        return {}
    uso = contagem(usuario_id, plano)
    if teste_terminou(plano, uso):
        raise LimiteAtingido("fim")
    if uso["cota"][nivel] >= maximos["cota"][nivel]:
        raise LimiteAtingido("nivel")
    if uso["dia"] >= maximos["dia"]:
        raise LimiteAtingido("dia")
    return uso


def registrar_pergunta(usuario_id: str, nivel: int) -> None:
    """Chamar depois de uma pergunta processada com sucesso — soma 1 ao dia e
    nível do usuário. Best-effort (mesma política de registrar_custo(): não
    pode derrubar uma resposta que já chegou certinha por causa de uma falha
    aqui)."""
    hoje = _hoje().isoformat()
    config_supabase = get_supabase_config()

    if config_supabase:
        url, chave = config_supabase
        try:
            atual = sum(int(l["quantidade"]) for l in _linhas(usuario_id)
                        if l["data"] == hoje and int(l["nivel"]) == nivel)
            headers = _supabase_headers(chave)
            headers["Prefer"] = "resolution=merge-duplicates"
            resp = requests.post(
                f"{url}/rest/v1/{_TABELA_USO}",
                headers=headers,
                params={"on_conflict": "app,usuario_id,data,nivel"},
                json={"app": _APP, "usuario_id": usuario_id, "data": hoje, "nivel": nivel,
                      "quantidade": atual + 1, "atualizado_em": datetime.now(timezone.utc).isoformat()},
                timeout=10,
            )
            resp.raise_for_status()
        except requests.RequestException as e:
            sentry_sdk.capture_exception(e)
            print(f"[aviso] falha ao registrar pergunta (resposta segue normalmente): {e}")
        return

    dados = _ler_arquivo_usuarios()
    dia = dados.setdefault(usuario_id, {}).setdefault(hoje, {})
    dia[str(nivel)] = int(dia.get(str(nivel), 0)) + 1
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _ARQUIVO_USO_USUARIOS.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

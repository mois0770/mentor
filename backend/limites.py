"""Registro de custo real de uso — mesmo padrão já usado no Mashpia e no
TALMUD_IA. Por ora só grava (pedido do usuário, 2026-08-06): registrar_custo
é chamado a cada resposta bem-sucedida da OpenRouter, mas nada aqui bloqueia
uso — verificar_teto()/TetoDeCustoAtingido existem prontos pra quando/se
formos ligar um teto de verdade, mas não são chamados em lugar nenhum ainda.

A OpenRouter devolve o custo real em dólar de cada chamada (`usage.cost` na
resposta) — o registro usa esse valor real, não estimado por token.
"""

import json
from datetime import date, datetime, timezone
from pathlib import Path

from config import DATA_DIR

TETO_CUSTO_DIARIO_USD = 5.0

_ARQUIVO_USO = DATA_DIR / "uso_diario.json"


class TetoDeCustoAtingido(Exception):
    """Não usada ainda (só registro por enquanto) — pronta pra quando um
    teto de verdade for ligado via verificar_teto()."""


def _carregar_estado() -> dict:
    hoje = date.today().isoformat()
    if _ARQUIVO_USO.exists():
        estado = json.loads(_ARQUIVO_USO.read_text(encoding="utf-8"))
        if estado.get("data") == hoje:
            # achado real (2026-08-07): edição manual do arquivo deixou
            # custo_acumulado_usd como string ("0.00") em vez de número,
            # quebrando o "+" em registrar_custo com TypeError. Coagir pra
            # float aqui protege contra isso sem precisar confiar que quem
            # editar o arquivo à mão sempre acerte o tipo JSON.
            try:
                estado["custo_acumulado_usd"] = float(estado.get("custo_acumulado_usd", 0.0))
            except (TypeError, ValueError):
                estado["custo_acumulado_usd"] = 0.0
            return estado
    return {"data": hoje, "custo_acumulado_usd": 0.0}


def _salvar_estado(estado: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _ARQUIVO_USO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


def custo_hoje() -> float:
    return _carregar_estado()["custo_acumulado_usd"]


def teto_atingido() -> bool:
    return custo_hoje() >= TETO_CUSTO_DIARIO_USD


def verificar_teto() -> None:
    if teto_atingido():
        raise TetoDeCustoAtingido(
            f"O limite diário de uso deste app (US$ {TETO_CUSTO_DIARIO_USD:.2f}) já foi "
            "atingido. Volte amanhã ou entre em contato com o responsável pelo projeto."
        )


def registrar_custo(usd: float) -> None:
    if not usd:
        return
    estado = _carregar_estado()
    estado["custo_acumulado_usd"] = estado.get("custo_acumulado_usd", 0.0) + usd
    estado["ultima_atualizacao"] = datetime.now(timezone.utc).isoformat()
    _salvar_estado(estado)


# --- Teto de perguntas por usuário/dia (2026-08-09) -------------------------
# Diferente de MAX_PERGUNTAS_POR_SESSAO (que vivia em st.session_state e
# resetava a cada recarregar de página — não servia como teto comercial de
# verdade, dava pra contornar só recarregando) — este teto é por IDENTIDADE
# do usuário (uma senha por assinante, ver interface/app.py) e persiste em
# disco entre sessões, resetando por data corrida, não por sessão.

MAX_PERGUNTAS_POR_USUARIO_DIA = 5

_ARQUIVO_PERGUNTAS = DATA_DIR / "perguntas_por_usuario.json"


class LimiteDiarioAtingido(Exception):
    """Levantada quando um usuário já usou suas MAX_PERGUNTAS_POR_USUARIO_DIA
    perguntas de hoje."""


def _carregar_perguntas() -> dict:
    if _ARQUIVO_PERGUNTAS.exists():
        try:
            return json.loads(_ARQUIVO_PERGUNTAS.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, ValueError):
            return {}
    return {}


def _salvar_perguntas(dados: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _ARQUIVO_PERGUNTAS.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def perguntas_hoje(usuario_id: str) -> int:
    hoje = date.today().isoformat()
    registro = _carregar_perguntas().get(usuario_id, {})
    if registro.get("data") != hoje:
        return 0
    try:
        return int(registro.get("perguntas", 0))
    except (TypeError, ValueError):
        return 0


def limite_diario_atingido(usuario_id: str) -> bool:
    return perguntas_hoje(usuario_id) >= MAX_PERGUNTAS_POR_USUARIO_DIA


def verificar_limite_diario(usuario_id: str) -> None:
    """Chamar ANTES de processar uma pergunta nova — levanta
    LimiteDiarioAtingido se o usuário já bateu o teto de hoje, pra recusar
    ANTES de gastar com a chamada à OpenRouter, não depois."""
    if limite_diario_atingido(usuario_id):
        raise LimiteDiarioAtingido(
            f"Você atingiu o limite de {MAX_PERGUNTAS_POR_USUARIO_DIA} perguntas "
            "de hoje. Volte amanhã para continuar."
        )


def registrar_pergunta(usuario_id: str) -> None:
    """Chamar depois de uma pergunta processada com sucesso — soma 1 ao
    contador de hoje do usuário (zera sozinho se o registro salvo for de um
    dia anterior)."""
    hoje = date.today().isoformat()
    dados = _carregar_perguntas()
    registro = dados.get(usuario_id, {})
    if registro.get("data") != hoje:
        registro = {"data": hoje, "perguntas": 0}
    registro["perguntas"] = int(registro.get("perguntas", 0)) + 1
    registro["ultima_pergunta"] = datetime.now(timezone.utc).isoformat()
    dados[usuario_id] = registro
    _salvar_perguntas(dados)

"""Chamada de LLM com retry em cima de truncamento por reasoning tokens —
achado real (2026-08-05): `_traduzir_para_ingles`, `etapa_b` e
`gerar_resposta` chamavam post_com_retry direto e faziam
`.strip()` no content sem checar se ele veio None. O modelo às vezes gasta
todo o max_tokens em reasoning antes de gerar conteúdo visível
(finish_reason="length", content=None) — quando isso acontece, o `.strip()`
quebra com AttributeError sem nenhuma mensagem amigável. Medido: no teste do
prompt de crise (C9, ver conversa), isso aconteceu em 2 de 3 tentativas —
ou seja, o app pode ficar sem resposta nenhuma justo na consulta mais
sensível, sem fallback.

Reforçado em 2026-08-09, comparando com o padrão mais maduro do projeto
irmão Mashpia: `resp.json()["choices"][0]` também pode falhar (resposta
sem "choices", JSON malformado) — antes isso vazava como KeyError/
IndexError cru, sem entrar no retry. Agora qualquer falha de parsing conta
como tentativa (mesmo espírito de _detectar_idioma no Mashpia, que já
tratava KeyError/IndexError). Mensagem de erro final também ficou mais
específica, citando quantas tentativas foram feitas."""

import json

from backend.openrouter_client import post_com_retry, ErroOpenRouter

TENTATIVAS = 3


def _extrair_escolha(resp) -> dict:
    return resp.json()["choices"][0]


def chamar_llm(mensagens: list[dict], max_tokens: int, temperature: float, model: str, timeout: int = 60) -> str:
    ultimo_erro = "motivo desconhecido"
    for tentativa in range(1, TENTATIVAS + 1):
        resp = post_com_retry(
            "/chat/completions",
            {"model": model, "messages": mensagens, "max_tokens": max_tokens, "temperature": temperature},
            timeout=timeout,
        )
        try:
            escolha = _extrair_escolha(resp)
            conteudo = (escolha["message"]["content"] or "").strip()
        except (ValueError, KeyError, IndexError) as e:
            ultimo_erro = f"resposta malformada ({e})"
            continue
        if conteudo and escolha.get("finish_reason") != "length":
            return conteudo
        ultimo_erro = f"resposta vazia/truncada (finish_reason={escolha.get('finish_reason')})"
    raise ErroOpenRouter(
        f"Não consegui gerar uma resposta agora — o modelo não respondeu de forma "
        f"utilizável após {TENTATIVAS} tentativas ({ultimo_erro}). Tente novamente."
    )


def chamar_llm_json(prompt: str, model: str, max_tokens: int = 2000) -> dict:
    ultimo_erro = "motivo desconhecido"
    for tentativa in range(1, TENTATIVAS + 1):
        resp = post_com_retry(
            "/chat/completions",
            {"model": model, "messages": [{"role": "user", "content": prompt}],
             "temperature": 0, "max_tokens": max_tokens},
            timeout=60,
        )
        try:
            escolha = _extrair_escolha(resp)
            conteudo = (escolha["message"]["content"] or "").strip()
        except (ValueError, KeyError, IndexError) as e:
            ultimo_erro = f"resposta malformada ({e})"
            continue
        if not conteudo:
            ultimo_erro = f"resposta vazia (finish_reason={escolha.get('finish_reason')})"
            continue
        if escolha.get("finish_reason") == "length":
            ultimo_erro = "resposta truncada (provável estouro de reasoning tokens)"
            continue
        limpo = conteudo.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            return json.loads(limpo)
        except json.JSONDecodeError:
            ultimo_erro = f"JSON inválido: {limpo[:200]}"
            continue
    raise ErroOpenRouter(
        f"Não consegui processar sua pergunta agora — o modelo não respondeu de forma "
        f"utilizável após {TENTATIVAS} tentativas ({ultimo_erro}). Tente novamente."
    )

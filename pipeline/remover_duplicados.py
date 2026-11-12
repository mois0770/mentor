"""Filtro de trechos repetidos e de trechos em iídiche/hebraico (2026-11-12).

Por quê: um testador notou trechos repetidos nas respostas. O maamar "the
purpose of the soul's descent" entrou duas vezes (série 01–12 em inglês e
13–26 bilíngue inglês-iídiche), Self-Esteem.odt entrou com dois nomes, e
havia repetições dentro de um mesmo documento. Cada repetição ocupa um lugar
na busca e deixa a resposta com menos fontes diferentes.

Regras, na ordem do corpus (o primeiro que aparece fica):
1. Documento bilíngue com iídiche (nome com "bilíngue" ou "iídiche") e trecho
   com muita escrita hebraica (>= LIMIAR_HEBRAICO das letras): os pedaços em
   escrita hebraica são tirados e fica só o resto (decisão do autor: tirar o
   iídiche). Nos outros documentos nada é tirado: citações em hebraico
   (ex.: um versículo) e termos soltos (ex.: אני / אין) ficam como estão.
2. Sobrou pouco texto (< MIN_PALAVRAS palavras): o trecho sai (ex.: linha de
   tracinhos, trecho só em iídiche).
3. O trecho repete o que já entrou (>= LIMIAR_REPETICAO das sequências de 5
   palavras já vistas): sai.

Uso: `python pipeline/remover_duplicados.py` filtra corpus_confirmado.json no
lugar e mostra o que saiu; gerar_corpus.py também aplica o filtro.
"""

import json
import re
import sys
from pathlib import Path

LIMIAR_HEBRAICO = 0.15
LIMIAR_REPETICAO = 0.8
MIN_PALAVRAS = 8

_HEBRAICO = re.compile(r"[֐-׿יִ-ﭏ]")
# Um pedaço em escrita hebraica: palavras hebraicas com a pontuação e os
# números de nota entre elas (ex.: 'ב) דאָרט ... גו׳ ויפרך גו'"104').
_PEDACO_HEBRAICO = re.compile(r"[֐-׿יִ-ﭏ][֐-׿יִ-ﭏ\s\d\"'׳״.,;:()\-–—!?\[\]…]*")


def _letras(texto: str) -> int:
    return sum(ch.isalpha() for ch in texto)


def proporcao_hebraica(texto: str) -> float:
    return len(_HEBRAICO.findall(texto)) / max(1, _letras(texto))


def tirar_hebraico(texto: str) -> str:
    sem = _PEDACO_HEBRAICO.sub(" ", texto)
    sem = re.sub(r"[ \t]+", " ", sem)
    sem = re.sub(r"\s*\n\s*", "\n", sem)
    # Letra solta de enumeração em iídiche que ficou sem texto: "ב)" já saiu; "a)" fica.
    return sem.strip()


def _palavras(texto: str) -> list[str]:
    return re.findall(r"\w+", texto.lower())


def _sequencias(palavras: list[str], n: int = 5) -> set[tuple]:
    if len(palavras) < n:
        return {tuple(palavras)} if palavras else set()
    return {tuple(palavras[i:i + n]) for i in range(len(palavras) - n + 1)}


def _bilingue(documento: str) -> bool:
    nome = documento.lower()
    return "bilíngue" in nome or "iídiche" in nome


def filtrar(chunks: list[dict]) -> tuple[list[dict], list[dict]]:
    """Devolve (mantidos, removidos). Cada removido leva "motivo"."""
    mantidos, removidos, vistas = [], [], set()
    for c in chunks:
        texto = c["texto"]
        if _bilingue(c["documento"]) and proporcao_hebraica(texto) >= LIMIAR_HEBRAICO:
            texto = tirar_hebraico(texto)
        palavras = _palavras(texto)
        if len(palavras) < MIN_PALAVRAS:
            removidos.append({**c, "motivo": "pouco texto (iídiche ou separador)"})
            continue
        seq = _sequencias(palavras)
        repetidas = len(seq & vistas) / len(seq)
        if repetidas >= LIMIAR_REPETICAO:
            removidos.append({**c, "motivo": f"repete trecho anterior ({repetidas:.0%})"})
            continue
        vistas |= seq
        mantidos.append({**c, "texto": texto} if texto != c["texto"] else c)
    return mantidos, removidos


if __name__ == "__main__":
    caminho = Path(__file__).resolve().parent / "corpus_confirmado.json"
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    mantidos, removidos = filtrar(dados["chunks"])
    if "--gravar" in sys.argv:
        dados["chunks"] = mantidos
        caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(dados['chunks']) if '--gravar' in sys.argv else len(mantidos)} mantidos, {len(removidos)} removidos"
          + ("" if "--gravar" in sys.argv else " (simulação; use --gravar)"))
    from collections import Counter
    for (doc, motivo), n in sorted(Counter((r["documento"], r["motivo"].split(" (")[0]) for r in removidos).items()):
        print(f"  {n:3d}  {motivo:28s} {doc}")

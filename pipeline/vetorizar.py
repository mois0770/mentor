"""Gera embeddings (OpenRouter) para os chunks de corpus_confirmado.json e
grava o índice vetorial num arquivo do próprio app, pipeline/vetores.npz
(commitado). A busca é feita na memória: com 1532 chunks, comparar a pergunta
com todos leva milésimos de segundo.

2026-11-09: antes, o índice ficava no Qdrant Cloud (e, sem ele, num ChromaDB
local, que não sobrevive a reboot no Streamlit Cloud). A chave do Qdrant
parou de valer sem aviso, e o próximo Reboot teria derrubado o Mentor; com o
arquivo, o app não depende de nenhum serviço de fora para buscar.

Depois de mudar o corpus, rodar `python pipeline/vetorizar.py` e commitar o
vetores.npz. Se o arquivo não bater com o corpus, contagem_atual() devolve 0
e o app refaz os vetores na memória ao subir (lento e com custo; é só uma
rede de segurança).
"""

import hashlib
import json
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import EMBEDDING_MODEL
from backend.openrouter_client import post_com_retry
from grafo.schema import CONCEITOS_ESTRUTURAIS

CORPUS_JSON = Path(__file__).resolve().parent / "corpus_confirmado.json"
VETORES_NPZ = Path(__file__).resolve().parent / "vetores.npz"
TAMANHO_LOTE = 50


def embed_lote(textos: list[str]) -> list[list[float]]:
    resp = post_com_retry(
        "/embeddings",
        {"model": EMBEDDING_MODEL, "input": textos},
        timeout=60,
    )
    dados = resp.json()["data"]
    return [item["embedding"] for item in dados]


def _lista_para_str(valor) -> str:
    return ",".join(valor) if valor else ""


def _pesos_conceitos(conceitos_estruturais) -> dict[str, int]:
    """Achata a lista [{conceito, peso, justificativa}, ...] em campos
    escalares "peso_<id>" — um campo por conceito conhecido em
    CONCEITOS_ESTRUTURAIS, 0 se o chunk não tem pontuação para ele."""
    por_nome = {c["conceito"]: c["peso"] for c in (conceitos_estruturais or [])}
    return {
        f"peso_{c['id']}": por_nome.get(c["nome"], 0)
        for c in CONCEITOS_ESTRUTURAIS
    }


def _metadados_chunk(c: dict) -> dict:
    return {
        "documento": c["documento"],
        "pasta": c["pasta"],
        "autoria": c["autoria"] or "",
        "temas": _lista_para_str(c["temas"]),
        "sefirot_define": _lista_para_str(c["sefirot_define"]),
        "sefirot_expressa": _lista_para_str(c["sefirot_expressa"]),
        "entidades": _lista_para_str(c["entidades"]),
        "posicao": c["posicao"],
        **_pesos_conceitos(c.get("conceitos_estruturais")),
    }


# --- Índice em arquivo ---------------------------------------------------

def _assinatura(chunks: list[dict]) -> str:
    """Muda quando muda o id ou o texto de qualquer chunk (ou a ordem)."""
    h = hashlib.sha256()
    for c in chunks:
        h.update(c["id"].encode() + b"\0" + c["texto"].encode() + b"\0")
    return h.hexdigest()


def _chunks() -> list[dict]:
    return json.loads(CORPUS_JSON.read_text(encoding="utf-8"))["chunks"]


def _normalizar(matriz: np.ndarray) -> np.ndarray:
    return matriz / np.linalg.norm(matriz, axis=1, keepdims=True)


def _vetorizar(chunks: list[dict]) -> np.ndarray:
    vetores = []
    total = len(chunks)
    for inicio in range(0, total, TAMANHO_LOTE):
        vetores.extend(embed_lote([c["texto"] for c in chunks[inicio:inicio + TAMANHO_LOTE]]))
        print(f"  {min(inicio + TAMANHO_LOTE, total)}/{total} chunks vetorizados")
        time.sleep(0.2)
    return _normalizar(np.asarray(vetores, dtype=np.float32))


@lru_cache(maxsize=1)
def _indice() -> tuple[list[dict], np.ndarray]:
    """(itens, vetores normalizados em float32), na ordem do corpus. Cada item
    tem o mesmo formato que a busca devolvia com o Qdrant."""
    chunks = _chunks()
    dados = np.load(VETORES_NPZ)
    if str(dados["assinatura"]) != _assinatura(chunks):
        raise ValueError("vetores.npz não corresponde ao corpus_confirmado.json")
    itens = [{"id_original": c["id"], "texto": c["texto"], **_metadados_chunk(c)} for c in chunks]
    return itens, dados["vetores"].astype(np.float32)


def popular_indice() -> None:
    """Vetoriza o corpus inteiro e grava vetores.npz (float16: ~9 MB)."""
    chunks = _chunks()
    vetores = _vetorizar(chunks)
    np.savez(VETORES_NPZ, vetores=vetores.astype(np.float16), assinatura=np.array(_assinatura(chunks)))
    _indice.cache_clear()
    print(f"Concluído: {len(chunks)} chunks em {VETORES_NPZ.name}")


def contagem_atual() -> int:
    """Número de chunks no índice; 0 se o arquivo falta ou não bate com o corpus."""
    try:
        return len(_indice()[0])
    except (OSError, KeyError, ValueError):
        return 0


def todas_metadatas() -> list[dict]:
    """Usado por backend/adam_kadmon.py (_taxa_base_tema)."""
    return list(_indice()[0])


def buscar_por_embeddings(embeddings: list[list[float]], n: int) -> list[list[dict]]:
    """Busca de similaridade — para CADA embedding de consulta, devolve uma
    lista de até n resultados {"id", "texto", "distancia", "meta"}, MENOR
    distância = mais parecido (distância de cosseno, 1 - similaridade, a
    mesma convenção de quando o índice era o Qdrant)."""
    itens, vetores = _indice()
    consultas = _normalizar(np.asarray(embeddings, dtype=np.float32))
    resultados = []
    for similaridades in consultas @ vetores.T:
        melhores = np.argsort(-similaridades)[:n]
        resultados.append([
            {
                "id": itens[i]["id_original"],
                "texto": itens[i]["texto"],
                "distancia": float(1 - similaridades[i]),
                "meta": itens[i],
            }
            for i in melhores
        ])
    return resultados


if __name__ == "__main__":
    popular_indice()

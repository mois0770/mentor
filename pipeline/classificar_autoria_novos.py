"""Classificação de autoria por CHUNK (não por documento inteiro) para lotes
novos em Novos/N/ — complementa metadados_confirmados.py, que tagueia
autoria por documento inteiro (simplificação deliberada e documentada, mas
que não serve bem aqui: cada um dos 25 itens de Novos/11/ mistura, no mesmo
arquivo curto, uma citação/paráfrase de fonte clássica nomeada [Tanya,
Talmud, Rambam, Pirkei Avot] com uma "Aplicação prática" que é claramente
escrita original — as duas coisas não podem levar a mesma tag).

Mesmo padrão "IA sugere, curador confirma" já usado no projeto — a
classificação aqui é sempre sugestão, revisão humana antes de qualquer
gravação definitiva em metadados_confirmados.py."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import LLM_MODEL
from backend.llm import chamar_llm_json
from pipeline.ingestao import ChunkBruto, processar_pasta

AUTORIAS = ("autor_projeto", "traducao_propria", "fonte_externa")
TAMANHO_LOTE = 10

PROMPT = """Você está classificando trechos curtos de textos sobre a \
Filosofia Chabad, escritos pelo autor do projeto. Cada texto costuma ter \
duas partes: (1) uma citação ou paráfrase de uma fonte clássica nomeada \
(Tanya, Talmud, Rambam, Pirkei Avot, Igueret HaKodesh etc.) e (2) uma \
"Aplicação prática" — um cenário/exemplo moderno, escrito do zero pelo \
autor, sem relação direta com o texto da fonte clássica.

Para cada trecho numerado, classifique "autoria" como:
- "autor_projeto": texto originado do próprio autor — inclui toda \
"Aplicação prática" (são sempre cenários originais) e qualquer comentário \
livre sem citação de fonte nomeada.
- "traducao_propria": paráfrase ou tradução do autor de uma ideia de fonte \
clássica nomeada, quando NÃO há aspas literais marcando uma citação exata \
— é a "explicação com minhas palavras" de um conceito da fonte.
- "fonte_externa": contém uma citação ENTRE ASPAS atribuída a uma fonte \
nomeada (ex.: "A ira é uma qualidade extremamente má..." — Rambam) — \
reprodução mais literal do texto de origem, não paráfrase livre.

Trechos:
{trechos_numerados}

Responda em JSON, uma lista com um objeto por trecho, na mesma ordem, sem \
nenhum texto fora do JSON:
[{{"indice": 0, "autoria": "...", "fonte_citada": "nome da fonte clássica, só se autoria=fonte_externa ou traducao_propria; senão null", "justificativa": "uma frase curta"}}, ...]
"""


def classificar_lote(chunks: list[ChunkBruto]) -> list[dict]:
    trechos_numerados = "\n\n".join(f"[{i}] {c.texto}" for i, c in enumerate(chunks))
    prompt = PROMPT.format(trechos_numerados=trechos_numerados)
    resultados = chamar_llm_json(prompt, model=LLM_MODEL, max_tokens=2500)
    if len(resultados) != len(chunks):
        raise ValueError(f"LLM devolveu {len(resultados)} classificações para {len(chunks)} chunks.")
    return resultados


def classificar_pasta(pasta: Path) -> list[dict]:
    chunks = processar_pasta(pasta)
    classificados = []
    for inicio in range(0, len(chunks), TAMANHO_LOTE):
        lote = chunks[inicio: inicio + TAMANHO_LOTE]
        resultados = classificar_lote(lote)
        for chunk, resultado in zip(lote, resultados):
            autoria = resultado.get("autoria")
            if autoria not in AUTORIAS:
                raise ValueError(f"autoria inválida do LLM: {autoria!r} (chunk {chunk.id})")
            classificados.append({
                "id": chunk.id, "documento_origem": chunk.documento_origem,
                "posicao": chunk.posicao, "texto": chunk.texto,
                "autoria": autoria, "fonte_citada": resultado.get("fonte_citada"),
                "justificativa": resultado.get("justificativa", ""),
            })
    return classificados


def gerar_revisao_md(classificados: list[dict]) -> str:
    linhas = ["# Novos/11 — classificação de autoria por chunk (revisão pendente)\n"]
    linhas.append("Marque cada um: **confirmado** / **corrigir para <valor>**.\n")
    n_por_tipo = {t: sum(1 for c in classificados if c["autoria"] == t) for t in AUTORIAS}
    linhas.append(f"Total: {len(classificados)} chunks — " + ", ".join(f"{v} {k}" for k, v in n_por_tipo.items()) + "\n")
    linhas.append("---\n")
    doc_atual = None
    for c in classificados:
        if c["documento_origem"] != doc_atual:
            doc_atual = c["documento_origem"]
            linhas.append(f"\n## {doc_atual}\n")
        linhas.append(f"**[{c['posicao']}]** `{c['id']}`")
        linhas.append(f"  **autoria:** {c['autoria']}" + (f"  **fonte:** {c['fonte_citada']}" if c['fonte_citada'] else ""))
        linhas.append(f"  *{c['justificativa']}*")
        linhas.append(f"\n> {c['texto']}\n")
        linhas.append("---")
    return "\n".join(linhas)


if __name__ == "__main__":
    pasta = Path("/home/m/GraphRAG/CHAT_NIVEL_2/Novos/11")
    classificados = classificar_pasta(pasta)

    saida_json = Path(__file__).parent / "novos_11_classificado.json"
    saida_json.write_text(json.dumps(classificados, ensure_ascii=False, indent=2), encoding="utf-8")

    saida_md = Path(__file__).parent / "novos_11_revisao.md"
    saida_md.write_text(gerar_revisao_md(classificados), encoding="utf-8")

    print(f"{len(classificados)} chunks classificados.")
    print(f"JSON: {saida_json}")
    print(f"Revisão: {saida_md}")

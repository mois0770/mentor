"""Roda pipeline.sugerir_tags::sugerir_tags_arquivo (já testado, usado antes
em Divididos/) nos 25 arquivos de Novos/11/ — sem tocar no script original,
que fica dedicado a Divididos/. Autoria NÃO vem daqui: já foi classificada
por chunk em pipeline/classificar_autoria_novos.py (novos_11_classificado.json)
e é combinada aqui só pra montar o relatório de revisão completo."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pipeline.sugerir_tags as sugerir_tags_mod
from pipeline.sugerir_tags import sugerir_tags_arquivo

PASTA = Path("/home/m/GraphRAG/CHAT_NIVEL_2/Novos/11")
# sugerir_tags_arquivo calcula caminho.relative_to(PASTA_DIVIDIDOS) pra
# montar o campo "arquivo" — como estamos rodando fora de Divididos/,
# apontamos temporariamente pro pai da nossa pasta (Novos/), só durante
# este script, sem alterar o arquivo original.
sugerir_tags_mod.PASTA_DIVIDIDOS = PASTA.parent
RELATORIO = Path(__file__).parent / "sugestao_tags_novos_11.json"

arquivos = sorted(p for p in PASTA.glob("*.txt") if not p.name.startswith("00_"))
print(f"{len(arquivos)} arquivos em {PASTA}")

resultados = []
for i, caminho in enumerate(arquivos, 1):
    print(f"[{i}/{len(arquivos)}] {caminho.name}...")
    resultado = sugerir_tags_arquivo(caminho)
    resultado["arquivo"] = caminho.name
    resultados.append(resultado)
    if "erro" in resultado:
        print(f"  -> ERRO: {resultado['erro']}")
    else:
        print(f"  -> temas={resultado['temas']}, sefirot_define={resultado['sefirot_define']}, sefirot_expressa={resultado['sefirot_expressa']}")

RELATORIO.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
erros = [r for r in resultados if "erro" in r]
print(f"\n{len(resultados)} processados, {len(erros)} com erro.")
print(f"Relatório: {RELATORIO}")

"""Reclassifica só os 15 documentos de Novos/11/ que saíram sem nenhuma
Sefirah na primeira passada (sugerir_tags_novos11.py) — adiciona uma nota
de calibração ao prompt já existente (sem alterar pipeline/sugerir_tags.py,
que continua servindo Divididos/ sem essa nota), corrigindo uma
inconsistência real: o classificador já usa Da'at/Gevurah pra conteúdo de
"mente refreando sentimento" em outros itens do mesmo lote (06, 07, 09, 11,
13, 19, 21), mas não conectou de forma consistente nesses 15."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pipeline.sugerir_tags as sugerir_tags_mod
from pipeline.sugerir_tags import sugerir_tags_arquivo

PASTA = Path("/home/m/GraphRAG/CHAT_NIVEL_2/Novos/11")
sugerir_tags_mod.PASTA_DIVIDIDOS = PASTA.parent

NOTA_CALIBRACAO = """

NOTA DE CALIBRAÇÃO PARA ESTE LOTE: textos que descrevem a mente pausando, \
refreando ou redirecionando conscientemente um impulso ou sentimento (raiva, \
desânimo, tristeza, desejo, pânico, procrastinação) são candidatos REAIS a \
sefirot_expressa=Daat (a mente como interface/governança sobre o sentimento) \
e/ou sefirot_expressa=Gevurah (a força de conter/restringir) — mesmo que o \
texto não cite "Da'at" ou "Gevurah" pelo nome, se o MECANISMO descrito for \
genuinamente esse. Não force uma Sefirah se o conteúdo não descrever esse \
mecanismo de fato (ex.: um texto só sobre autoimagem/ego, sem controle de \
impulso envolvido, pode legitimamente ficar sem Sefirah)."""

sugerir_tags_mod.PROMPT = sugerir_tags_mod.PROMPT.replace(
    "Tarefa — classifique este trecho:",
    NOTA_CALIBRACAO.strip() + "\n\nTarefa — classifique este trecho:",
)

ARQUIVOS = [
    "01_Pausa_Antes_de_Agir_Tanya_Cap12.txt", "02_Cumprir_Sem_Inspiracao_Tanya_Cap17.txt",
    "03_Amargura_Construtiva_vs_Tristeza_Tanya_Cap31.txt", "04_Amor_ao_Proximo_Alem_do_Ego_Tanya_Cap32.txt",
    "05_Fe_em_Dificuldades_Igueret_HaKodesh_11.txt", "08_Incitar_a_Inclinacao_Boa_Talmud_Berachot.txt",
    "10_Sequencia_Pratica_Moach_Shalit_Al_HaLev.txt", "12_Acao_Antes_da_Motivacao_Masseh_Hu_HaIkar.txt",
    "14_Gratificacao_Instantanea_vs_Proposito_Longo_Prazo.txt", "15_Tristeza_Paralisante_vs_Alegria_Expansiva.txt",
    "18_Ressentimento_como_Veneno_Perdao.txt", "22_Decisoes_Sob_Panico_ou_Euforia.txt",
    "23_Corpo_como_Ferramenta_da_Alma_Habitos.txt", "24_Ego_Entre_Vaidade_e_Humilhacao.txt",
    "25_Manha_a_Mente_Programa_o_Coracao.txt",
]

resultados = []
for i, nome in enumerate(ARQUIVOS, 1):
    caminho = PASTA / nome
    print(f"[{i}/{len(ARQUIVOS)}] {nome}...")
    resultado = sugerir_tags_arquivo(caminho)
    resultado["arquivo"] = nome
    resultados.append(resultado)
    if "erro" in resultado:
        print(f"  -> ERRO: {resultado['erro']}")
    else:
        print(f"  -> sefirot_define={resultado['sefirot_define']}, sefirot_expressa={resultado['sefirot_expressa']}")

saida = Path(__file__).parent / "reclassificacao_15_sem_sefirah.json"
saida.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
ainda_sem = [r["arquivo"] for r in resultados if not r.get("sefirot_define") and not r.get("sefirot_expressa")]
print(f"\n{len(resultados)} reprocessados. Ainda sem nenhuma Sefirah: {len(ainda_sem)}")
for a in ainda_sem:
    print(f"  - {a}")
print(f"\nSalvo em {saida}")

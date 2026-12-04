"""Geração de resposta final — o módulo que efetivamente conversa com o
usuário. Para uma pergunta, em ordem:

1. Classifica (adam_kadmon.classificar_com_vizinhos) e recupera os chunks
   EXPRESSA/DEFINE relevantes às Sefirot/Entidades identificadas.
2. Expande por grafo (grafo.schema.expandir_por_grafo): SINTETIZA/CANALIZA/
   GOVERNA viram travessia real no NetworkX a partir das Sefirot ativadas,
   não inferência implícita do LLM a partir do texto dos chunks.
3. Monta o contexto: além do texto dos chunks, cada um ganha uma nota
   inline quando tem peso alto (>= PESO_MINIMO_DESTAQUE) num dos
   CONCEITOS_ESTRUTURAIS (Dirá BeTachtonim etc.) — mesmo princípio do
   grafo, sinalizar explicitamente em vez de depender de síntese implícita.
4. Gera com o prompt fixo (00_Prompt_Sistema_Fixo.txt) como system message,
   ajustado pelo nível de resposta escolhido (NIVEIS: extensão/estrutura
   variam, as regras de conteúdo do prompt fixo nunca).
5. Chama a OpenRouter via openrouter_client.post_com_retry (retry com
   backoff em timeout/desconexão/429/5xx). `gerar_resposta_stream` trata
   separadamente uma queda NO MEIO do streaming (depois que a resposta já
   começou a chegar) — não é caso de retry, gera uma nota de interrupção.

Calibrado com checklist do prompt fixo + verificação de fidelidade de
citação — ver 00_Estado_Atual.txt seção 4.8 para o histórico de calibração.
"""

import json
import sys
from pathlib import Path

import requests
import sentry_sdk

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config import LLM_MODEL, LLM_MODEL_RESPOSTA
from backend.adam_kadmon import _dividir, classificar_com_vizinhos
from backend.limites import registrar_custo, verificar_teto
from backend.llm import chamar_llm
from backend.openrouter_client import ErroOpenRouter, post_com_retry
from grafo.schema import CONCEITOS_ESTRUTURAIS, expandir_por_grafo

PROMPT_FIXO_PATH = Path(__file__).resolve().parent.parent / "00_Prompt_Sistema_Fixo.txt"
N_CHUNKS_CONTEXTO = 8
# Quantos dos vizinhos mais próximos entram sempre, mesmo sem Sefirah marcada.
N_PROXIMOS_SEMPRE = 4
# Sem Sefirah/Entidade (protocolo de lacuna): só entram vizinhos até esta distância de
# cosseno (calibrado em 2026-11-15; ver _chunks_sem_sefirah).
DISTANCIA_MAX_SEM_SEFIRAH = 0.60  # 0.55 com o text-embedding-3-large; o voyage-4-large mede ~0,05 a mais

# A partir deste peso (escala 0-5, ver grafo.schema.CONCEITOS_ESTRUTURAIS) um
# chunk é considerado central o suficiente pra sinalizar explicitamente ao
# LLM — mesmo motivo das relações do grafo: não depender de síntese implícita
# do modelo pra reconhecer um conceito que o corpus expressa sem nomear
# (achado "Dirá BeTachtonim": 0 ocorrências literais, 25 chunks do conceito).
PESO_MINIMO_DESTAQUE = 4

NIVEL_PADRAO = 1

# Cada nível só ajusta EXTENSÃO/ESTRUTURA (via instrução anexada ao prompt
# fixo) e o teto de max_tokens (também ajuda velocidade/custo nos níveis mais
# curtos) — nunca as regras de conteúdo do prompt fixo, que continuam valendo
# integralmente em qualquer nível (fonte, vocabulário, terminologia,
# protocolo de lacuna).
NIVEIS = {
    1: {
        "nome": "Completo",
        # 3000 -> 6000 (2026-08-05): medido que 3000 ainda truncava 2 de 3
        # vezes num prompt de crise (reasoning tokens consumindo o orçamento
        # antes do texto visível) — ver backend/llm.py.
        "max_tokens": 6000,
        "instrucao": None,  # comportamento padrão já calibrado, sem instrução extra
    },
    2: {
        "nome": "Resumido",
        "max_tokens": 3000,  # 1200 -> 3000 (2026-08-05), mesmo motivo do nível 1
        "instrucao": (
            "NÍVEL DE RESPOSTA SOLICITADO PARA ESTA CONSULTA: Resumido.\n"
            "Isto sobrepõe SÓ a extensão/estrutura das instruções acima — as regras de "
            "conteúdo (fonte exclusiva nos trechos fornecidos, vocabulário, terminologia "
            "fixada, protocolo de lacuna) continuam valendo integralmente.\n"
            "Mantenha a travessia (abertura conforme o tipo de pergunta -> corpo pelas Sefirot "
            "ativadas, seguindo Alma->Pensamento->Mente->Sentimento->Ação -> fechamento com um "
            "passo concreto ou uma pergunta), mas compacte cada etapa a 1-2 frases, não parágrafos "
            "longos. Sem subtítulos. Ao comprimir, prefira manter frases-chave exatas do "
            "corpus (citações diretas, nomes de conceitos) em vez de parafraseá-las totalmente "
            "— a compressão deve cortar elaboração e exemplos, não a terminologia central. "
            "Alvo: um texto corrido, bem mais curto que o padrão, mas ainda reconhecível como "
            "a mesma travessia estruturada."
        ),
    },
    3: {
        "nome": "Essência prática",
        "max_tokens": 1500,  # 600 -> 1500 (2026-08-05), mesmo motivo do nível 1
        "instrucao": (
            "NÍVEL DE RESPOSTA SOLICITADO PARA ESTA CONSULTA: Essência prática.\n"
            "Isto sobrepõe SÓ a extensão/estrutura das instruções acima — as regras de "
            "conteúdo (fonte exclusiva nos trechos fornecidos, vocabulário, terminologia "
            "fixada, protocolo de lacuna) continuam valendo integralmente.\n"
            "Vá direto à resposta prática em 2-4 frases corridas: sem abrir necessariamente "
            "pela Fonte, sem percorrer cada etapa da cadeia estrutural, sem subtítulos. "
            "Dirá BeTachtonim só se couber naturalmente (é opcional, decisão do autor em "
            "2026-11-13). Ainda assim a resposta "
            "precisa refletir fielmente o que os trechos fornecidos ensinam — comprimida ao "
            "essencial, nunca genérica ou vaga. Ao comprimir, prefira manter frases-chave "
            "exatas do corpus (citações diretas, nomes de conceitos) em vez de parafraseá-las "
            "totalmente. Se a pergunta cair em protocolo de lacuna, reconheça isso numa frase só."
        ),
    },
}


# Língua da resposta (2026-11-06): o prompt fixo e os trechos estão em
# português/inglês; a resposta sai na língua em que a pergunta foi escrita.
# A língua da tela só desempata (pergunta curta ou ambígua).
NOMES_LINGUA = {"pt": "português", "en": "inglês", "es": "espanhol"}
LINGUA_DA_RESPOSTA = (
    "LÍNGUA DA RESPOSTA: responda na língua em que a pergunta foi escrita (a tela do usuário está "
    "em {tela}; use-a só se a língua da pergunta não for clara). Os trechos de fonte e estas "
    "instruções estão em português ou inglês: traduza o que usar deles, sem dizer que traduziu; "
    "isso vale também para as frases-chave e citações diretas dos trechos (a regra de mantê-las "
    "exatas vale para o conteúdo, não para a língua). "
    "A terminologia fixada (Sefirot, Daat, Dirá BeTachtonim, Guf, Neshama etc.) continua igual, "
    "com a glosa entre parênteses na língua da resposta. Use as grafias respeitosas usuais em "
    "cada língua: em português, D'us; em inglês, G-d, the Rebbe, Chassidut, Chabad; em espanhol, "
    "Di-s, el Rebe, Jasidut, Jabad."
)
# Repetido no fim da mensagem do usuário, nomeando a língua da tela: só com
# "a língua da pergunta" no prompt de sistema (longo e em português), o
# modelo respondia em português a perguntas em inglês (teste de 2026-11-06).
LEMBRETE_LINGUA = (
    "[Lembrete: escreva a resposta inteira em {tela}, inclusive as citações dos trechos, "
    "traduzidas. Só se a Pergunta acima estiver claramente escrita em outra língua, responda "
    "na língua da Pergunta.]"
)
# Memória da conversa (2026-11-13, feedback dos testadores): as últimas trocas
# da sessão vão junto com a pergunta nova. Nada é guardado depois que a página
# fecha (isso é o histórico com consentimento, outra etapa).
N_TURNOS_MEMORIA = 3
MAX_CARACTERES_RESPOSTA_MEMORIA = 2500
MEMORIA_INSTRUCAO = (
    "CONVERSA EM ANDAMENTO: as mensagens anteriores desta conversa vêm antes da pergunta atual. "
    "Trate a pergunta atual como continuação: use o que já foi dito para entender a que ela se "
    "refere, não repita explicações que você já deu (no máximo, retome em uma frase) e não "
    "reabra a resposta como se fosse a primeira. Os trechos de fonte da mensagem atual continuam "
    "sendo a base do conteúdo; o que foi dito antes serve de contexto, não de fonte nova. Se a "
    "pergunta atual mudar de assunto, responda ao assunto novo normalmente."
)
REESCREVER_PERGUNTA = (
    "Abaixo está o começo de uma conversa entre uma pessoa e um mentor, e a nova mensagem da "
    "pessoa. Reescreva a nova mensagem como uma pergunta completa, que se entenda sozinha, sem "
    "a conversa (ex.: \"e com meu filho?\" -> \"Como lidar com a perda de paciência com meu "
    "filho?\"). Mantenha a língua da nova mensagem. Se ela já se entende sozinha ou muda de "
    "assunto, devolva-a como está. Responda só com a pergunta, sem comentários.\n\n"
    "CONVERSA:\n{conversa}\n\nNOVA MENSAGEM: {pergunta}"
)


def _turnos_recentes(historico: list[dict] | None) -> list[dict]:
    return [t for t in (historico or []) if t.get("pergunta") and t.get("resposta")][-N_TURNOS_MEMORIA:]


def _resumo_resposta(texto: str) -> str:
    if len(texto) <= MAX_CARACTERES_RESPOSTA_MEMORIA:
        return texto
    return texto[:MAX_CARACTERES_RESPOSTA_MEMORIA].rsplit(" ", 1)[0] + " [...]"


def _pergunta_para_busca(pergunta: str, turnos: list[dict]) -> str:
    """Pergunta de seguimento ("e com meu filho?") buscaria trechos sem o
    assunto; reescrita como pergunta completa, a busca acha o tema certo.
    Se a reescrita falhar, segue com a pergunta original."""
    if not turnos:
        return pergunta
    conversa = "\n\n".join(f"Pessoa: {t['pergunta']}\nMentor: {_resumo_resposta(t['resposta'])[:800]}"
                            for t in turnos)
    try:
        reescrita = chamar_llm([{"role": "user", "content": REESCREVER_PERGUNTA.format(
            conversa=conversa, pergunta=pergunta)}], max_tokens=300, temperature=0,
            model=LLM_MODEL, timeout=30).strip().strip('"')
    except Exception as e:  # noqa: BLE001 — a memória é um extra, não pode derrubar a resposta
        sentry_sdk.capture_exception(e)
        return pergunta
    return reescrita if 0 < len(reescrita) < 600 else pergunta


CONEXAO_CAIU = {
    "pt": "\n\n_[a conexão com o modelo caiu no meio da resposta — peço desculpas pela "
          "interrupção; tente enviar a pergunta de novo]_",
    "en": "\n\n_[the connection to the model dropped in the middle of the answer — sorry for "
          "the interruption; please send the question again]_",
    "es": "\n\n_[la conexión con el modelo se cayó en medio de la respuesta — disculpa la "
          "interrupción; intenta enviar la pregunta de nuevo]_",
}


class RespostaEmStream:
    """O texto da resposta aos pedaços (para st.write_stream) e, ao terminar,
    `incompleta`: True se a conexão caiu no meio (04/12/2026). Nesse caso o
    app não desconta a pergunta da cota da pessoa: antes a queda virava só uma
    nota no texto, o stream terminava "normal" e a pergunta era cobrada."""

    def __init__(self, pedacos):
        self._pedacos = pedacos
        self.incompleta = False

    def __iter__(self):
        return self

    def __next__(self):
        return next(self._pedacos)


def _prompt_fixo(nivel: int, lingua: str = "pt") -> str:
    base = PROMPT_FIXO_PATH.read_text(encoding="utf-8")
    instrucao = NIVEIS.get(nivel, NIVEIS[NIVEL_PADRAO])["instrucao"]
    partes = [base] if instrucao is None else [base, instrucao]
    partes.append(LINGUA_DA_RESPOSTA.format(tela=NOMES_LINGUA.get(lingua, NOMES_LINGUA["pt"])))
    return "\n\n".join(partes)


def _filtrar_chunks_para_geracao(vizinhos: list[dict], alvos: set[str]) -> list[dict]:
    """Filtra os vizinhos JÁ BUSCADOS pela classificação — nenhuma consulta
    nova. Aqui queremos EXPRESSA também, não só DEFINE (diferente da etapa A
    da classificação), porque a geração precisa de exemplo aplicado, não só
    definição.

    2026-11-13: os N_PROXIMOS_SEMPRE vizinhos mais próximos da pergunta entram
    sempre, marcados ou não. Antes só entrava trecho com Sefirah/Entidade
    marcada, e 590 de 1390 trechos não têm marca (cartas do Rebe sobre
    desânimo, Klalei, textos do autor...): em "O que é o Yetzer Hará?" as 7
    cartas mais próximas eram descartadas. O resto das vagas continua com os
    trechos das Sefirot/Entidades da consulta, na ordem de proximidade."""
    marcados = [
        v for v in vizinhos
        if alvos & set(_dividir(v["meta"]["sefirot_define"]))
        or alvos & set(_dividir(v["meta"]["sefirot_expressa"]))
        or alvos & set(_dividir(v["meta"]["entidades"]))
    ]
    escolhidos = vizinhos[:N_PROXIMOS_SEMPRE]
    escolhidos += [v for v in marcados if v not in escolhidos][:N_CHUNKS_CONTEXTO - len(escolhidos)]
    # Mantém a ordem de proximidade no contexto.
    return [v for v in vizinhos if v in escolhidos]


def _chunks_sem_sefirah(vizinhos: list[dict]) -> list[dict]:
    """Protocolo de lacuna = nenhuma Sefirah/Entidade se liga à pergunta. Até
    2026-11-15 isso zerava os trechos, e o Mentor respondia sem nenhuma fonte
    mesmo quando o corpus tinha o texto certo: "O que é Teshuvá segundo o
    Rambam?" descartava Teshuva_Rambam.txt (distância 0,25, o mais próximo de
    todos); "Qual o sentido do sofrimento?", as cartas do Rebe sobre fé nas
    dificuldades. Agora entram os vizinhos próximos o bastante; perguntas fora
    do tema (bolo, futebol: distância > 0,7) continuam sem trechos, e o
    protocolo de lacuna do prompt cuida de admitir o que os trechos não cobrem."""
    return [v for v in vizinhos if v["distancia"] <= DISTANCIA_MAX_SEM_SEFIRAH][:N_CHUNKS_CONTEXTO]


def _formatar_relacoes(relacoes: dict) -> str | None:
    """Traduz a saída de expandir_por_grafo em texto pro contexto do LLM —
    fato estrutural do schema confirmado do projeto, não conhecimento geral
    do modelo, então pode entrar como informação disponível igual aos
    chunks."""
    linhas = []
    for s in relacoes["sinteses"]:
        a, b = s["par"]
        linhas.append(f"- {a} e {b} convergem estruturalmente em {s['destino']} (SINTETIZA).")
    for c in relacoes["canais"]:
        linhas.append(f"- {c['origem']} se canaliza para {c['destino']} (CANALIZA).")
    for g in relacoes["governancas"]:
        linhas.append(f"- {g['origem']} governa {g['destino']} nesta consulta (GOVERNA).")
    if not linhas:
        return None
    return "Relações estruturais do grafo ativadas nesta consulta:\n" + "\n".join(linhas)


def _conceitos_centrais_chunk(meta: dict) -> list[str]:
    """Lê os campos peso_<id> gravados por vetorizar.py e devolve uma nota
    por conceito estrutural com peso >= PESO_MINIMO_DESTAQUE — só para
    documentos já passados por sugerir_tags.py (os demais têm peso 0 em
    tudo, não geram nota nenhuma)."""
    notas = []
    for c in CONCEITOS_ESTRUTURAIS:
        peso = meta.get(f"peso_{c['id']}", 0)
        if peso >= PESO_MINIMO_DESTAQUE:
            notas.append(f"{c['nome']} (peso {peso}/5)")
    return notas


def _montar_contexto(classificacao: dict, chunks: list[dict], relacoes: dict) -> str:
    # Formatação deliberadamente SEM marcadores tipo "[1]" — isso induzia o
    # LLM a citar com colchetes numéricos no texto final, o que soava como
    # nota de rodapé acadêmica em vez de fala de quem ensina (feedback do
    # usuário, calibração 2026-07-24). A rastreabilidade continua existindo
    # via `chunks_usados` no retorno de gerar_resposta — só não aparece mais
    # dentro do texto da resposta.
    partes = [
        f"Sefirot ativadas por esta consulta: {', '.join(classificacao['sefirot']) or '(nenhuma)'}",
        f"Entidades ativadas: {', '.join(classificacao['entidades']) or '(nenhuma)'}",
    ]
    relacoes_texto = _formatar_relacoes(relacoes)
    if relacoes_texto:
        partes.append(relacoes_texto)
    partes += [
        "",
        "Trechos de fonte disponíveis para fundamentar a resposta (não os cite com números "
        "no texto — apenas use o conteúdo deles com naturalidade):",
    ]
    if classificacao["protocolo_lacuna"] and chunks:
        # 2026-11-15: sem Sefirah ligada, entram só os trechos mais próximos (ver
        # _chunks_sem_sefirah); podem cobrir a pergunta inteira, parte dela ou nada.
        partes.append(
            "(nenhuma Sefirah se liga a esta pergunta; os trechos abaixo são apenas os mais "
            "próximos dela. Use só o que de fato responde. O que eles não cobrirem, admita numa "
            "frase natural que VOCÊ ainda não consegue aprofundar — sem falar de trechos, "
            "materiais, fragmentos ou do que embasa suas respostas, e sem dar a entender que a "
            "Filosofia Chabad não trata o tema. Não descreva o que os trechos não cobrem com "
            "conhecimento de fora, nem numa frase.)")
    if not chunks:
        # 2026-11-15: sem trechos, o modelo dizia "não tenho em mãos", "no que foi reunido
        # para esta conversa"... Avisar aqui como admitir a lacuna sem falar do material.
        partes.append(
            "(nenhum trecho para esta pergunta. Admita numa frase natural que VOCÊ ainda não consegue "
            "aprofundar esse ponto com segurança — nunca dê a entender que a Filosofia Chabad não "
            "trata o tema — e não fale de fontes, trechos, material, do que foi reunido ou do que "
            "você tem em mãos; não use conhecimento geral de Cabalá para afirmar conteúdo. Se a "
            "pergunta não tem a ver com vida interior, conduta ou Chassidut (receita, futebol...), "
            "diga só que isso foge do que você conversa aqui e convide a pessoa a trazer o que "
            "está por trás da pergunta.)")
    for c in chunks:
        conceitos = _conceitos_centrais_chunk(c["meta"])
        nota_conceitos = f" [expressa centralmente: {', '.join(conceitos)}]" if conceitos else ""
        partes.append(f"\n— De \"{c['meta']['documento']}\"{nota_conceitos}:\n{c['texto']}")
    return "\n".join(partes)


def _preparar_geracao(pergunta: str, nivel: int, lingua: str = "pt",
                      historico: list[dict] | None = None) -> tuple[dict, list[dict], dict, list[dict]]:
    """Classifica e recupera os chunks — parte compartilhada entre a geração
    normal e a de streaming. Retorna (classificacao, chunks_usados,
    relacoes_estruturais, mensagens_para_o_llm).

    2026-08-12: verificar_teto() passou a ser chamado de verdade (existia
    desde 2026-08-06 mas nunca era invocado — teto de custo global só
    registrava, não bloqueava) — nivelando com o Mashpia, que já aplica
    esse controle."""
    verificar_teto()
    turnos = _turnos_recentes(historico)
    pergunta_busca = _pergunta_para_busca(pergunta, turnos)
    classificacao, vizinhos = classificar_com_vizinhos(pergunta_busca)
    relacoes = expandir_por_grafo(classificacao["sefirot"])

    if classificacao["protocolo_lacuna"]:
        chunks = _chunks_sem_sefirah(vizinhos)
    else:
        alvos = set(classificacao["sefirot"]) | set(classificacao["entidades"])
        alvos |= set(relacoes["sefirot_expandidas"])
        chunks = _filtrar_chunks_para_geracao(vizinhos, alvos)

    contexto = _montar_contexto(classificacao, chunks, relacoes)
    sistema = _prompt_fixo(nivel, lingua) + ("\n\n" + MEMORIA_INSTRUCAO if turnos else "")
    mensagens = [{"role": "system", "content": sistema}]
    for t in turnos:
        mensagens += [{"role": "user", "content": t["pergunta"]},
                      {"role": "assistant", "content": _resumo_resposta(t["resposta"])}]
    mensagens += [
        {"role": "user", "content": f"Pergunta: {pergunta}\n\n{contexto}\n\n"
                                    + LEMBRETE_LINGUA.format(tela=NOMES_LINGUA.get(lingua, NOMES_LINGUA["pt"]))},
    ]
    chunks_usados = [{"documento": c["meta"]["documento"], "texto": c["texto"]} for c in chunks]
    return classificacao, chunks_usados, relacoes, mensagens


def gerar_resposta(pergunta: str, nivel: int = NIVEL_PADRAO, lingua: str = "pt",
                   historico: list[dict] | None = None) -> dict:
    classificacao, chunks_usados, relacoes, mensagens = _preparar_geracao(pergunta, nivel, lingua, historico)
    max_tokens = NIVEIS.get(nivel, NIVEIS[NIVEL_PADRAO])["max_tokens"]

    resposta_texto = chamar_llm(mensagens, max_tokens=max_tokens, temperature=0.4, model=LLM_MODEL_RESPOSTA, timeout=90)

    return {
        "pergunta": pergunta,
        "resposta": resposta_texto,
        "classificacao": classificacao,
        "chunks_usados": chunks_usados,
        "relacoes_estruturais": relacoes,
    }


def gerar_resposta_stream(pergunta: str, nivel: int = NIVEL_PADRAO, lingua: str = "pt",
                          historico: list[dict] | None = None):
    """Como gerar_resposta, mas devolve (classificacao, chunks_usados,
    relacoes_estruturais, gerador_de_texto) em vez do texto pronto — o
    gerador produz pedaços de texto conforme chegam do modelo, para a
    interface poder exibir a resposta sendo escrita progressivamente em vez
    de ficar em silêncio pelos ~20s+ que a geração completa costuma levar
    (feedback do usuário sobre demora, 2026-07-27)."""
    classificacao, chunks_usados, relacoes, mensagens = _preparar_geracao(pergunta, nivel, lingua, historico)
    max_tokens = NIVEIS.get(nivel, NIVEIS[NIVEL_PADRAO])["max_tokens"]

    # A conexão inicial (até o primeiro byte) passa pelo retry normal de
    # post_com_retry. Depois que o streaming já começou, uma queda no meio
    # não é mais caso de retry (recomeçar do zero reenviaria todo o contexto
    # e produziria uma resposta diferente da que o usuário já viu em parte)
    # — em vez de estourar exceção dentro do gerador (que quebraria
    # st.write_stream sem aviso), avisa com uma nota curta.
    # stream_options.include_usage: sem isso, a resposta em streaming não
    # inclui usage.cost em nenhum evento — post_com_retry só registra custo
    # pra chamadas não-streaming (achado real 2026-08-07: geração via
    # streaming não registrava NADA em data/uso_diario.json, só a
    # classificação/tradução antes dela, subestimando o custo real).
    resp = post_com_retry(
        "/chat/completions",
        {"model": LLM_MODEL_RESPOSTA, "messages": mensagens, "max_tokens": max_tokens,
         "temperature": 0.4, "stream": True, "stream_options": {"include_usage": True}},
        timeout=90,
        stream=True,
    )

    def gerador():
        try:
            with resp:
                for linha in resp.iter_lines():
                    if not linha:
                        continue
                    linha = linha.decode("utf-8")
                    if not linha.startswith("data: "):
                        continue
                    dado = linha[len("data: "):]
                    if dado.strip() == "[DONE]":
                        break
                    try:
                        obj = json.loads(dado)
                    except json.JSONDecodeError:
                        continue
                    usage = obj.get("usage")
                    if usage:
                        try:
                            registrar_custo(usage.get("cost", 0))
                        except requests.RequestException as e:
                            # Best-effort — não pode quebrar o streaming da resposta que
                            # o usuário já está lendo.
                            sentry_sdk.capture_exception(e)
                            print(f"[aviso] falha ao registrar custo (streaming segue normalmente): {e}")
                    escolhas = obj.get("choices") or [{}]
                    delta = escolhas[0].get("delta", {})
                    pedaco = delta.get("content")
                    if pedaco:
                        yield pedaco
        except (requests.ConnectionError, requests.Timeout, requests.exceptions.ChunkedEncodingError):
            resposta.incompleta = True
            yield CONEXAO_CAIU.get(lingua, CONEXAO_CAIU["pt"])

    resposta = RespostaEmStream(gerador())
    return classificacao, chunks_usados, relacoes, resposta


if __name__ == "__main__":
    pergunta = sys.argv[1] if len(sys.argv) > 1 else "Como equilibrar dar generosamente e saber colocar limites?"
    nivel = int(sys.argv[2]) if len(sys.argv) > 2 else NIVEL_PADRAO
    r = gerar_resposta(pergunta, nivel=nivel)
    print(f"PERGUNTA: {r['pergunta']}")
    print(f"NIVEL: {nivel} ({NIVEIS[nivel]['nome']})\n")
    print(f"SEFIROT: {r['classificacao']['sefirot']}")
    print(f"RELACOES ESTRUTURAIS: {r['relacoes_estruturais']}")
    print(f"CHUNKS USADOS: {[c['documento'] for c in r['chunks_usados']]}\n")
    print("RESPOSTA:")
    print(r["resposta"])

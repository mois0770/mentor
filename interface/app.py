"""Interface Streamlit do Mentor. Rodar com:
    streamlit run interface/app.py

Chama as funções do backend diretamente (não passa pela API FastAPI) — mais
simples de rodar localmente, um processo só. Se quiser testar o caminho real
via HTTP, dá pra trocar por chamadas requests ao servidor uvicorn depois.
"""

import random
import sys
from pathlib import Path

import sentry_sdk
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.aceite import (
    EMAIL_CONTATO,
    URL_POLITICA,
    URL_TERMOS,
    AceiteIndisponivel,
    ja_aceitou,
    registrar_aceite,
)
from backend import tela_conta
from backend.cadastro import verificar_login
from backend import historico as hist
from backend.feedback import salvar_feedback
from backend.gerar_resposta import NIVEIS, gerar_resposta_stream
from backend.limites import (
    LIMITES,
    URL_PLANOS,
    LimiteAtingido,
    LimiteIndisponivel,
    TetoDeCustoAtingido,
    contagem,
    registrar_pergunta,
    teste_terminou,
    verificar_limite,
)
from backend.openrouter_client import ErroOpenRouter
from backend.textos import LINGUAS, PADRAO, TEXTOS
from config import get_sentry_dsn

def _sem_conteudo(evento: dict, _dica: dict) -> dict:
    """Nada do que a pessoa escreveu vai ao Sentry (2026-11-16; Política, seção 2:
    legítimo interesse não cobre dado sensível, LGPD art. 11). Ficam o tipo do
    erro e a pilha (arquivo, função, linha); saem a mensagem do erro (pode citar
    a pergunta ou a resposta), variáveis, pedido e dados extras."""
    for excecao in (evento.get("exception") or {}).get("values") or []:
        excecao["value"] = ""
        for quadro in (excecao.get("stacktrace") or {}).get("frames") or []:
            quadro.pop("vars", None)
    for chave in ("logentry", "message", "request", "extra", "breadcrumbs", "user"):
        evento.pop(chave, None)
    return evento


# Monitoramento de erro (2026-08-12, portado do Mashpia) — sem SENTRY_DSN
# configurado, não inicializa (não trava uso local sem conta no Sentry).
_sentry_dsn = get_sentry_dsn()
if _sentry_dsn:
    sentry_sdk.init(dsn=_sentry_dsn, traces_sample_rate=0.0, send_default_pii=False,
                    include_local_variables=False, max_breadcrumbs=0, before_send=_sem_conteudo)

st.set_page_config(page_title="Mentor", page_icon="✡", layout="wide")

# Português, inglês e espanhol (2026-11-06, no mesmo molde do Parceiro): a
# língua vem do endereço (?lang=en, ?lang=es) ou do seletor 🌐.
if "lingua" not in st.session_state:
    _lang = st.query_params.get("lang", PADRAO)
    st.session_state.lingua = _lang if _lang in LINGUAS else PADRAO


def T(chave: str):
    return TEXTOS[st.session_state.lingua][chave]


def _seletor_lingua() -> None:
    lingua = st.selectbox("🌐", list(LINGUAS), format_func=LINGUAS.get,
                          index=list(LINGUAS).index(st.session_state.lingua),
                          label_visibility="collapsed", key="seletor_lingua", width=150)
    if lingua != st.session_state.lingua:
        st.session_state.lingua = lingua
        st.query_params["lang"] = lingua
        st.rerun()


def _conta_antiga(usuario: str, senha: str) -> str | None:
    """Contas de antes do login por e-mail, por nome de usuário: as dos
    Secrets ([usuarios], do autor e dos revisores, senha em texto puro) são
    assinantes; as criadas na fase de teste do cadastro (backend/cadastro.py,
    tabela usuarios_cadastro, bcrypt) ficam no teste."""
    if st.secrets.get("usuarios", {}).get(usuario) == senha:
        return "assinante"
    if verificar_login(usuario, senha):
        return "teste"
    return None


def _verificar_senha() -> bool:
    """Gate de acesso (2026-11-08): conta por e-mail e senha no Supabase Auth,
    a mesma do Parceiro (backend/conta.py, tela em backend/tela_conta.py), com
    confirmação do e-mail por código. As contas antigas, por nome de usuário,
    continuam entrando (_conta_antiga). O plano vem com a conta: por enquanto
    toda conta por e-mail está no teste; com a Kiwify, virá da assinatura.

    Os limites de backend/limites.py valem por usuario_id (o id da conta),
    não por sessão de navegador (bypassável recarregando a página)."""
    if st.session_state.get("usuario_id"):
        return True

    if st.session_state.pop("recusou_aceite", False):
        st.info(T("aceite_recusado"))
    if st.session_state.pop("conta_excluida", False):
        st.success(T("conta_excluida"))

    tela_conta.topo(T, _seletor_lingua, "Mentor")
    st.markdown(
        "<div style='color:var(--text-color-light,#808495); font-size:0.95rem; margin-top:0.1rem;'>"
        f"{T('lema')}</div>",
        unsafe_allow_html=True,
    )

    st.markdown(T("apresentacao"))
    st.markdown(T("beneficios"))

    conta = tela_conta.tela(T, _conta_antiga)
    if conta:
        st.session_state["usuario_id"] = conta["id"]
        st.session_state["email"] = conta["email"]
        st.session_state["plano"] = conta["plano"]
        st.rerun()

    st.caption(T("experimente"))

    return False


def _tela_de_aceite() -> bool:
    """Aceite dos Termos e da Política, com o consentimento para dados
    sensíveis, antes do primeiro uso (Política do site, seção 3) —
    2026-11-06. Gravado no Supabase (backend/aceite.py); só é pedido de novo
    quando a versão de um dos documentos mudar."""
    usuario = st.session_state["usuario_id"]
    if st.session_state.get("aceite_ok"):
        return True
    try:
        if ja_aceitou(usuario):
            st.session_state["aceite_ok"] = True
            return True
    except AceiteIndisponivel:
        st.error(T("aceite_erro"))
        return False

    tela_conta.topo(T, _seletor_lingua, "Mentor")
    st.subheader(T("aceite_titulo"))
    st.markdown(T("aceite_intro"))
    # Uma caixa para cada coisa: consentimento "específico e destacado" (art. 11, I).
    with st.container(border=True):
        termos = st.checkbox(T("aceite_termos").format(URL_TERMOS, URL_POLITICA), key="aceite_termos")
        idade = st.checkbox(T("aceite_idade"), key="aceite_idade")
        sensiveis = st.checkbox(T("aceite_sensiveis"), key="aceite_sensiveis")
        # Transferência para o exterior numa caixa à parte (art. 33, VIII: consentimento
        # "específico e em destaque, distinto das outras finalidades") — 2026-11-16.
        exterior = st.checkbox(T("aceite_exterior"), key="aceite_exterior")
    # Condição de uso em destaque (art. 9º, § 3º), não em letra miúda.
    st.warning(T("aceite_rodape").format(EMAIL_CONTATO))
    col_aceitar, col_sair, _ = st.columns([1, 1, 2])
    with col_aceitar:
        if st.button(T("aceite_botao"), type="primary", use_container_width=True,
                     disabled=not (termos and idade and sensiveis and exterior)):
            try:
                registrar_aceite(usuario, st.session_state.lingua)
            except AceiteIndisponivel:
                st.error(T("aceite_erro"))
                return False
            st.session_state["aceite_ok"] = True
            st.rerun()
    with col_sair:
        if st.button(T("aceite_sair"), use_container_width=True):
            st.session_state.pop("usuario_id", None)
            st.session_state["recusou_aceite"] = True
            st.rerun()
    return False


if not _verificar_senha() or not _tela_de_aceite():
    st.stop()

usuario_id = st.session_state["usuario_id"]
plano = st.session_state.get("plano", "teste")
maximos = LIMITES[plano]


@st.cache_resource
def _garantir_indice() -> None:
    """Confere se o índice vetorial (pipeline/vetores.npz, commitado) bate com
    o corpus_confirmado.json; se não bater, refaz os vetores (ver
    pipeline/vetorizar.py). Não depende de serviço de fora. `st.cache_resource`
    garante que isso roda uma vez por processo, não a cada pergunta."""
    import json

    from pipeline.vetorizar import CORPUS_JSON, contagem_atual, popular_indice

    esperado = len(json.loads(CORPUS_JSON.read_text(encoding="utf-8"))["chunks"])
    if contagem_atual() == esperado:
        return
    popular_indice()


with st.spinner(T("preparando")):
    _garantir_indice()

# Quantas consultas guardadas aparecem direto; as outras ficam em "Mais".
N_CONSULTAS_A_VISTA = 5

AVISO_HTML = "".join(f"<p style='margin-bottom:0.6em;'>{p}</p>" for p in T("fundamentos"))

# Reduz o espaço em branco padrão do Streamlit no topo da sidebar (reservado
# originalmente para o ícone de recolher) e o espaçamento dos divisores —
# pedido explícito de subir todo o conteúdo, aproximando-o do topo.
ESPACAMENTO_CSS = """
<style>
section[data-testid="stSidebar"] > div:first-child { padding-top: 0; }
section[data-testid="stSidebar"] hr { margin: 0.5rem 0; }
</style>
"""

# Uma cor por caixa, para distinguir os 5 blocos visualmente. Também reduz o
# padding padrão do st.container(border=True) (que é generoso demais, ~1rem)
# e o espaçamento vertical entre blocos dentro do grupo — pedido explícito de
# aproximar as caixas.
CAIXAS_CSS = """
<style>
div.st-key-caixa_titulo {
    border: 2px solid #B08D57 !important; border-radius: 8px;
    background-color: rgba(176, 141, 87, 0.10); padding: 0.3rem 0.6rem;
}
div.st-key-caixa_nivel {
    border: 2px solid #4A7A8C !important; border-radius: 8px;
    background-color: rgba(74, 122, 140, 0.10); padding: 0.3rem 0.6rem;
}
div.st-key-caixa_fundamentos {
    border: 2px solid #6B8E9E !important; border-radius: 8px;
    background-color: rgba(107, 142, 158, 0.10); padding: 0.3rem 0.6rem;
}
div.st-key-caixa_criador {
    border: 2px solid #8E6B9E !important; border-radius: 8px;
    background-color: rgba(142, 107, 158, 0.10); padding: 0.3rem 0.6rem;
}
div.st-key-caixa_historico {
    border: 2px solid #5E8C6A !important; border-radius: 8px;
    background-color: rgba(94, 140, 106, 0.10); padding: 0.3rem 0.6rem;
}
div.st-key-caixa_nivel div[role="radiogroup"] { gap: 0.1rem; }
div.st-key-caixa_limpar {
    border: 2px solid #9E6B6B !important; border-radius: 8px;
    background-color: rgba(158, 107, 107, 0.10); padding: 0.3rem 0.6rem;
}
</style>
"""

with st.sidebar:
    st.markdown(ESPACAMENTO_CSS, unsafe_allow_html=True)
    st.markdown(CAIXAS_CSS, unsafe_allow_html=True)

    try:
        uso = contagem(usuario_id, plano)
    except LimiteIndisponivel:
        uso = None   # o aviso aparece ao perguntar (verificar_limite falha fechada)
    if maximos["dia"] is None:
        pass   # testador convidado: sem contador
    elif uso and maximos["periodo"] == "total":
        st.caption(T("teste_contador").format(sum(uso["cota"].values()), sum(maximos["cota"].values())))
    elif uso:
        st.caption(T("perguntas_hoje").format(uso["dia"], maximos["dia"]))

    with st.container(border=True, key="caixa_titulo"):
        st.subheader(T("como_funciona_titulo"))
        st.markdown(T("como_funciona"))

    with st.container(border=True, key="caixa_nivel"):
        # Compacto (pedido do autor, 13/11): título em linha, sem o rótulo do radio.
        st.markdown(f"**{T('nivel_titulo')}** · <span style='font-size:0.85rem; opacity:0.75;'>"
                    f"{T('nivel_escolha')}</span>", unsafe_allow_html=True)
        # O valor guardado é o número do nível; o nome muda com a língua. Trocar
        # a língua cria outro radio, por isso a escolha fica em "nivel_escolhido".
        def _rotulo_nivel(n: int, textos=TEXTOS[st.session_state.lingua]) -> str:
            """Nome do nível com o que resta no mês (ou no teste)."""
            nome = textos[f"nivel_{n}"]
            if not uso or maximos["dia"] is None:
                return nome
            chave = "nivel_restam_teste" if maximos["periodo"] == "total" else "nivel_restam"
            return textos[chave].format(nome, max(0, maximos["cota"][n] - uso["cota"][n]))

        nivel = st.radio(
            T("nivel_escolha"), sorted(NIVEIS), format_func=_rotulo_nivel,
            # "Básico" (3, antes "Essência prática") ativado por padrão (2026-08-12)
            index=sorted(NIVEIS).index(st.session_state.get("nivel_escolhido", 3)),
            key=f"nivel_input_{st.session_state.lingua}",
            label_visibility="collapsed",
            horizontal=True,   # lado a lado, ocupa menos espaço (pedido do autor, 13/11)
        )
        st.session_state["nivel_escolhido"] = nivel

    # Minhas consultas: histórico guardado só com consentimento (2026-11-13,
    # backend/historico.py). Logo abaixo do nível, à vista (pedido do autor):
    # desligado, mostra uma linha e o botão; o botão abre a explicação e o
    # "Concordo" (o consentimento é dado depois de ler). O estado fica na
    # sessão para não consultar o Supabase a cada clique: hist_desde (None =
    # desligado) e hist_lista.
    if hist.disponivel():
        with st.container(border=True, key="caixa_historico"):
            st.markdown(f"**{T('hist_titulo')}**")
            try:
                if "hist_desde" not in st.session_state:
                    st.session_state.hist_desde = hist.consentiu(usuario_id)
                if st.session_state.pop("_hist_apagado", False):
                    st.success(T("hist_apagado"))
                if st.session_state.hist_desde is None:
                    if not st.session_state.get("_hist_explicar"):
                        st.caption(T("hist_resumo"))
                        if st.button(T("hist_lembrar"), key="hist_lembrar", use_container_width=True):
                            st.session_state["_hist_explicar"] = True
                            st.rerun()
                    else:
                        st.markdown(f"<div style='font-size:0.85rem;'>\n\n{T('hist_explicacao').format(URL_POLITICA)}\n\n</div>",
                                    unsafe_allow_html=True)
                        if st.button(T("hist_concordo"), key="hist_concordo", type="primary",
                                     use_container_width=True):
                            hist.ligar(usuario_id)
                            st.session_state.hist_desde = hist.consentiu(usuario_id)
                            st.session_state.pop("_hist_explicar", None)
                            st.rerun()
                        if st.button(T("hist_agora_nao"), key="hist_agora_nao", use_container_width=True):
                            st.session_state.pop("_hist_explicar", None)
                            st.rerun()
                else:
                    st.caption(T("hist_ligado").format(st.session_state.hist_desde.astimezone().strftime("%d/%m/%Y")))
                    if "hist_lista" not in st.session_state:
                        st.session_state.hist_lista = hist.listar(usuario_id)
                    lista = st.session_state.hist_lista
                    if not lista:
                        st.caption(T("hist_vazio"))

                    def _botao_consulta(c: dict) -> None:
                        rotulo = f"{c['criado_em'].astimezone().strftime('%d/%m')} · {c['pergunta'][:60]}"
                        if st.button(rotulo, key=f"hist_{c['id']}", help=T("hist_abrir_ajuda"),
                                     use_container_width=True):
                            st.session_state.historico = [dict(c, guardada=True)]
                            st.rerun()

                    for c in lista[:N_CONSULTAS_A_VISTA]:
                        _botao_consulta(c)
                    with st.expander(T("hist_mais")):
                        for c in lista[N_CONSULTAS_A_VISTA:]:
                            _botao_consulta(c)
                        _confirma = st.checkbox(T("hist_confirmar"), key="hist_confirmar")
                        if st.button(T("hist_desligar"), key="hist_desligar", disabled=not _confirma):
                            hist.desligar_e_apagar(usuario_id)
                            st.session_state.hist_desde = None
                            st.session_state.pop("hist_lista", None)
                            st.session_state["_hist_apagado"] = True
                            st.rerun()
            except hist.HistoricoIndisponivel as e:
                sentry_sdk.capture_exception(e)
                st.caption(T("hist_erro"))

    with st.container(border=True, key="caixa_limpar"):
        if st.button(T("limpar")):
            st.session_state.historico = []
            st.rerun()

    with st.container(border=True, key="caixa_fundamentos"):
        with st.expander(T("fundamentos_titulo")):
            st.markdown(
                f"<div style='font-size:0.8rem; line-height:1.35;'>{AVISO_HTML}</div>",
                unsafe_allow_html=True,
            )

    _sugestao_enviada = st.session_state.pop("_sugestao_enviada", False)
    if _sugestao_enviada:
        st.session_state["sugestao_input"] = ""

    with st.container(border=True, key="caixa_criador"):
        with st.expander(T("criador_titulo")):
            st.markdown(T("criador_texto"))
            sugestao = st.text_area(T("sugestao_rotulo"), key="sugestao_input")
            if st.button(T("enviar"), key="enviar_sugestao_criador"):
                if sugestao:
                    ultimo = st.session_state.get("historico", [])
                    ultimo = ultimo[-1] if ultimo else None
                    salvar_feedback(
                        avaliacao="(não informada)",
                        sugestao=sugestao,
                        pergunta=ultimo["pergunta"] if ultimo else None,
                        resposta=ultimo["resposta"] if ultimo else None,
                        usuario=usuario_id,
                    )
                    st.session_state["_sugestao_enviada"] = True
                    st.rerun()
                else:
                    st.warning(T("escreva_algo"))
            st.caption(T("sugestao_aviso"))
            if _sugestao_enviada:
                st.success(T("sugestao_ok"))

    with st.container(border=True, key="caixa_revogar"):
        tela_conta.revogar(T, usuario_id)

tela_conta.topo(T, _seletor_lingua, "Mentor")
st.markdown(
    "<div style='display:flex; align-items:baseline; gap:0.75rem; flex-wrap:wrap;'>"
    "<span style='border:1px solid var(--text-color-light,#808495); "
    "color:var(--text-color-light,#808495); border-radius:999px; "
    "padding:0.1rem 0.55rem; font-size:0.7rem; font-weight:600; "
    f"letter-spacing:0.02em; white-space:nowrap;'>{T('selo_ia')}</span>"
    "<span style='color:var(--text-color-light,#808495); font-size:0.95rem;'>"
    f"{T('cabecalho')}</span>"
    "</div>",
    unsafe_allow_html=True,
)

if "historico" not in st.session_state:
    st.session_state.historico = []

def _exibir_relacoes(relacoes: dict) -> None:
    linhas = []
    for s in relacoes["sinteses"]:
        a, b = s["par"]
        linhas.append(f"- {a} + {b} → **{s['destino']}** (SINTETIZA)")
    for c in relacoes["canais"]:
        linhas.append(f"- {c['origem']} → {c['destino']} (CANALIZA)")
    for g in relacoes["governancas"]:
        linhas.append(f"- {g['origem']} {T('rel_governa')} {g['destino']} (GOVERNA)")
    if linhas:
        st.write(f"**{T('rot_relacoes')}:**")
        st.markdown("\n".join(linhas))


def _exibir_classificacao(nivel_turno: int, c: dict, relacoes: dict, chunks: list[dict]) -> None:
    with st.expander(T("classificacao_fontes")):
        st.write(f"**{T('rot_nivel')}:** {T(f'nivel_{nivel_turno}')}")
        st.write(f"**{T('rot_lacuna')}:** {c['protocolo_lacuna']}")
        st.write(f"**{T('rot_sefirot')}:** {', '.join(c['sefirot']) or '—'}")
        st.write(f"**{T('rot_entidades')}:** {', '.join(c['entidades']) or '—'}")
        st.write(f"**{T('rot_temas')}:** {', '.join(c['temas']) or '—'}")
        st.write(f"**{T('rot_justificativa')}:** {c['justificativa']}")
        _exibir_relacoes(relacoes)
        if chunks:
            st.write(f"**{T('rot_trechos')}:**")
            for chunk in chunks:
                st.markdown(f"- {chunk['texto'][:150]}…")


def _exibir_feedback(indice: int, pergunta: str, resposta: str) -> None:
    """Thumbs por resposta (substitui a antiga 'Avaliação geral' da
    sidebar). Grava via backend.feedback.salvar_feedback — mesmo mecanismo
    (arquivo local + Sheets) já usado antes, só reaproveitado por resposta
    em vez de uma vez só pra conversa inteira. Guarda em session_state pra
    não regravar a cada rerun quando o valor não mudou."""
    valor = st.feedback("thumbs", key=f"feedback_{indice}")
    # A avaliação é um consentimento à parte (Política, seção 3): avisar na hora.
    st.caption(T("feedback_aviso"))
    chave_registrado = f"feedback_registrado_{indice}"
    if valor is not None and st.session_state.get(chave_registrado) != valor:
        salvar_feedback(
            avaliacao="Muito boa" if valor == 1 else "Ruim",
            sugestao="",
            pergunta=pergunta,
            resposta=resposta,
            usuario=usuario_id,
        )
        st.session_state[chave_registrado] = valor

    if valor == 0:
        chave_comentario = f"feedback_comentario_{indice}"
        chave_comentario_enviado = f"feedback_comentario_enviado_{indice}"
        comentario = st.text_input(T("feedback_faltou"), key=chave_comentario)
        if comentario and st.session_state.get(chave_comentario_enviado) != comentario:
            salvar_feedback(
                avaliacao="Ruim", sugestao=comentario,
                pergunta=pergunta, resposta=resposta, usuario=usuario_id,
            )
            st.session_state[chave_comentario_enviado] = comentario


for _indice_turno, turno in enumerate(st.session_state.historico):
    with st.chat_message("user"):
        st.markdown(turno["pergunta"])
    with st.chat_message("assistant"):
        st.markdown(turno["resposta"])
        if turno.get("classificacao") and turno.get("relacoes_estruturais"):
            _exibir_classificacao(turno["nivel"], turno["classificacao"],
                                  turno["relacoes_estruturais"], turno.get("chunks_usados") or [])
        _exibir_feedback(_indice_turno, turno["pergunta"], turno["resposta"])

if not st.session_state.historico:
    st.markdown(T("boas_vindas"))
    st.caption(T("sugestoes_legenda"))
    _colunas_sugestao = st.columns(4)
    for _i, (_coluna, _pergunta_sugerida) in enumerate(zip(_colunas_sugestao, T("perguntas_sugeridas"))):
        with _coluna:
            if st.button(_pergunta_sugerida, key=f"sugestao_{_i}"):
                st.session_state["pergunta_pendente"] = _pergunta_sugerida
                st.rerun()

# Guarda só a posição sorteada, para o exemplo trocar de língua junto com a tela.
if "placeholder_indice" not in st.session_state:
    st.session_state["placeholder_indice"] = random.randrange(len(T("placeholders")))

# Teste usado por inteiro: o convite para assinar fica à vista e o campo, fechado.
fim_do_teste = bool(uso) and teste_terminou(plano, uso)
if fim_do_teste:
    st.info(T("teste_fim").format(URL_PLANOS))
pergunta = st.chat_input(T("placeholders")[st.session_state["placeholder_indice"]],
                         disabled=fim_do_teste)
pergunta_pendente = st.session_state.pop("pergunta_pendente", None)
if pergunta_pendente and not fim_do_teste:
    pergunta = pergunta_pendente
if pergunta:
    with st.chat_message("user"):
        st.markdown(pergunta)
    with st.chat_message("assistant"):
        try:
            verificar_limite(usuario_id, plano, nivel)
        except LimiteIndisponivel:
            st.error(T("limite_erro"))
            st.stop()
        except LimiteAtingido as e:
            nome_nivel = T(f"nivel_{nivel}")
            if e.motivo == "fim":
                st.info(T("teste_fim").format(URL_PLANOS))
            elif e.motivo == "dia":
                st.info(T("limite_atingido").format(maximos["dia"]))
            elif maximos["periodo"] == "total":
                st.info(T("limite_teste_nivel").format(maximos["cota"][nivel], nome_nivel))
            else:
                st.info(T("limite_mes_nivel").format(maximos["cota"][nivel], nome_nivel))
            st.stop()
        try:
            with st.spinner(T("consultando")):
                # Memória da conversa: as últimas trocas desta sessão vão junto (3a, 2026-11-13).
                classificacao, chunks_usados, relacoes_estruturais, gerador = gerar_resposta_stream(
                    pergunta, nivel=nivel, lingua=st.session_state.lingua,
                    historico=st.session_state.historico)
            # A partir daqui o texto vai aparecendo progressivamente (streaming),
            # em vez de ficar em silêncio pelos ~20s+ que a geração completa leva.
            resposta_texto = st.write_stream(gerador)
            _exibir_classificacao(nivel, classificacao, relacoes_estruturais, chunks_usados)
        except TetoDeCustoAtingido as e:
            # verificar_teto() passou a ser chamado de verdade dentro de
            # _preparar_geracao() (2026-08-12) — antes existia mas nunca
            # bloqueava nada.
            st.error(T("limite_erro") if e.__cause__ else T("teto_atingido").format(EMAIL_CONTATO))
            st.stop()
        except ErroOpenRouter as e:
            sentry_sdk.capture_exception(e)
            st.error(T("erro_geracao"))
            st.stop()
        # Só registra a pergunta DEPOIS de gerar com sucesso — uma falha da
        # OpenRouter não deveria consumir a cota do usuário.
        registrar_pergunta(usuario_id, nivel)
    _turno = {
        "pergunta": pergunta,
        "resposta": resposta_texto,
        "classificacao": classificacao,
        "chunks_usados": chunks_usados,
        "relacoes_estruturais": relacoes_estruturais,
        "nivel": nivel,
    }
    st.session_state.historico.append(_turno)
    # Guarda só com "Lembrar minhas consultas" ligado (consentimento, LGPD art. 11).
    if st.session_state.get("hist_desde") is not None:
        try:
            hist.guardar(usuario_id, _turno)
            st.session_state.pop("hist_lista", None)
        except hist.HistoricoIndisponivel as e:
            sentry_sdk.capture_exception(e)
    # Sem isso, a sidebar (renderizada ANTES deste bloco no script) mostra
    # o contador de "perguntas hoje" de uma rodada atrás — achado real
    # testando localmente (2026-08-09): o arquivo em disco já tinha o
    # número certo, só a tela ficava defasada até a próxima interação.
    st.rerun()

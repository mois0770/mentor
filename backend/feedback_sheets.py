"""Envia feedback para um Google Form (que grava numa planilha do Google
ligada a ele) via POST direto ao endpoint público do formulário — o mesmo
mecanismo que o próprio formulário usa quando alguém o preenche pelo
navegador. Não precisa de credencial/OAuth/service account: é o mesmo tipo de
requisição que um Google Form aceita de qualquer navegador.

O campo "Avaliacao" é múltipla escolha no Form, com literais fixos
(`_MAPA_AVALIACAO`) diferentes do texto exibido na interface; desde
04/12/2026 é opcional (a avaliação saiu do app) e só vai quando o valor
bate com o mapa. `feedback.py` é a gravação garantida em paralelo (dupla
gravação: local + planilha) — nenhum feedback se perde mesmo se o envio ao
Sheets falhar por qualquer motivo (rede, validação, Form fora do ar).
"""

import requests

FORM_ID = "1FAIpQLSdnrjTNhmWywLD8pli2Y0glJiHtN2DFGIcg1M_zfh90yY1zGQ"

ENTRY_AVALIACAO = "entry.1384031781"
ENTRY_SUGESTAO = "entry.1987183465"
ENTRY_PERGUNTA = "entry.102054547"
ENTRY_RESPOSTA = "entry.817337785"

# O campo "Avaliacao" no Form é múltipla escolha obrigatória com estes 4
# literais exatos — diferem do texto exibido na interface (ex.: "Muito boa"
# vs. "Muito_Boa"). Qualquer valor fora deste mapa faz o Google rejeitar a
# submissão inteira (400), por isso normalizamos aqui antes de enviar.
_MAPA_AVALIACAO = {
    "Muito boa": "Muito_Boa",
    "Boa": "Boa",
    "Regular": "Regular",
    "Ruim": "Ruim",
}


def configurado() -> bool:
    return bool(FORM_ID and ENTRY_AVALIACAO and ENTRY_SUGESTAO)


def enviar_feedback_sheets(
    avaliacao: str,
    sugestao: str,
    pergunta: str | None = None,
    resposta: str | None = None,
) -> bool:
    if not configurado():
        return False

    # 04/12/2026: a avaliação 👍/👎 saiu do app em 24/11 e o app passou a mandar
    # "(não informada)". Como o campo era obrigatório no Form, toda sugestão era
    # recusada aqui, em silêncio, e só ficava no feedback.jsonl, que some a cada
    # Reboot. Agora a avaliação é opcional: sem valor válido, vai só a sugestão
    # (o campo "Avaliacao" precisa estar como NÃO obrigatório no Form).
    url = f"https://docs.google.com/forms/d/e/{FORM_ID}/formResponse"
    dados = {ENTRY_SUGESTAO: sugestao}
    avaliacao_form = _MAPA_AVALIACAO.get(avaliacao)
    if avaliacao_form is not None:
        dados[ENTRY_AVALIACAO] = avaliacao_form
    if ENTRY_PERGUNTA and pergunta:
        dados[ENTRY_PERGUNTA] = pergunta
    if ENTRY_RESPOSTA and resposta:
        dados[ENTRY_RESPOSTA] = resposta[:400]

    try:
        resp = requests.post(url, data=dados, timeout=10)
        return resp.status_code == 200
    except requests.RequestException:
        return False

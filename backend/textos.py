"""Textos da tela do Mentor em cada língua (2026-11-06, no mesmo molde do
Parceiro). A língua vem do endereço (?lang=en, ?lang=es) ou do seletor 🌐.
A resposta em si sai na língua da pergunta — ver LINGUA_DA_RESPOSTA em
backend/gerar_resposta.py."""

LINGUAS = {"pt": "Português", "en": "English", "es": "Español"}
PADRAO = "pt"

TEXTOS = {
    "pt": {
        # Login e cadastro
        "lema": "Respostas à luz das Sefirot.",
        "apresentacao": (
            "Há perguntas que a internet não responde: sobre conduta, propósito e dúvidas "
            "existenciais. O Mentor responde segundo o cabalístico conceito das Sefirot, as forças que "
            "a Cabalá descreve na origem de tudo o que existe. Fundamentado "
            "na Filosofia Chabad, parte integrante da Torá, ele busca a raiz da questão, "
            "não só a superfície. E cada resposta desenvolve, ao mesmo tempo, o seu "
            "raciocínio e o seu lado espiritual."),
        "beneficios": (
            "✓ Respostas segundo as Sefirot sobre conduta, comportamento e dúvidas existenciais\n\n"
            "✓ Reflexão sobre equilíbrio pessoal e espiritual, à luz das suas Sefirot\n\n"
            "✓ Escolha a profundidade da resposta — e experimente grátis"),
        "aba_criar": "Criar conta grátis",
        "aba_entrar": "Entrar",
        "senha": "Senha",
        "entrar": "Entrar",
        "email": 'E-mail',
        "login_errado": 'E-mail ou senha incorretos.',
        "nova_senha": 'Escolha uma senha (mínimo de {} caracteres)',
        "confirmar_senha": 'Confirme a senha',
        "criar_botao": 'Criar conta',
        "preencha": 'Preencha e-mail e senha.',
        "senhas_diferentes": 'As senhas não coincidem.',
        "senha_curta": 'A senha precisa ter pelo menos {} caracteres.',
        "codigo_titulo": 'Confirme o seu e-mail',
        "codigo_enviado": 'Enviamos um código para **{}**. Ele chega em alguns minutos; veja também a caixa de spam. Se o endereço estiver errado, clique em Voltar e crie a conta de novo.',
        "confirmar_email": 'Confirme o e-mail',
        "emails_diferentes": "Os e-mails não coincidem.",
        "codigo": 'Código',
        "codigo_confirmar": 'Confirmar',
        "codigo_reenviar": 'Reenviar código',
        "codigo_reenviado": 'Código reenviado.',
        "codigo_invalido": 'Código errado ou vencido. Confira ou peça outro.',
        "codigo_ja_tem_conta": 'Se este e-mail já tem conta, o código não vem: volte e use «Entrar» ou «Esqueci minha senha».',
        "voltar": 'Voltar',
        "esqueci": 'Esqueci minha senha',
        "voltar_site": '← Página inicial',
        "esqueci_titulo": 'Criar uma senha nova',
        "esqueci_intro": 'Digite o e-mail da sua conta. Enviaremos um código para você criar uma senha nova.',
        "enviar_codigo": 'Enviar código',
        "esqueci_enviado": 'Se houver uma conta com **{}**, enviamos um código para ela. Ele chega em alguns minutos; veja também a caixa de spam.',
        "senha_nova": 'Senha nova (mínimo de {} caracteres)',
        "salvar_senha": 'Salvar e entrar',
        "email_invalido": 'Este e-mail não é válido.',
        "muitos_envios": 'Muitos pedidos seguidos. Espere alguns minutos e tente de novo.',
        "conta_indisponivel": 'Não foi possível acessar as contas agora. Tente de novo em alguns minutos.',
        "conta_erro": 'Não deu certo. Confira os dados e tente de novo.',
        "criar_legenda": "Crie sua conta e faça o teste grátis: 2 perguntas em cada nível, sem cartão.",
        "cadastro_pausado": "No momento não estamos aceitando contas novas. Volte em breve.",
        "experimente": ("_Experimente perguntar: \"O que são as Sefirot — e o que a harmonia delas "
                        "tem a ver com o meu bem-estar?\"_"),
        # Aceite
        "aceite_titulo": "Antes de começar",
        "aceite_intro": (
            "O Mentor é uma **inteligência artificial**, não uma pessoa. As respostas podem conter erros "
            "e não substituem um rabino, um médico, um psicólogo ou outro profissional. "
            "**Por padrão, não gravamos as suas conversas**, mas, para gerar cada resposta, as perguntas são enviadas "
            "a provedores de inteligência artificial nos Estados Unidos.\n\n"
            "Numa pergunta, você pode mencionar a sua religião, saúde, vida familiar ou vida íntima. "
            "A lei chama isso de **dados sensíveis** e exige o seu consentimento específico, abaixo."),
        "aceite_termos": "Li e aceito os [Termos de Uso]({}) e a [Política de Privacidade]({}).",
        "aceite_idade": "Declaro que tenho 18 anos ou mais e moro no Brasil.",
        "aceite_sensiveis": (
            "Consinto que as informações sensíveis que eu escrever (como religião, saúde, vida familiar "
            "ou íntima) sejam tratadas só para gerar as respostas (LGPD, art. 11, I)."),
        "aceite_botao": "Aceitar e começar",
        "aceite_sair": "Não aceito",
        "aceite_rodape": (
            "**Sem os dois consentimentos acima não é possível usar o Mentor**, porque não temos como "
            "impedir que dados sensíveis apareçam numa pergunta. Você pode revogá-los quando quiser, de graça, "
            "em **Revogar consentimento e excluir conta**, dentro do app, ou pelo e-mail {}."),
        "aceite_recusado": "Sem o aceite não é possível usar o Mentor. Se mudar de ideia, é só entrar de novo.",
        "aceite_erro": "Não foi possível registrar ou conferir o seu aceite agora. Tente de novo em alguns minutos.",
        "aceite_exterior": ("Consinto que essas informações sejam enviadas aos provedores de inteligência artificial "
            "nos Estados Unidos, que geram as respostas (LGPD, art. 33, VIII)."),
        "revogar_titulo": "Revogar consentimento e excluir conta",
        "revogar_texto": ("Isto revoga o seu consentimento e **exclui a sua conta, que é a mesma no Mentor e no Parceiro**. "
            "Apagamos na hora a contagem de uso. Fica só o registro do seu aceite, "
            "para provar o consentimento (Política de Privacidade, seção 4). As sugestões já enviadas podem ser "
            "excluídas a pedido, pelo e-mail de contato.\n\n"
            "Se você tem um plano pago, cancele também a assinatura na Kiwify: excluir a conta não cancela a cobrança."),
        "revogar_confirmar": "Entendi que a minha conta será excluída nos dois apps.",
        "revogar_botao": "Excluir minha conta",
        "conta_excluida": "Sua conta foi excluída e o seu consentimento, revogado. Se quiser voltar, é só criar uma conta nova.",
        "feedback_aviso": "Ao avaliar, a pergunta e a resposta vão junto com a avaliação, e nós as lemos para melhorar o serviço.",
        "copiar": "📋 Copiar resposta",
        "copiado": "Resposta copiada.",
        "aviso_copia": "O Mentor não guarda as informações. A cópia é para uso exclusivo do usuário.",
        "sugestao_aviso": "Só o texto da sugestão é enviado, e nós o lemos. Não escreva dados pessoais.",
        # Painel lateral
        "preparando": "Preparando a base de conhecimento…",
        "perguntas_hoje": "Perguntas hoje: {}/{}",
        "como_funciona_titulo": "📌 Como o Mentor funciona",
        "como_funciona": (
            "As respostas seguem as Sefirot — manifestações de D'us, matéria-prima de "
            "tudo o que existe. Cada resposta busca a essência do problema e a harmonia "
            "das suas Sefirot: assim se desenvolvem, juntos, o raciocínio e o lado "
            "espiritual. Quanto mais se entende a essência, melhor se resolve o problema."),
        "nivel_titulo": "🎚️ Nível de resposta",
        "nivel_escolha": "Escolha antes de perguntar",
        "nivel_1": "Completo",
        "nivel_2": "Resumido",
        "nivel_3": "Básico",
        "nivel_restam": "{} ({} no mês)",
        "nivel_restam_teste": "{} ({} no teste)",
        "teste_contador": "Teste grátis: {} de {} perguntas",
        "fundamentos_titulo": "✡️ Fundamentos",
        "fundamentos": [
            "Chat baseado na Filosofia Chabad. Respostas segundo o conceito de Sefirot.",
            "A Filosofia Chassídica Chabad é parte integrante da Torá, em cujo paradigma o Espiritual "
            "domina, e dá Forma, ao Material.",
            "A Torá provém da inacessível Sabedoria Divina e contém todo o conhecimento humano.",
            "As Sefirot representam a manifestação de D'us nos mundos espirituais e material.",
            "São os blocos fundamentais de toda a Criação e, também, expressam a natureza de cada indivíduo.",
            "A Mente, que é regida pelo Espiritual, é a origem do Pensamento. Pensamento é o início da "
            "ação. A Mente dirige os Sentimentos.",
            "Quanto mais se entende a essência, melhor se resolve o problema.",
        ],
        "criador_titulo": "💬 Fale com o criador",
        "criador_texto": ("O Mentor está em construção junto com os primeiros usuários. "
                          "Sua sugestão molda o produto."),
        "sugestao_rotulo": "Escreva sua sugestão ou comentário",
        "enviar": "Enviar",
        "escreva_algo": "Escreva algo antes de enviar.",
        "sugestao_ok": "Recebido — obrigado! Cada sugestão é lida pessoalmente.",
        "sugestao_falhou": "Não consegui enviar a sua sugestão agora. Tente de novo em alguns minutos.",
        "limpar": "Limpar conversa",
        # Histórico guardado (com consentimento, 2026-11-13)
        "hist_titulo": "🗂️ Minhas consultas",
        "hist_resumo": "Guarde suas consultas para revê-las e continuar a conversa depois. Começa desligado.",
        "hist_lembrar": "Lembrar minhas consultas",
        "hist_agora_nao": "Agora não",
        "hist_mais": "Mais consultas e desligar",
        "hist_explicacao": (
            "Com **Lembrar minhas consultas** ligado, guardamos suas perguntas e respostas para "
            "você consultá-las depois e continuar a conversa a partir delas. Elas podem conter "
            "informações pessoais, como fé, saúde e vida familiar. Elas ficam guardadas na sua conta "
            "e, no app, só você tem acesso a elas. Não as lemos, a não ser que você as envie numa "
            "avaliação ou peça ajuda, ou por obrigação legal. Você pode desligar "
            "quando quiser, e desligar apaga tudo. Detalhes na [Política de Privacidade]({})."),
        "hist_concordo": "Concordo, lembrar minhas consultas",
        "hist_ligado": "Ligado desde {}. Novas consultas são guardadas.",
        "hist_vazio": "Nenhuma consulta guardada ainda.",
        "hist_abrir_ajuda": "Abrir esta consulta na conversa, para continuar a partir dela",
        "hist_confirmar": "Entendo que todas as minhas consultas guardadas serão apagadas",
        "hist_desligar": "Desligar e apagar tudo",
        "hist_apagado": "Histórico apagado. Nada mais será guardado.",
        "hist_erro": "O histórico está indisponível agora. A conversa continua normalmente.",
        # Conversa
        "selo_ia": "Assistente Virtual de IA",
        "cabecalho": "Pergunte algo à luz da Filosofia Chabad.",
        "classificacao_fontes": "Classificação e fontes",
        "rot_nivel": "Nível de resposta",
        "rot_lacuna": "Lacuna",
        "rot_sefirot": "Sefirot",
        "rot_entidades": "Entidades",
        "rot_temas": "Temas",
        "rot_justificativa": "Justificativa",
        "rot_relacoes": "Relações estruturais do grafo",
        "rot_trechos": "Trechos consultados",
        "rel_governa": "governa",
        "feedback_faltou": "O que faltou nesta resposta?",
        "boas_vindas": (
            "**Bem-vindo ao Mentor.** 👋\n\n"
            "Faça qualquer pergunta sobre conduta, propósito ou dúvidas existenciais. "
            "A resposta seguirá as Sefirot — as manifestações de D'us que formam tudo "
            "o que existe, inclusive você — e buscará a essência do problema. Porque "
            "quanto mais se entende a essência, melhor se resolve."),
        "sugestoes_legenda": "Não sabe por onde começar? Toque em uma destas:",
        "perguntas_sugeridas": [
            "O que são as Sefirot e como a harmonia delas melhora meu bem-estar?",
            "Por que procrastino, mesmo sabendo o que devo fazer?",
            "Como lidar com a ansiedade sobre o futuro?",
            "Qual é o sentido do meu trabalho?",
        ],
        "placeholders": [
            "O que é Sefirot? Como Sefirot podem ajudar a melhorar meu desempenho nos estudos?",
            "Como harmonizar minhas Sefirot para ter mais bem-estar?",
            "Por que procrastino, mesmo sabendo o que devo fazer?",
            "Como lidar com uma mágoa antiga?",
        ],
        "consultando": "Consultando as Sefirot...",
        "limite_atingido": "Você atingiu o limite de {} perguntas de hoje. Volte amanhã para continuar.",
        "limite_mes_nivel": ("Você usou as {} perguntas do nível {} deste mês. Escolha outro nível no "
                             "painel ou aguarde o dia 1º, quando a cota renova."),
        "limite_teste_nivel": ("Você usou as {} perguntas de teste do nível {}. Experimente outro nível "
                               "no painel."),
        "teste_fim": "Seu teste grátis terminou. Gostou? [Assine para continuar]({}).",
        "limite_erro": ("Não foi possível verificar seu limite de perguntas agora (instabilidade "
                        "temporária). Tente novamente em alguns instantes."),
        "teto_atingido": ("O limite diário de uso deste app já foi atingido. Volte amanhã ou entre em "
                          "contato pelo e-mail {}."),
        "erro_geracao": "Não consegui gerar uma resposta agora. Tente novamente em alguns instantes.",
    },
    "en": {
        "lema": "Answers in the light of the Sefirot.",
        "apresentacao": (
            "Some questions the internet can't answer: about conduct, purpose and existential "
            "doubts. Mentor answers according to the Kabbalistic concept of the Sefirot, the forces that "
            "Kabbalah describes at the origin of everything that exists. Grounded in Chabad "
            "Philosophy, an integral part of the Torah, it looks for the root of the question, not "
            "just the surface. And each answer develops, at the same time, your reasoning and "
            "your spiritual side."),
        "beneficios": (
            "✓ Answers according to the Sefirot on conduct, behavior and existential doubts\n\n"
            "✓ Reflection on personal and spiritual balance, in the light of your Sefirot\n\n"
            "✓ Choose how deep the answer goes — and try it for free"),
        "aba_criar": "Create free account",
        "aba_entrar": "Sign in",
        "senha": "Password",
        "entrar": "Sign in",
        "email": 'Email',
        "login_errado": 'Incorrect email or password.',
        "nova_senha": 'Choose a password (at least {} characters)',
        "confirmar_senha": 'Confirm the password',
        "criar_botao": 'Create account',
        "preencha": 'Fill in email and password.',
        "senhas_diferentes": "The passwords don't match.",
        "senha_curta": 'The password must have at least {} characters.',
        "codigo_titulo": 'Confirm your email',
        "codigo_enviado": 'We sent a code to **{}**. It arrives within a few minutes; check your spam folder too. If the address is wrong, click Back and create the account again.',
        "confirmar_email": 'Confirm the email',
        "emails_diferentes": "The emails don't match.",
        "codigo": 'Code',
        "codigo_confirmar": 'Confirm',
        "codigo_reenviar": 'Resend code',
        "codigo_reenviado": 'Code resent.',
        "codigo_invalido": 'Wrong or expired code. Check it or ask for another one.',
        "codigo_ja_tem_conta": 'If this email already has an account, no code will come: go back and use “Sign in” or “I forgot my password”.',
        "voltar": 'Back',
        "esqueci": 'I forgot my password',
        "voltar_site": '← Home page',
        "esqueci_titulo": 'Create a new password',
        "esqueci_intro": "Enter your account's email. We will send you a code to create a new password.",
        "enviar_codigo": 'Send code',
        "esqueci_enviado": 'If there is an account with **{}**, we sent a code to it. It arrives within a few minutes; check your spam folder too.',
        "senha_nova": 'New password (at least {} characters)',
        "salvar_senha": 'Save and sign in',
        "email_invalido": 'This email is not valid.',
        "muitos_envios": 'Too many requests in a row. Wait a few minutes and try again.',
        "conta_indisponivel": "We couldn't reach the accounts right now. Please try again in a few minutes.",
        "conta_erro": "That didn't work. Check the details and try again.",
        "criar_legenda": "Create your account and take the free trial: 2 questions at each level, no card needed.",
        "cadastro_pausado": "We are not accepting new accounts right now. Please check back soon.",
        "experimente": ("_Try asking: \"What are the Sefirot — and what does their harmony have to do "
                        "with my well-being?\"_"),
        "aceite_titulo": "Before you start",
        "aceite_intro": (
            "Mentor is an **artificial intelligence**, not a person. Its answers may contain mistakes "
            "and do not replace a rabbi, a doctor, a psychologist or any other professional. "
            "**By default, we do not store your conversations**, but to generate each answer the questions are sent "
            "to artificial intelligence providers in the United States.\n\n"
            "In a question you may mention your religion, health, family life or intimate life. "
            "Brazilian law calls this **sensitive data** and requires your specific consent, below."),
        "aceite_termos": "I have read and accept the [Terms of Use]({}) and the [Privacy Policy]({}) (in Portuguese).",
        "aceite_idade": "I declare that I am 18 or older and live in Brazil.",
        "aceite_sensiveis": (
            "I consent to the sensitive information I write (such as religion, health, family or intimate "
            "life) being processed only to generate the answers (LGPD, art. 11, I)."),
        "aceite_botao": "Accept and start",
        "aceite_sair": "I do not accept",
        "aceite_rodape": (
            "**Without the two consents above you cannot use Mentor**, because we cannot prevent "
            "sensitive data from appearing in a question. You may withdraw them at any time, free of charge, "
            "under **Withdraw consent and delete account**, inside the app, or by e-mail at {}."),
        "aceite_recusado": "Without acceptance you cannot use Mentor. If you change your mind, just sign in again.",
        "aceite_erro": "We couldn't record or check your acceptance right now. Please try again in a few minutes.",
        "aceite_exterior": ("I consent to this information being sent to the artificial intelligence providers in "
            "the United States that generate the answers (LGPD, art. 33, VIII)."),
        "revogar_titulo": "Withdraw consent and delete account",
        "revogar_texto": ("This withdraws your consent and **deletes your account, which is the same for Mentor and Parceiro**. "
            "We immediately erase your usage count. Only the record of your acceptance remains, "
            "as proof of consent (Privacy Policy, section 4). Suggestions you already sent can be deleted on "
            "request, by e-mail.\n\n"
            "If you have a paid plan, also cancel the subscription at Kiwify: deleting the account does not stop billing."),
        "revogar_confirmar": "I understand my account will be deleted in both apps.",
        "revogar_botao": "Delete my account",
        "conta_excluida": "Your account has been deleted and your consent withdrawn. To come back, just create a new account.",
        "feedback_aviso": "When you rate, the question and the answer are sent with your rating, and we read them to improve the service.",
        "copiar": "📋 Copy answer",
        "copiado": "Answer copied.",
        "aviso_copia": "The Mentor does not store this information. The copy is for the user's exclusive use.",
        "sugestao_aviso": "Only the text of your suggestion is sent, and we read it. Do not write personal data.",
        "preparando": "Preparing the knowledge base…",
        "perguntas_hoje": "Questions today: {}/{}",
        "como_funciona_titulo": "📌 How Mentor works",
        "como_funciona": (
            "The answers follow the Sefirot — manifestations of G-d, the raw material of "
            "everything that exists. Each answer seeks the essence of the problem and the "
            "harmony of your Sefirot: this is how reasoning and the spiritual side develop "
            "together. The better you understand the essence, the better you solve the problem."),
        "nivel_titulo": "🎚️ Answer level",
        "nivel_escolha": "Choose before asking",
        "nivel_1": "Complete",
        "nivel_2": "Summary",
        "nivel_3": "Basic",
        "nivel_restam": "{} ({} left this month)",
        "nivel_restam_teste": "{} ({} left in the trial)",
        "teste_contador": "Free trial: {} of {} questions",
        "fundamentos_titulo": "✡️ Foundations",
        "fundamentos": [
            "Chat based on Chabad Philosophy. Answers according to the concept of Sefirot.",
            "Chabad Chassidic Philosophy is an integral part of the Torah, in whose paradigm the "
            "Spiritual rules over, and gives Form to, the Material.",
            "The Torah comes from the inaccessible Divine Wisdom and contains all human knowledge.",
            "The Sefirot represent the manifestation of G-d in the spiritual and material worlds.",
            "They are the fundamental building blocks of all Creation and also express the nature "
            "of each individual.",
            "The Mind, which is ruled by the Spiritual, is the origin of Thought. Thought is the "
            "beginning of action. The Mind directs the Feelings.",
            "The better you understand the essence, the better you solve the problem.",
        ],
        "criador_titulo": "💬 Talk to the creator",
        "criador_texto": "Mentor is being built together with its first users. Your suggestion shapes the product.",
        "sugestao_rotulo": "Write your suggestion or comment",
        "enviar": "Send",
        "escreva_algo": "Write something before sending.",
        "sugestao_ok": "Received — thank you! Every suggestion is read personally.",
        "sugestao_falhou": "I couldn't send your suggestion right now. Please try again in a few minutes.",
        "limpar": "Clear conversation",
        # Saved history (with consent, 2026-11-13)
        "hist_titulo": "🗂️ My consultations",
        "hist_resumo": "Save your consultations to review them and continue the conversation later. Off by default.",
        "hist_lembrar": "Remember my consultations",
        "hist_agora_nao": "Not now",
        "hist_mais": "More consultations and turn off",
        "hist_explicacao": (
            "With **Remember my consultations** on, we save your questions and answers so you can "
            "look at them later and continue the conversation from them. They may contain personal "
            "information, such as faith, health and family life. They are stored in your account "
            "and, in the app, only you have access to them. We do not read them, unless you send "
            "them in a rating or ask for help, or when required by law. You can "
            "turn it off at any time, and turning it off deletes everything. Details in the "
            "[Privacy Policy]({})."),
        "hist_concordo": "I agree, remember my consultations",
        "hist_ligado": "On since {}. New consultations are saved.",
        "hist_vazio": "No saved consultations yet.",
        "hist_abrir_ajuda": "Open this consultation in the conversation, to continue from it",
        "hist_confirmar": "I understand that all my saved consultations will be deleted",
        "hist_desligar": "Turn off and delete everything",
        "hist_apagado": "History deleted. Nothing else will be saved.",
        "hist_erro": "History is unavailable right now. The conversation continues normally.",
        "selo_ia": "AI Virtual Assistant",
        "cabecalho": "Ask something in the light of Chabad Philosophy.",
        "classificacao_fontes": "Classification and sources",
        "rot_nivel": "Answer level",
        "rot_lacuna": "Gap",
        "rot_sefirot": "Sefirot",
        "rot_entidades": "Entities",
        "rot_temas": "Themes",
        "rot_justificativa": "Rationale",
        "rot_relacoes": "Structural relations in the graph",
        "rot_trechos": "Passages consulted",
        "rel_governa": "governs",
        "feedback_faltou": "What was missing from this answer?",
        "boas_vindas": (
            "**Welcome to Mentor.** 👋\n\n"
            "Ask any question about conduct, purpose or existential doubts. The answer will "
            "follow the Sefirot — the manifestations of G-d that form everything that exists, "
            "including you — and will seek the essence of the problem. Because the better you "
            "understand the essence, the better you solve it."),
        "sugestoes_legenda": "Not sure where to start? Tap one of these:",
        "perguntas_sugeridas": [
            "What are the Sefirot and how does their harmony improve my well-being?",
            "Why do I procrastinate, even when I know what I should do?",
            "How do I deal with anxiety about the future?",
            "What is the meaning of my work?",
        ],
        "placeholders": [
            "What are the Sefirot? How can the Sefirot help me do better in my studies?",
            "How can I harmonize my Sefirot to feel better?",
            "Why do I procrastinate, even when I know what I should do?",
            "How do I deal with an old hurt?",
        ],
        "consultando": "Consulting the Sefirot...",
        "limite_atingido": "You have reached today's limit of {} questions. Come back tomorrow to continue.",
        "limite_mes_nivel": ("You have used this month's {} questions at the {} level. Choose another level "
                             "in the panel or wait for the 1st, when your quota renews."),
        "limite_teste_nivel": ("You have used the {} trial questions at the {} level. Try another level "
                               "in the panel."),
        "teste_fim": "Your free trial has ended. Did you like it? [Subscribe to continue]({}).",
        "limite_erro": ("We couldn't check your question limit right now (temporary instability). "
                        "Please try again in a moment."),
        "teto_atingido": ("This app's daily usage limit has been reached. Come back tomorrow or contact "
                          "us at {}."),
        "erro_geracao": "I couldn't generate an answer right now. Please try again in a moment.",
    },
    "es": {
        "lema": "Respuestas a la luz de las Sefirot.",
        "apresentacao": (
            "Hay preguntas que internet no responde: sobre conducta, propósito y dudas "
            "existenciales. El Mentor responde según el concepto cabalístico de las Sefirot, las fuerzas que "
            "la Cabalá describe en el origen de todo lo que existe. Basado en la "
            "Filosofía Jabad, parte integrante de la Torá, busca la raíz de la cuestión, no solo "
            "la superficie. Y cada respuesta desarrolla, al mismo tiempo, tu razonamiento y tu "
            "lado espiritual."),
        "beneficios": (
            "✓ Respuestas según las Sefirot sobre conducta, comportamiento y dudas existenciales\n\n"
            "✓ Reflexión sobre el equilibrio personal y espiritual, a la luz de tus Sefirot\n\n"
            "✓ Elige la profundidad de la respuesta — y pruébalo gratis"),
        "aba_criar": "Crear cuenta gratis",
        "aba_entrar": "Entrar",
        "senha": "Contraseña",
        "entrar": "Entrar",
        "email": 'Correo electrónico',
        "login_errado": 'Correo o contraseña incorrectos.',
        "nova_senha": 'Elige una contraseña (mínimo {} caracteres)',
        "confirmar_senha": 'Confirma la contraseña',
        "criar_botao": 'Crear cuenta',
        "preencha": 'Completa correo y contraseña.',
        "senhas_diferentes": 'Las contraseñas no coinciden.',
        "senha_curta": 'La contraseña debe tener al menos {} caracteres.',
        "codigo_titulo": 'Confirma tu correo',
        "codigo_enviado": 'Enviamos un código a **{}**. Llega en unos minutos; revisa también la carpeta de spam. Si la dirección está mal, haz clic en Volver y crea la cuenta de nuevo.',
        "confirmar_email": 'Confirma el correo',
        "emails_diferentes": "Los correos no coinciden.",
        "codigo": 'Código',
        "codigo_confirmar": 'Confirmar',
        "codigo_reenviar": 'Reenviar código',
        "codigo_reenviado": 'Código reenviado.',
        "codigo_invalido": 'Código incorrecto o vencido. Revísalo o pide otro.',
        "codigo_ja_tem_conta": 'Si este correo ya tiene cuenta, el código no llega: vuelve y usa «Entrar» u «Olvidé mi contraseña».',
        "voltar": 'Volver',
        "esqueci": 'Olvidé mi contraseña',
        "voltar_site": '← Página de inicio',
        "esqueci_titulo": 'Crear una contraseña nueva',
        "esqueci_intro": 'Escribe el correo de tu cuenta. Te enviaremos un código para crear una contraseña nueva.',
        "enviar_codigo": 'Enviar código',
        "esqueci_enviado": 'Si hay una cuenta con **{}**, le enviamos un código. Llega en unos minutos; revisa también la carpeta de spam.',
        "senha_nova": 'Contraseña nueva (mínimo {} caracteres)',
        "salvar_senha": 'Guardar y entrar',
        "email_invalido": 'Este correo no es válido.',
        "muitos_envios": 'Demasiados pedidos seguidos. Espera unos minutos e inténtalo de nuevo.',
        "conta_indisponivel": 'No pudimos acceder a las cuentas ahora. Inténtalo de nuevo en unos minutos.',
        "conta_erro": 'No funcionó. Revisa los datos e inténtalo de nuevo.',
        "criar_legenda": "Crea tu cuenta y haz la prueba gratis: 2 preguntas en cada nivel, sin tarjeta.",
        "cadastro_pausado": "Por el momento no estamos aceptando cuentas nuevas. Vuelve pronto.",
        "experimente": ("_Prueba a preguntar: \"¿Qué son las Sefirot — y qué tiene que ver su armonía "
                        "con mi bienestar?\"_"),
        "aceite_titulo": "Antes de empezar",
        "aceite_intro": (
            "El Mentor es una **inteligencia artificial**, no una persona. Las respuestas pueden contener "
            "errores y no reemplazan a un rabino, un médico, un psicólogo ni a otro profesional. "
            "**Por defecto, no guardamos tus conversaciones**, pero, para generar cada respuesta, las preguntas se envían "
            "a proveedores de inteligencia artificial en los Estados Unidos.\n\n"
            "En una pregunta puedes mencionar tu religión, salud, vida familiar o vida íntima. "
            "La ley brasileña llama a esto **datos sensibles** y exige tu consentimiento específico, abajo."),
        "aceite_termos": "Leí y acepto los [Términos de Uso]({}) y la [Política de Privacidad]({}) (en portugués).",
        "aceite_idade": "Declaro que tengo 18 años o más y vivo en Brasil.",
        "aceite_sensiveis": (
            "Consiento que la información sensible que escriba (como religión, salud, vida familiar o "
            "íntima) se trate solo para generar las respuestas (LGPD, art. 11, I)."),
        "aceite_botao": "Aceptar y empezar",
        "aceite_sair": "No acepto",
        "aceite_rodape": (
            "**Sin los dos consentimientos de arriba no es posible usar el Mentor**, porque no podemos "
            "impedir que aparezcan datos sensibles en una pregunta. Puedes revocarlos cuando quieras, gratis, "
            "en **Revocar consentimiento y eliminar cuenta**, dentro de la app, o por el correo {}."),
        "aceite_recusado": "Sin la aceptación no es posible usar el Mentor. Si cambias de idea, solo vuelve a entrar.",
        "aceite_erro": "No pudimos registrar ni verificar tu aceptación ahora. Inténtalo de nuevo en unos minutos.",
        "aceite_exterior": ("Consiento que esta información se envíe a los proveedores de inteligencia artificial "
            "en los Estados Unidos que generan las respuestas (LGPD, art. 33, VIII)."),
        "revogar_titulo": "Revocar consentimiento y eliminar cuenta",
        "revogar_texto": ("Esto revoca tu consentimiento y **elimina tu cuenta, que es la misma en el Mentor y en el Parceiro**. "
            "Borramos de inmediato el conteo de uso. Solo queda el registro de tu aceptación, "
            "como prueba del consentimiento (Política de Privacidad, sección 4). Las sugerencias ya enviadas se pueden "
            "eliminar a pedido, por correo.\n\n"
            "Si tienes un plan de pago, cancela también la suscripción en Kiwify: eliminar la cuenta no cancela el cobro."),
        "revogar_confirmar": "Entiendo que mi cuenta se eliminará en las dos apps.",
        "revogar_botao": "Eliminar mi cuenta",
        "conta_excluida": "Tu cuenta fue eliminada y tu consentimiento, revocado. Para volver, solo crea una cuenta nueva.",
        "feedback_aviso": "Al calificar, la pregunta y la respuesta se envían con tu calificación, y las leemos para mejorar el servicio.",
        "copiar": "📋 Copiar respuesta",
        "copiado": "Respuesta copiada.",
        "aviso_copia": "El Mentor no guarda la información. La copia es para uso exclusivo del usuario.",
        "sugestao_aviso": "Solo se envía el texto de la sugerencia, y lo leemos. No escribas datos personales.",
        "preparando": "Preparando la base de conocimiento…",
        "perguntas_hoje": "Preguntas hoy: {}/{}",
        "como_funciona_titulo": "📌 Cómo funciona el Mentor",
        "como_funciona": (
            "Las respuestas siguen las Sefirot — manifestaciones de Di-s, materia prima de todo "
            "lo que existe. Cada respuesta busca la esencia del problema y la armonía de tus "
            "Sefirot: así se desarrollan, juntos, el razonamiento y el lado espiritual. Cuanto "
            "mejor se entiende la esencia, mejor se resuelve el problema."),
        "nivel_titulo": "🎚️ Nivel de respuesta",
        "nivel_escolha": "Elige antes de preguntar",
        "nivel_1": "Completo",
        "nivel_2": "Resumido",
        "nivel_3": "Básico",
        "nivel_restam": "{} ({} este mes)",
        "nivel_restam_teste": "{} ({} en la prueba)",
        "teste_contador": "Prueba gratis: {} de {} preguntas",
        "fundamentos_titulo": "✡️ Fundamentos",
        "fundamentos": [
            "Chat basado en la Filosofía Jabad. Respuestas según el concepto de Sefirot.",
            "La Filosofía Jasídica Jabad es parte integrante de la Torá, en cuyo paradigma lo "
            "Espiritual domina, y da Forma, a lo Material.",
            "La Torá proviene de la inaccesible Sabiduría Divina y contiene todo el conocimiento humano.",
            "Las Sefirot representan la manifestación de Di-s en los mundos espirituales y material.",
            "Son los bloques fundamentales de toda la Creación y también expresan la naturaleza "
            "de cada individuo.",
            "La Mente, que está regida por lo Espiritual, es el origen del Pensamiento. El "
            "Pensamiento es el inicio de la acción. La Mente dirige los Sentimientos.",
            "Cuanto mejor se entiende la esencia, mejor se resuelve el problema.",
        ],
        "criador_titulo": "💬 Habla con el creador",
        "criador_texto": ("El Mentor se está construyendo junto con sus primeros usuarios. "
                          "Tu sugerencia da forma al producto."),
        "sugestao_rotulo": "Escribe tu sugerencia o comentario",
        "enviar": "Enviar",
        "escreva_algo": "Escribe algo antes de enviar.",
        "sugestao_ok": "Recibido — ¡gracias! Cada sugerencia se lee personalmente.",
        "sugestao_falhou": "No pude enviar tu sugerencia ahora. Inténtalo de nuevo en unos minutos.",
        "limpar": "Borrar conversación",
        # Historial guardado (con consentimiento, 2026-11-13)
        "hist_titulo": "🗂️ Mis consultas",
        "hist_resumo": "Guarda tus consultas para revisarlas y continuar la conversación después. Viene desactivado.",
        "hist_lembrar": "Recordar mis consultas",
        "hist_agora_nao": "Ahora no",
        "hist_mais": "Más consultas y desactivar",
        "hist_explicacao": (
            "Con **Recordar mis consultas** activado, guardamos tus preguntas y respuestas para que "
            "puedas verlas después y continuar la conversación a partir de ellas. Pueden contener "
            "información personal, como fe, salud y vida familiar. Quedan guardadas en tu cuenta "
            "y, en la app, solo tú tienes acceso a ellas. No las leemos, salvo que las envíes en "
            "una valoración o pidas ayuda, o por obligación legal. Puedes "
            "desactivarlo cuando quieras, y desactivarlo borra todo. Detalles en la "
            "[Política de Privacidad]({})."),
        "hist_concordo": "Acepto, recordar mis consultas",
        "hist_ligado": "Activado desde {}. Las nuevas consultas se guardan.",
        "hist_vazio": "Todavía no hay consultas guardadas.",
        "hist_abrir_ajuda": "Abrir esta consulta en la conversación, para continuar desde ella",
        "hist_confirmar": "Entiendo que se borrarán todas mis consultas guardadas",
        "hist_desligar": "Desactivar y borrar todo",
        "hist_apagado": "Historial borrado. No se guardará nada más.",
        "hist_erro": "El historial no está disponible ahora. La conversación sigue normalmente.",
        "selo_ia": "Asistente Virtual de IA",
        "cabecalho": "Pregunta algo a la luz de la Filosofía Jabad.",
        "classificacao_fontes": "Clasificación y fuentes",
        "rot_nivel": "Nivel de respuesta",
        "rot_lacuna": "Laguna",
        "rot_sefirot": "Sefirot",
        "rot_entidades": "Entidades",
        "rot_temas": "Temas",
        "rot_justificativa": "Justificación",
        "rot_relacoes": "Relaciones estructurales del grafo",
        "rot_trechos": "Fragmentos consultados",
        "rel_governa": "gobierna",
        "feedback_faltou": "¿Qué le faltó a esta respuesta?",
        "boas_vindas": (
            "**Bienvenido al Mentor.** 👋\n\n"
            "Haz cualquier pregunta sobre conducta, propósito o dudas existenciales. La respuesta "
            "seguirá las Sefirot — las manifestaciones de Di-s que forman todo lo que existe, "
            "incluso tú — y buscará la esencia del problema. Porque cuanto mejor se entiende la "
            "esencia, mejor se resuelve."),
        "sugestoes_legenda": "¿No sabes por dónde empezar? Toca una de estas:",
        "perguntas_sugeridas": [
            "¿Qué son las Sefirot y cómo su armonía mejora mi bienestar?",
            "¿Por qué postergo las cosas, aun sabiendo lo que debo hacer?",
            "¿Cómo lidiar con la ansiedad por el futuro?",
            "¿Cuál es el sentido de mi trabajo?",
        ],
        "placeholders": [
            "¿Qué son las Sefirot? ¿Cómo pueden ayudarme a rendir mejor en los estudios?",
            "¿Cómo armonizar mis Sefirot para tener más bienestar?",
            "¿Por qué postergo las cosas, aun sabiendo lo que debo hacer?",
            "¿Cómo lidiar con un viejo resentimiento?",
        ],
        "consultando": "Consultando las Sefirot...",
        "limite_atingido": "Llegaste al límite de {} preguntas de hoy. Vuelve mañana para continuar.",
        "limite_mes_nivel": ("Usaste las {} preguntas del nivel {} de este mes. Elige otro nivel en el "
                             "panel o espera al día 1, cuando se renueva tu cuota."),
        "limite_teste_nivel": ("Usaste las {} preguntas de prueba del nivel {}. Prueba otro nivel "
                               "en el panel."),
        "teste_fim": "Tu prueba gratis terminó. ¿Te gustó? [Suscríbete para continuar]({}).",
        "limite_erro": ("No pudimos verificar tu límite de preguntas ahora (inestabilidad temporal). "
                        "Inténtalo de nuevo en unos instantes."),
        "teto_atingido": ("Se alcanzó el límite diario de uso de esta app. Vuelve mañana o escríbenos "
                          "a {}."),
        "erro_geracao": "No pude generar una respuesta ahora. Inténtalo de nuevo en unos instantes.",
    },
}

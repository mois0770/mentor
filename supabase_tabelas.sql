-- Tabelas do projeto Supabase compartilhado pelo Mentor e pelo Parceiro
-- (2026-11-08). Rodar uma vez, inteiro, no SQL Editor de um projeto novo.
-- As contas (e-mail e senha) ficam no Supabase Auth, que não precisa de tabela.
-- Todas com RLS ligado e sem políticas: só a chave service_role (nos Secrets
-- dos apps) lê e grava.

-- Teto de gasto diário do Mentor na OpenRouter (backend/limites.py).
create table uso_diario (
    data date primary key,
    custo_acumulado_usd numeric not null default 0,
    ultima_atualizacao timestamptz not null default now()
);
alter table uso_diario enable row level security;

-- Uso por pessoa nos dois apps (coluna app): uma linha por pessoa, dia e nível.
-- Mentor: nível da resposta (1, 2, 3). Parceiro: 0 = mensagens, 1 = conversas
-- começadas (teste).
create table uso (
    app text not null,
    usuario_id text not null,
    data date not null,
    nivel smallint not null default 0,
    quantidade integer not null default 0,
    atualizado_em timestamptz not null default now(),
    primary key (app, usuario_id, data, nivel)
);
alter table uso enable row level security;

-- Aceite dos Termos e da Política, com o consentimento para dados sensíveis.
create table aceites (
    id bigint generated always as identity primary key,
    app text not null,
    usuario_id text not null,
    versao_termos text not null,
    versao_politica text not null,
    maior_e_residente boolean not null,
    consentimento_sensiveis boolean not null,
    lingua text,
    aceito_em timestamptz not null default now()
);
create index on aceites (app, usuario_id);
alter table aceites enable row level security;

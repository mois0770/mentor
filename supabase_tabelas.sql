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

-- Histórico guardado das consultas, só com consentimento (2026-11-13; ver
-- backend/historico.py do Mentor). Uma linha de consentimento por pessoa e app:
-- ligado = true desde alterado_em; desligar apaga as consultas e grava false.
create table historico_consentimento (
    app text not null,
    usuario_id text not null,
    ligado boolean not null,
    alterado_em timestamptz not null default now(),
    primary key (app, usuario_id)
);
alter table historico_consentimento enable row level security;

create table consultas (
    id bigint generated always as identity primary key,
    app text not null,
    usuario_id text not null,
    pergunta text not null,
    resposta text not null,
    nivel smallint,
    dados jsonb,
    criado_em timestamptz not null default now()
);
create index on consultas (app, usuario_id, criado_em desc);
alter table consultas enable row level security;

-- Tamanho do banco, para o resumo de uso do vigia (2026-11-13; vigia/vigia.py
-- compara com os 500 MB do plano grátis). Só a service_role pode chamar.
create or replace function public.tamanho_do_banco() returns bigint
    language sql security definer set search_path = ''
    as $$ select pg_database_size(current_database()) $$;
revoke execute on function public.tamanho_do_banco() from public, anon, authenticated;
grant execute on function public.tamanho_do_banco() to service_role;

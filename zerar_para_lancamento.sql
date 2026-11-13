-- Zerar o Supabase Educador para o lançamento (preparado em 2026-11-13).
-- Apaga os DADOS dos testadores; a estrutura (tabelas, índices, RLS,
-- configuração de e-mail/Resend) continua igual. Vale para o Mentor e o
-- Parceiro juntos, pois os dois usam este mesmo projeto.
--
-- QUANDO: depois do último teste e antes do primeiro cliente.
--
-- ANTES DE RODAR:
--   1. Exportar uma cópia (o plano grátis não tem backup): no Table Editor,
--      abrir cada tabela abaixo e usar "Export → CSV". As consultas dos
--      testadores servem para avaliar o tom depois.
--   2. Termos e Política já em "Versão 1" no site e nos apps (todos aceitam
--      de novo depois disto).
--
-- COMO: SQL Editor do projeto Educador. Rodar primeiro só a PARTE 1 (conferir
-- números), depois só a PARTE 2. A PARTE 2 não tem volta.


-- ===== PARTE 1: conferir o que será apagado (não muda nada) =====
select 'contas (auth.users)'      as tabela, count(*) from auth.users
union all select 'aceites',                  count(*) from public.aceites
union all select 'uso',                      count(*) from public.uso
union all select 'uso_diario',               count(*) from public.uso_diario
union all select 'consultas',                count(*) from public.consultas
union all select 'historico_consentimento',  count(*) from public.historico_consentimento;


-- ===== PARTE 2: apagar (tudo ou nada) =====
begin;

truncate table public.aceites,
               public.uso,
               public.uso_diario,
               public.consultas,
               public.historico_consentimento
    restart identity;

-- Contas de login. Apaga junto (cascade do próprio Supabase) as sessões e
-- identidades. Quem entrar de novo recebe o código por e-mail e a conta é
-- recriada. Inclui a conta do teste de stress (Teste_Stress/conta.txt).
delete from auth.users;

-- Se a cobrança já existir quando isto rodar, apagar as vendas de TESTE da
-- Kiwify (não as reais!), por exemplo:
-- delete from public.assinaturas where <condição das vendas de teste>;

commit;

-- Depois: rodar a PARTE 1 de novo (tudo deve dar 0).

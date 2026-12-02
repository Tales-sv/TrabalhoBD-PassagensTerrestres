CREATE OR REPLACE VIEW public.vw_relatorio_manifesto_passageiros AS
SELECT
    pa.cpf_passageiro,
    pe.nome AS nome_passageiro,
    ca.codigo AS codigo_catalogo,
    origem.nome AS terminal_origem,
    destino.nome AS terminal_destino,
    vi.num_viagem,
    vi.partida,
    vi.placa_veiculo,
    pa.numero_assento,
    ase.classe,
    pa.valor
FROM public.passagem AS pa
JOIN public.pessoa AS pe
    ON pe.cpf = pa.cpf_passageiro
JOIN public.viagem AS vi
    ON vi.codigo_catalogo = pa.codigo_catalogo
   AND vi.num_viagem = pa.num_viagem
JOIN public.catalogo AS ca
    ON ca.codigo = vi.codigo_catalogo
JOIN public.terminal AS origem
    ON origem.sigla = ca.sigla_origem
JOIN public.terminal AS destino
    ON destino.sigla = ca.sigla_destino
JOIN public.assento AS ase
    ON ase.placa_veiculo = vi.placa_veiculo
   AND ase.numero = pa.numero_assento
WHERE pa.status <> 'cancelada';

CREATE OR REPLACE VIEW public.vw_relatorio_ocupacao_frota AS
SELECT
    ve.placa,
    ve.modelo,
    em.nome AS empresa,
    COUNT(DISTINCT ase.numero) AS capacidade,
    COUNT(DISTINCT (vi.codigo_catalogo::text || ':' || vi.num_viagem::text))
        FILTER (WHERE vi.status IN ('programada', 'realizada')) AS viagens_programadas_realizadas
FROM public.veiculo AS ve
JOIN public.empresa AS em
    ON em.cnpj = ve.cnpj_empresa
LEFT JOIN public.assento AS ase
    ON ase.placa_veiculo = ve.placa
LEFT JOIN public.viagem AS vi
    ON vi.placa_veiculo = ve.placa
GROUP BY ve.placa, ve.modelo, em.nome;

CREATE OR REPLACE VIEW public.vw_relatorio_financeiro_trecho AS
SELECT
    ca.codigo AS codigo_catalogo,
    origem.nome AS terminal_origem,
    destino.nome AS terminal_destino,
    COUNT(*) AS bilhetes_vendidos,
    SUM(pa.valor) AS receita_total
FROM public.catalogo AS ca
JOIN public.terminal AS origem
    ON origem.sigla = ca.sigla_origem
JOIN public.terminal AS destino
    ON destino.sigla = ca.sigla_destino
JOIN public.viagem AS vi
    ON vi.codigo_catalogo = ca.codigo
JOIN public.passagem AS pa
    ON pa.codigo_catalogo = vi.codigo_catalogo
   AND pa.num_viagem = vi.num_viagem
WHERE pa.status <> 'cancelada'
GROUP BY ca.codigo, origem.nome, destino.nome;

CREATE OR REPLACE FUNCTION public.relatorio_trechos_having(p_limite numeric)
RETURNS SETOF public.vw_relatorio_financeiro_trecho
LANGUAGE sql
STABLE
AS $$
    SELECT
        ca.codigo AS codigo_catalogo,
        origem.nome AS terminal_origem,
        destino.nome AS terminal_destino,
        COUNT(*) AS bilhetes_vendidos,
        SUM(pa.valor) AS receita_total
    FROM public.catalogo AS ca
    JOIN public.terminal AS origem
        ON origem.sigla = ca.sigla_origem
    JOIN public.terminal AS destino
        ON destino.sigla = ca.sigla_destino
    JOIN public.viagem AS vi
        ON vi.codigo_catalogo = ca.codigo
    JOIN public.passagem AS pa
        ON pa.codigo_catalogo = vi.codigo_catalogo
       AND pa.num_viagem = vi.num_viagem
    WHERE pa.status <> 'cancelada'
    GROUP BY ca.codigo, origem.nome, destino.nome
    HAVING SUM(pa.valor) > p_limite;
$$;

CREATE OR REPLACE VIEW public.vw_relatorio_compras_acima_ticket_medio AS
SELECT vc.*
FROM public.vw_compra AS vc
WHERE vc.valor_total > (
    SELECT AVG(valor_total)
    FROM public.vw_compra
    WHERE valor_total > 0
);

GRANT SELECT ON
    public.vw_relatorio_manifesto_passageiros,
    public.vw_relatorio_ocupacao_frota,
    public.vw_relatorio_financeiro_trecho,
    public.vw_relatorio_compras_acima_ticket_medio
TO anon, authenticated;

GRANT EXECUTE ON FUNCTION public.relatorio_trechos_having(numeric)
TO anon, authenticated;

-- ============================================================================
-- PROTOTIPO FUNCIONAL: SISTEMA DE CONSULTA ESPAÇO-TEMPORAL DE LOGRADOUROS
-- Projeto Pauliceia 2.0 - TCC Thomas Lincoln Victor da Silva
-- Solução: Arquitetura Relacional Otimizada com PostgreSQL + PostGIS
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;


-- Tabela de logradouros
CREATE TABLE IF NOT EXISTS logradouros(
    id TEXT PRIMARY KEY,
    nome_atual VARCHAR(255) NOT NULL,
    bairro VARCHAR(100),
    distrito VARCHAR(100),
    geom GEOMETRY(LINESTRING, 4326),
    data_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT logradouros_unique_nome UNIQUE(nome_atual, bairro)
);

-- criar indices para otimizar busca
CREATE INDEX idx_logradouros_geom ON logradouros USING GIST(geom);

-- Tabela de histórico nominal
CREATE TABLE IF NOT EXISTS historico_nominal(
    id SERIAL PRIMARY KEY,
    rua_id TEXT NOT NULL,
    nome VARCHAR(255) NOT NULL,
    ano_inicio INTEGER NOT NULL,
    ano_fim INTEGER,
    descricao TEXT,
    fonte VARCHAR(255),
    data_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_rua_id FOREIGN KEY (rua_id) REFERENCES logradouros(id) ON DELETE CASCADE,
    CONSTRAINT check_anos CHECK (ano_inicio <= COALESCE(ano_fim, 9999))
);

-- criar indices para otimizar busca
CREATE INDEX idx_historico_nome ON historico_nominal(nome);
CREATE INDEX idx_historico_rua_id ON historico_nominal(rua_id);
CREATE INDEX idx_historico_periodo ON historico_nominal(ano_inicio, ano_fim);

-- INSERÇÃO DE VALORES EXEMPLO
INSERT INTO logradouros (id, nome_atual, bairro, distrito, geom)
VALUES (
    'rua_15_nov',
    'Rua 15 de Novembro',
    'Sé',
    'Sé',
    ST_GeomFromText('LINESTRING(-46.6333 -23.5489, -46.6335 -23.5495)', 4326)
);
 
INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim, fonte)
VALUES 
    ('rua_15_nov', 'Rua Direita', 1870, 1889, 'Dicionário de Ruas - Prefeitura SP'),
    ('rua_15_nov', 'Rua 15 de Novembro', 1889, NULL, 'Dicionário de Ruas - Prefeitura SP');
 
-- AVENIDA PAULISTA (Avenida Paulista / Avenida da Independência)
INSERT INTO logradouros (id, nome_atual, bairro, distrito, geom)
VALUES (
    'av_paulista',
    'Avenida Paulista',
    'Bela Vista',
    'Consolação',
    ST_GeomFromText('LINESTRING(-46.6560 -23.5614, -46.6582 -23.5580, -46.6612 -23.5545)', 4326)
);
 
INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim, fonte)
VALUES 
    ('av_paulista', 'Estrada do Cambuci', 1870, 1891, 'Mapas Históricos INPE'),
    ('av_paulista', 'Avenida Paulista', 1891, NULL, 'Dicionário de Ruas - Prefeitura SP');
 
-- RUA AUGUSTA
INSERT INTO logradouros (id, nome_atual, bairro, distrito, geom)
VALUES (
    'rua_augusta',
    'Rua Augusta',
    'Consolação',
    'Consolação',
    ST_GeomFromText('LINESTRING(-46.6550 -23.5350, -46.6570 -23.5370)', 4326)
);
 
INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim, fonte)
VALUES 
    ('rua_augusta', 'Rua Augusta', 1875, NULL, 'Dicionário de Ruas - Prefeitura SP');
 
-- RUA LÍBERO BADARÓ
INSERT INTO logradouros (id, nome_atual, bairro, distrito, geom)
VALUES (
    'rua_libero_badaro',
    'Rua Líbero Badaró',
    'Centro',
    'Sé',
    ST_GeomFromText('LINESTRING(-46.6380 -23.5510, -46.6360 -23.5530)', 4326)
);
 
INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim, fonte)
VALUES 
    ('rua_libero_badaro', 'Rua da Assembleia', 1870, 1897, 'Arquivo do Estado'),
    ('rua_libero_badaro', 'Rua Líbero Badaró', 1897, NULL, 'Dicionário de Ruas - Prefeitura SP');
 
-- RUA 7 DE SETEMBRO
INSERT INTO logradouros (id, nome_atual, bairro, distrito, geom)
VALUES (
    'rua_sete_set',
    'Rua Sete de Setembro',
    'Centro',
    'Sé',
    ST_GeomFromText('LINESTRING(-46.6400 -23.5480, -46.6420 -23.5500)', 4326)
);
 
INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim, fonte)
VALUES 
    ('rua_sete_set', 'Rua da Boa Vista', 1870, 1912, 'Mapas Históricos'),
    ('rua_sete_set', 'Rua Sete de Setembro', 1912, NULL, 'Dicionário de Ruas - Prefeitura SP');
 
-- RUA IMPERATRIZ LEOPOLDINA
INSERT INTO logradouros (id, nome_atual, bairro, distrito, geom)
VALUES (
    'rua_imperatriz',
    'Rua Imperatriz Leopoldina',
    'Consolação',
    'Consolação',
    ST_GeomFromText('LINESTRING(-46.6490 -23.5310, -46.6510 -23.5330)', 4326)
);
 
INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim, fonte)
VALUES 
    ('rua_imperatriz', 'Rua do Seminário', 1870, 1905, 'Documentos Históricos'),
    ('rua_imperatriz', 'Rua Imperatriz Leopoldina', 1905, NULL, 'Dicionário de Ruas - Prefeitura SP');

-- ============================================================================
-- Funções de busca
-- ============================================================================

-- Buscar pela cronologia completa
CREATE OR REPLACE FUNCTION buscar_rua_por_nome_historico(p_nome VARCHAR)
RETURNS TABLE (
    rua_id TEXT,
    nome_atual VARCHAR,
    bairro VARCHAR,
    nome_historico VARCHAR,
    ano_inicio INTEGER,
    ano_fim INTEGER,
    fonte VARCHAR,
    geom GEOMETRY
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        l.id,
        l.nome_atual,
        l.bairro,
        h.nome,
        h.ano_inicio,
        h.ano_fim,
        h.fonte,
        l.geom
    FROM logradouros l
    INNER JOIN historico_nominal h ON l.id = h.rua_id
    WHERE h.nome ILIKE '%' || p_nome || '%'
    ORDER BY h.ano_inicio ASC;
END;
$$ LANGUAGE plpgsql;

-- Obter cronologia completa de uma rua
CREATE OR REPLACE FUNCTION cronologia_completa(p_rua_id TEXT)
RETURNS TABLE (
    nome VARCHAR,
    ano_inicio INTEGER,
    ano_fim INTEGER,
    periodo_descritivo TEXT,
    fonte VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        h.nome,
        h.ano_inicio,
        h.ano_fim,
        CASE 
            WHEN h.ano_fim IS NULL THEN h.ano_inicio::TEXT || ' - Atual'
            ELSE h.ano_inicio::TEXT || ' - ' || h.ano_fim::TEXT
        END as periodo_descritivo,
        h.fonte
    FROM historico_nominal h
    WHERE h.rua_id = p_rua_id
    ORDER BY h.ano_inicio ASC;
END;
$$ LANGUAGE plpgsql;

-- Buscar rua por nome em um período específico
CREATE OR REPLACE FUNCTION buscar_rua_em_periodo(p_nome VARCHAR, p_ano INTEGER)
RETURNS TABLE (
    rua_id TEXT,
    nome_na_epoca VARCHAR,
    nome_atual VARCHAR,
    bairro VARCHAR,
    ano_inicio INTEGER,
    ano_fim INTEGER,
    geom GEOMETRY
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        l.id,
        h.nome,
        l.nome_atual,
        l.bairro,
        h.ano_inicio,
        h.ano_fim,
        l.geom
    FROM logradouros l
    INNER JOIN historico_nominal h ON l.id = h.rua_id
    WHERE h.nome ILIKE '%' || p_nome || '%'
    AND p_ano BETWEEN h.ano_inicio AND COALESCE(h.ano_fim, 9999)
    ORDER BY l.nome_atual;
END;
$$ LANGUAGE plpgsql;

-- ============================================================================
-- Exemplos
-- ============================================================================

-- CONSULTA 1: Buscar todas as ruas e seus nomes históricos
-- SELECT l.nome_atual, l.bairro, h.nome, h.ano_inicio, h.ano_fim
-- FROM logradouros l
-- INNER JOIN historico_nominal h ON l.id = h.rua_id
-- ORDER BY l.nome_atual, h.ano_inicio;
 
-- CONSULTA 2: Buscar pela "Rua Direita" (nome histórico)
-- SELECT * FROM buscar_rua_por_nome_historico('Direita');
 
-- CONSULTA 3: Obter cronologia completa da Avenida Paulista
-- SELECT * FROM cronologia_completa('av_paulista');
 
-- CONSULTA 4: Buscar "Estrada do Cambuci" que existia em 1880
-- SELECT * FROM buscar_rua_em_periodo('Estrada', 1880);
 
-- CONSULTA 5: Ruas que sofreram renomeação
-- SELECT 
--     l.nome_atual,
--     l.bairro,
--     COUNT(DISTINCT h.nome) as quantidade_nomes,
--     MIN(h.ano_inicio) as ano_primeiro_nome,
--     MAX(COALESCE(h.ano_fim, YEAR(CURRENT_DATE))) as ano_ultimo_nome
-- FROM logradouros l
-- INNER JOIN historico_nominal h ON l.id = h.rua_id
-- GROUP BY l.id, l.nome_atual, l.bairro
-- HAVING COUNT(DISTINCT h.nome) > 1
-- ORDER BY l.nome_atual;

-- ============================================================================
-- Outras consultas úteis
-- ============================================================================

CREATE OR REPLACE VIEW v_estatisticas_ruas AS
SELECT 
    l.id,
    l.nome_atual,
    l.bairro,
    COUNT(DISTINCT h.nome) as total_nomes_diferentes,
    MIN(h.ano_inicio) as ano_primeiro_nome,
    MAX(COALESCE(h.ano_fim, 2026)) as ano_ultimo_nome,
    MAX(COALESCE(h.ano_fim, 2026)) - MIN(h.ano_inicio) as anos_registrados,
    (SELECT STRING_AGG(nome, ' → ') 
     FROM (SELECT DISTINCT nome, ano_inicio 
           FROM historico_nominal h2 
           WHERE h2.rua_id = l.id 
           ORDER BY ano_inicio) sub) as cronologia_nomes
FROM logradouros l
INNER JOIN historico_nominal h ON l.id = h.rua_id
GROUP BY l.id, l.nome_atual, l.bairro;

-- Consulta para listar toda a base com histórico
CREATE OR REPLACE VIEW v_ruas_com_historico AS
SELECT 
    l.id,
    l.nome_atual,
    l.bairro,
    l.distrito,
    h.nome as nome_historico,
    h.ano_inicio,
    h.ano_fim,
    CASE 
        WHEN h.ano_fim IS NULL THEN h.ano_inicio::TEXT || ' - Atual'
        ELSE h.ano_inicio::TEXT || ' - ' || h.ano_fim::TEXT
    END as periodo,
    h.fonte,
    ST_X(ST_PointN(l.geom, 1)) as longitude_inicio,
    ST_Y(ST_PointN(l.geom, 1)) as latitude_inicio
FROM logradouros l
INNER JOIN historico_nominal h ON l.id = h.rua_id
ORDER BY l.nome_atual, h.ano_inicio;
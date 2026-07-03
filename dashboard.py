import streamlit as st
import psycopg2
from psycopg2.extras import RealDictCursor
import folium
from streamlit_folium import st_folium
import json
import pandas as pd

# ==========================================
# CONFIGURAÇÃO DA PÁGINA
# ==========================================
st.set_page_config(page_title="Pauliceia 2.0 - TCC", layout="wide")
st.title("🗺️ Pauliceia 2.0 - Sistema de Busca Espaço-Temporal")
st.markdown("Interface Gráfica de Validação para a Banca do TCC")

# ==========================================
# CONEXÃO COM O BANCO DE DADOS
# ==========================================
@st.cache_resource
def get_connection():
    return psycopg2.connect(dbname="pauliceia_demo", user="thmas")

conn = get_connection()

# ==========================================
# FUNÇÕES CORE DE BANCO DE DADOS
# ==========================================
def executar_query(sql, params=None):
    """Executa uma consulta com segurança e gerencia cursores"""
    with conn.cursor(cursor_factory=RealDictCursor) as cursor:
        try:
            cursor.execute(sql, params)
            return cursor.fetchall()
        except psycopg2.Error as e:
            st.error(f"Erro no banco de dados: {e}")
            return []

def carregar_todas_ruas():
    return executar_query("SELECT id, nome_atual FROM logradouros ORDER BY nome_atual;")

# ==========================================
# LAYOUT PRINCIPAL: ABAS DE BUSCA
# ==========================================
aba1, aba2, aba3, aba4 = st.tabs([
    "🔍 Nome Histórico", 
    "⏳ Cronologia da Rua", 
    "📅 Filtro por Período", 
    "📊 Estatísticas e Base"
])

# ------------------------------------------
# ABA 1: BUSCA POR NOME HISTÓRICO
# ------------------------------------------
with aba1:
    st.subheader("Buscar Logradouro por Nome Antigo")
    st.caption("Exemplo: Digite 'Direita' para localizar qual é a rua correspondente hoje.")
    
    termo_busca = st.text_input("Digite o nome histórico (completo ou parte):", key="busca_nome")
    
    if termo_busca:
        # 1. Adicionamos o ST_AsText(geom) as coordenadas na query
        sql = "SELECT *, ST_AsGeoJSON(geom) as geometria, ST_AsText(geom) as coordenadas FROM buscar_rua_por_nome_historico(%s);"
        resultados = executar_query(sql, (termo_busca,))
        
        if resultados:
            c1, c2 = st.columns([2, 1])
            with c1:
                m1 = folium.Map(location=[-23.5489, -46.6333], zoom_start=15, tiles="CartoDB positron")
                for row in resultados:
                    if row['geometria']:
                        folium.GeoJson(
                            json.loads(row['geometria']),
                            style_function=lambda x: {'color': '#1E3A8A', 'weight': 6},
                            tooltip=f"<b>Nome Histórico:</b> {row['nome_historico']}<br><b>Nome Atual:</b> {row['nome_atual']}"
                        ).add_to(m1)
                st_folium(m1, width=750, height=450, key="mapa_aba1")
                
            with c2:
                st.success(f"{len(resultados)} registro(s) encontrado(s)!")
                
                # 2. Adicionamos 'coordenadas' aqui no final da lista do DataFrame
                df1 = pd.DataFrame(resultados)[['nome_historico', 'nome_atual', 'bairro', 'ano_inicio', 'ano_fim', 'coordenadas']]
                
                st.dataframe(df1, hide_index=True)

# ------------------------------------------
# ABA 2: CRONOLOGIA COMPLETA
# ------------------------------------------
with aba2:
    st.subheader("Evolução Nominal de um Logradouro")
    lista_ruas = carregar_todas_ruas()
    
    if lista_ruas:
        opcoes_ruas = {r['nome_atual']: r['id'] for r in lista_ruas}
        rua_selecionada = st.selectbox("Selecione uma rua para ver a linha do tempo:", list(opcoes_ruas.keys()))
        
        if rua_selecionada:
            rua_id = opcoes_ruas[rua_selecionada]
            sql = "SELECT * FROM cronologia_completa(%s);"
            cronologia = executar_query(sql, (rua_id,))
            
            if cronologia:
                st.markdown("Linha do Tempo de Nomes")
                for idx, item in enumerate(cronologia):
                    ano_fim_str = item['ano_fim'] if item['ano_fim'] else "Atual"
                    st.markdown(f"**{idx+1}. {item['nome']}** ({item['ano_inicio']} — {ano_fim_str})")
                    st.caption(f"*Fonte:* {item['fonte']}")
                    if idx < len(cronologia) - 1:
                        st.markdown("⬇️")
            else:
                st.info("Nenhum histórico nominal registrado para esta rua.")

# ------------------------------------------
# ABA 3: FILTRO POR PERÍODO
# ------------------------------------------
with aba3:
    st.subheader("Situação da Malha Urbana em um Ano Específico")
    
    c_ano, c_nome = st.columns([1, 2])
    with c_ano:
        ano_alvo = st.number_input("Ano da Análise:", min_value=1800, max_value=2026, value=1880)
    with c_nome:
        nome_filtro = st.text_input("Filtrar por nome (Deixe em branco para ver todas deste ano):", value="")
        
    # 1. Adicionamos o ST_AsText(geom) as coordenadas na consulta SQL da Aba 3
    sql = "SELECT *, ST_AsGeoJSON(geom) as geometria, ST_AsText(geom) as coordenadas FROM buscar_rua_em_periodo(%s, %s);"
    registros_periodo = executar_query(sql, (nome_filtro, ano_alvo))
    
    if registros_periodo:
        col1, col2 = st.columns([2, 1])
        with col1:
            m3 = folium.Map(location=[-23.5489, -46.6333], zoom_start=14, tiles="CartoDB positron")
            for row in registros_periodo:
                if row['geometria']:
                    folium.GeoJson(
                        json.loads(row['geometria']),
                        style_function=lambda x: {'color': '#10B981', 'weight': 5},
                        tooltip=f"<b>Nome na Época ({ano_alvo}):</b> {row['nome_na_epoca']}<br><b>Nome Atual:</b> {row['nome_atual']}"
                    ).add_to(m3)
            st_folium(m3, width=750, height=450, key="mapa_aba3")
            
        with col2:
            st.metric(f"Ruas Ativas em {ano_alvo}", len(registros_periodo))
            
            # 2. Incluímos 'coordenadas' na lista de colunas do DataFrame
            df3 = pd.DataFrame(registros_periodo)[['nome_na_epoca', 'nome_atual', 'bairro', 'ano_inicio', 'ano_fim', 'coordenadas']]
            
            # Opcional: Renomear os cabeçalhos para exibição
            df3_exibicao = df3.rename(columns={
                'nome_na_epoca': f'Nome em {ano_alvo}',
                'nome_atual': 'Nome Atual',
                'bairro': 'Bairro',
                'ano_inicio': 'Início',
                'ano_fim': 'Fim',
                'coordenadas': 'Coordenadas (WKT)'
            })
            
            st.dataframe(df3_exibicao, hide_index=True)
    else:
        st.info(f"Nenhum registro ativo encontrado para os parâmetros informados no ano {ano_alvo}.")

# ------------------------------------------
# ABA 4: ESTATÍSTICAS E VISÃO GERAL
# ------------------------------------------
# ------------------------------------------
# ABA 4: ESTATÍSTICAS E VISÃO GERAL
# ------------------------------------------
with aba4:
    st.subheader("Análise Geral da Base de Dados")
    
    # Fazemos um LEFT JOIN com a tabela logradouros para buscar as coordenadas em texto (WKT)
    sql = """
        SELECT v.*, ST_AsText(l.geom) as coordenadas 
        FROM v_estatisticas_ruas v
        LEFT JOIN logradouros l ON v.nome_atual = l.nome_atual;
    """
    
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        try:
            cur.execute(sql)
            stats = cur.fetchall()
        except psycopg2.Error as e:
            st.error(f"Erro ao buscar estatísticas: {e}")
            stats = []
        
    if stats:
        df_stats = pd.DataFrame(stats)
        st.markdown("### Métricas de Alterações de Nomes (Views Relacionais)")
        
        # Adicionamos 'coordenadas' na lista de exibição do DataFrame
        df_stats_exibicao = df_stats[[
            'nome_atual', 'bairro', 'total_nomes_diferentes', 
            'anos_registrados', 'cronologia_nomes', 'coordenadas'
        ]]
        
        # Opcional: Renomear os cabeçalhos para a banca ver tudo organizado
        df_stats_exibicao = df_stats_exibicao.rename(columns={
            'nome_atual': 'Nome Atual',
            'bairro': 'Bairro',
            'total_nomes_diferentes': 'Total de Nomes',
            'anos_registrados': 'Anos Registrados',
            'cronologia_nomes': 'Evolução Nominal',
            'coordenadas': 'Coordenadas (WKT)'
        })
        
        st.dataframe(
            df_stats_exibicao, 
            hide_index=True,
            use_container_width=True
        )
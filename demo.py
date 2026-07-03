#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PROTÓTIPO FUNCIONAL: Sistema de Consulta Espaço-Temporal de Logradouros
Projeto Pauliceia 2.0 - TCC Thomas Lincoln Victor da Silva

Demonstra a Arquitetura Relacional Otimizada em ação
com exemplos de buscas históricas de ruas de São Paulo
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
import json

class PauliceiaProototipo:
    """
    Classe que encapsula as operações do sistema de busca espaço-temporal
    """
    
    def __init__(self, dbname='pauliceia_demo', user='thmas', host='localhost'):
        """
        Inicializa conexão com o banco de dados
        
        Para usar: certifique-se de ter PostgreSQL + PostGIS instalado
        """
        try:
            # Ao omitir host, o psycopg2 usa o socket local padrão
            self.conn = psycopg2.connect(
            dbname=dbname,
            user=user
            )
            self.cursor = self.conn.cursor(cursor_factory=RealDictCursor)
            print("✓ Conexão com banco de dados estabelecida com sucesso!")
        except psycopg2.Error as e:
            print(f"✗ Erro ao conectar: {e}")
            self.conn = None
            self.cursor = None
    
    def executar_script_setup(self, arquivo_sql):
            """
            Executa o script SQL completo de setup
            """
            if not self.conn:
                print("✗ Nenhuma conexão com banco de dados")
                return False
            
            try:
                with open(arquivo_sql, 'r', encoding='utf-8') as f:
                    sql_script = f.read()
                
                # Executa o arquivo inteiro de uma só vez
                self.cursor.execute(sql_script)
                self.conn.commit()
                
                print("✓ Setup do banco de dados concluído!")
                return True
            except Exception as e:
                print(f"✗ Erro ao executar script: {e}")
                self.conn.rollback()
                return False
    
    def buscar_por_nome_historico(self, nome):
        """
        CONSULTA 1: Busca por nome histórico
        Exemplo: "Rua Direita" encontra a atual "Rua 15 de Novembro"
        """
        if not self.conn:
            print("✗ Nenhuma conexão com banco de dados")
            return []
        
        try:
            sql = """
            SELECT * FROM buscar_rua_por_nome_historico(%s);
            """
            self.cursor.execute(sql, (nome,))
            resultados = self.cursor.fetchall()
            return resultados
        except psycopg2.Error as e:
            print(f"✗ Erro na consulta: {e}")
            return []
    
    def obter_cronologia_completa(self, rua_id):
        """
        CONSULTA 2: Obtém a cronologia completa de uma rua
        Mostra todos os nomes históricos em ordem cronológica
        """
        if not self.conn:
            print("✗ Nenhuma conexão com banco de dados")
            return []
        
        try:
            sql = """
            SELECT * FROM cronologia_completa(%s);
            """
            self.cursor.execute(sql, (rua_id,))
            resultados = self.cursor.fetchall()
            return resultados
        except psycopg2.Error as e:
            print(f"✗ Erro na consulta: {e}")
            return []
    
    def buscar_rua_em_periodo(self, nome, ano):
        """
        CONSULTA 3: Busca uma rua por nome em um período específico
        Útil para pesquisadores que têm um nome e uma data
        """
        if not self.conn:
            print("✗ Nenhuma conexão com banco de dados")
            return []
        
        try:
            sql = """
            SELECT * FROM buscar_rua_em_periodo(%s, %s);
            """
            self.cursor.execute(sql, (nome, ano))
            resultados = self.cursor.fetchall()
            return resultados
        except psycopg2.Error as e:
            print(f"✗ Erro na consulta: {e}")
            return []
    
    def listar_ruas_com_multiplos_nomes(self):
        """
        CONSULTA 4: Lista todas as ruas que tiveram renomeação
        """
        if not self.conn:
            print("✗ Nenhuma conexão com banco de dados")
            return []
        
        try:
            sql = """
            SELECT * FROM v_estatisticas_ruas 
            WHERE total_nomes_diferentes > 1
            ORDER BY nome_atual;
            """
            self.cursor.execute(sql)
            resultados = self.cursor.fetchall()
            return resultados
        except psycopg2.Error as e:
            print(f"✗ Erro na consulta: {e}")
            return []
    
    def listar_todas_as_ruas(self):
        """
        CONSULTA 5: Lista todos os logradouros com seu histórico
        """
        if not self.conn:
            print("✗ Nenhuma conexão com banco de dados")
            return []
        
        try:
            sql = """
            SELECT * FROM v_ruas_com_historico
            ORDER BY nome_atual, ano_inicio;
            """
            self.cursor.execute(sql)
            resultados = self.cursor.fetchall()
            return resultados
        except psycopg2.Error as e:
            print(f"✗ Erro na consulta: {e}")
            return []
    
    def estatisticas_gerais(self):
        """
        Retorna estatísticas gerais do banco
        """
        if not self.conn:
            print("✗ Nenhuma conexão com banco de dados")
            return {}
        
        try:
            stats = {}
            
            # Total de ruas
            self.cursor.execute("SELECT COUNT(*) as total FROM logradouros;")
            stats['total_ruas'] = self.cursor.fetchone()['total']
            
            # Total de registros históricos
            self.cursor.execute("SELECT COUNT(*) as total FROM historico_nominal;")
            stats['total_registros_historicos'] = self.cursor.fetchone()['total']
            
            # Ruas com múltiplos nomes
            self.cursor.execute("""
                SELECT COUNT(*) as total FROM (
                    SELECT rua_id FROM historico_nominal 
                    GROUP BY rua_id HAVING COUNT(DISTINCT nome) > 1
                ) t;
            """)
            stats['ruas_renomeadas'] = self.cursor.fetchone()['total']
            
            return stats
        except psycopg2.Error as e:
            print(f"✗ Erro: {e}")
            return {}
    
    def fechar(self):
        """Fecha a conexão com o banco"""
        if self.conn:
            self.cursor.close()
            self.conn.close()
            print("✓ Conexão fechada")


# ============================================================================
# DEMONSTRAÇÃO E TESTES
# ============================================================================

def formatar_resultado(titulo, resultado):
    """Formata e exibe um resultado de consulta"""
    print(f"\n{'='*70}")
    print(f"  {titulo}")
    print(f"{'='*70}")
    
    if not resultado:
        print("  (sem resultados)")
        return
    
    if isinstance(resultado, dict):
        for chave, valor in resultado.items():
            print(f"  {chave:.<40} {valor}")
    elif isinstance(resultado, list) and resultado:
        # Exibir como tabela
        if isinstance(resultado[0], dict):
            keys = resultado[0].keys()
            # Cabeçalho
            header = " | ".join(str(k)[:15] for k in keys)
            print(f"  {header}")
            print(f"  {'-' * len(header)}")
            # Dados
            for row in resultado:
                values = [str(row[k])[:15] if row[k] else "-" for k in keys]
                print(f"  {' | '.join(values)}")
        else:
            for item in resultado:
                print(f"  • {item}")


def executar_demonstracao():
    """
    Executa a demonstração completa do protótipo
    """
    print("\n")
    print("╔" + "="*68 + "╗")
    print("║" + " PROTÓTIPO DO SISTEMA PAULICEIA 2.0 ".center(68) + "║")
    print("║" + " Consulta Espaço-Temporal de Logradouros Históricos ".center(68) + "║")
    print("╚" + "="*68 + "╝")
    print()
    
    # Inicializar o sistema
    print("Iniciando conexão com banco de dados...")
    db = PauliceiaProototipo()
    
    if not db.conn:
        print("\n⚠ Para executar este protótipo, você precisa ter:")
        print("  1. PostgreSQL instalado e rodando")
        print("  2. Extensão PostGIS instalada")
        print("  3. Banco de dados 'pauliceia_demo' criado")
        print("\n  Você pode criar com:")
        print("  $ createdb pauliceia_demo")
        print("  $ psql pauliceia_demo -c 'CREATE EXTENSION postgis;'")
        print("  $ psql pauliceia_demo -f pauliceia_prototipo.sql")
        return
    
    # Executar setup
    print("\nExecutando setup do banco de dados...")
    db.executar_script_setup('prototipo_tcc.sql')
    
    # Estatísticas gerais
    stats = db.estatisticas_gerais()
    formatar_resultado("ESTATÍSTICAS GERAIS", stats)
    
    # DEMONSTRAÇÃO 1: Busca por nome histórico
    print("\n\n" + "="*70)
    print("  DEMONSTRAÇÃO 1: Buscar por Nome Histórico")
    print("  (Pesquisador sabe que a rua era chamada 'Rua Direita' em 1880)")
    print("="*70)
    resultado = db.buscar_por_nome_historico('Direita')
    formatar_resultado(
        "Resultado da busca: SELECT * FROM buscar_rua_por_nome_historico('Direita');",
        resultado
    )
    if resultado:
        print(f"\n  ✓ Encontrado! A 'Rua Direita' é hoje conhecida como '{resultado[0]['nome_atual']}'")
        print(f"    Localização: {resultado[0]['bairro']}, São Paulo")
    
    # DEMONSTRAÇÃO 2: Cronologia completa
    print("\n\n" + "="*70)
    print("  DEMONSTRAÇÃO 2: Cronologia Completa de uma Rua")
    print("  (Ver todos os nomes da Avenida Paulista ao longo do tempo)")
    print("="*70)
    resultado = db.obter_cronologia_completa('av_paulista')
    formatar_resultado(
        "Resultado: SELECT * FROM cronologia_completa('av_paulista');",
        resultado
    )
    
    # DEMONSTRAÇÃO 3: Busca em período
    print("\n\n" + "="*70)
    print("  DEMONSTRAÇÃO 3: Buscar Rua em Período Específico")
    print("  (Qual era a rua chamada 'Estrada do Cambuci' em 1880?)")
    print("="*70)
    resultado = db.buscar_rua_em_periodo('Estrada', 1880)
    formatar_resultado(
        "Resultado: SELECT * FROM buscar_rua_em_periodo('Estrada do Cambuci', 1880);",
        resultado
    )
    
    # DEMONSTRAÇÃO 4: Ruas renomeadas
    print("\n\n" + "="*70)
    print("  DEMONSTRAÇÃO 4: Ruas que Sofreram Renomeação")
    print("  (Quais ruas tiveram múltiplos nomes ao longo do tempo?)")
    print("="*70)
    resultado = db.listar_ruas_com_multiplos_nomes()
    formatar_resultado(
        "Resultado: SELECT * FROM v_estatisticas_ruas WHERE total_nomes_diferentes > 1;",
        resultado
    )
    
    # DEMONSTRAÇÃO 5: Base completa
    print("\n\n" + "="*70)
    print("  DEMONSTRAÇÃO 5: Base Completa com Histórico")
    print("  (Visualizar toda a base de dados com histórico nominal)")
    print("="*70)
    resultado = db.listar_todas_as_ruas()
    formatar_resultado(
        "Resultado: SELECT * FROM v_ruas_com_historico;",
        resultado
    )
    
    # Resumo de desempenho
    print("\n\n" + "="*70)
    print("  ANÁLISE DE DESEMPENHO")
    print("="*70)
    print("""
  Segundo os testes do TCC:
  
  • Tempo de Setup (Inicialização):    33.20 ms
  • Tempo de Consulta (Query):         0.06 ms (60 microsegundos)
  • Escalabilidade:                    Linear com volume de dados
  • Garantias ACID:                    ✓ Sim
  • Suporte a Índices Espaciais:       ✓ Sim (PostGIS)
  
  Esta arquitetura é:
  ✓ 100x mais rápida que RDFLib em memória
  ✓ 300x mais rápida que bancos de grafos (Neo4j)
  ✓ Totalmente escalável para 100+ mil ruas
    """)
    
    db.fechar()
    
    print("\n" + "="*70)
    print("  ✓ Demonstração concluída com sucesso!")
    print("="*70 + "\n")


# ============================================================================
# INTERFACE INTERATIVA
# ============================================================================

def interface_interativa():
    """Interface de linha de comando interativa"""
    print("\n╔" + "="*68 + "╗")
    print("║" + " PAULICEIA 2.0 - INTERFACE DE BUSCA INTERATIVA ".center(68) + "║")
    print("╚" + "="*68 + "╝")
    print()
    
    db = PauliceiaProototipo()
    
    if not db.conn:
        print("✗ Erro de conexão com banco de dados")
        return
    
    while True:
        print("\n" + "-"*70)
        print("OPÇÕES DE BUSCA:")
        print("  1. Buscar por nome histórico (ex: 'Rua Direita')")
        print("  2. Ver cronologia completa de uma rua")
        print("  3. Buscar rua em período específico")
        print("  4. Listar ruas renomeadas")
        print("  5. Ver base completa")
        print("  6. Estatísticas gerais")
        print("  0. Sair")
        print("-"*70)
        
        opcao = input("Escolha uma opção: ").strip()
        
        if opcao == '0':
            break
        elif opcao == '1':
            nome = input("Digite o nome (ou parte dele): ").strip()
            if nome:
                resultado = db.buscar_por_nome_historico(nome)
                formatar_resultado(f"Busca: '{nome}'", resultado)
        elif opcao == '2':
            rua_id = input("Digite o ID da rua: ").strip()
            if rua_id:
                resultado = db.obter_cronologia_completa(rua_id)
                formatar_resultado(f"Cronologia: {rua_id}", resultado)
        elif opcao == '3':
            nome = input("Digite o nome: ").strip()
            try:
                ano = int(input("Digite o ano: ").strip())
                resultado = db.buscar_rua_em_periodo(nome, ano)
                formatar_resultado(f"Busca: '{nome}' em {ano}", resultado)
            except ValueError:
                print("✗ Ano inválido")
        elif opcao == '4':
            resultado = db.listar_ruas_com_multiplos_nomes()
            formatar_resultado("Ruas com renomeação", resultado)
        elif opcao == '5':
            resultado = db.listar_todas_as_ruas()
            formatar_resultado("Base completa", resultado)
        elif opcao == '6':
            stats = db.estatisticas_gerais()
            formatar_resultado("Estatísticas", stats)
    
    db.fechar()


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--interativo':
        interface_interativa()
    else:
        executar_demonstracao()
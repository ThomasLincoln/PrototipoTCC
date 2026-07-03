import csv

arquivo_csv = 'dados.csv'

with open(arquivo_csv, mode='r', encoding='utf-8') as f:
    leitor = csv.DictReader(f)
    
    for linha in leitor:
        if not linha.get('ID'):
            continue
            
        rua_id = linha.get('ID', '').strip()
        nome_atual = linha.get('nome (2024)', '').strip().replace("'", "''")
        bairro = linha.get('bairro', '').strip().replace("'", "''")
        distrito = linha.get('distrito', '').strip().replace("'", "''")
        nome_anterior = linha.get('nome anterior', '').strip().replace("'", "''")
        
        data_leg = linha.get('legislação data', '').strip()
        ano_mudanca = data_leg[:4] if len(data_leg) >= 4 and data_leg[:4].isdigit() else '1900'
        
        if not nome_atual:
            continue
            
        # =========================================================
        # O insert agora ignora a coluna geom.
        # Se a rua já tiver sido criada pelo protótipo SQL com a
        # coordenada real, o banco ignora esta linha.
        # =========================================================
        print(f"INSERT INTO logradouros (id, nome_atual, bairro, distrito) VALUES ('{rua_id}', '{nome_atual}', '{bairro}', '{distrito}') ON CONFLICT DO NOTHING;")
        
        # =========================================================
        # Histórico atrelado à rua cadastrada acima
        # =========================================================
        if nome_anterior:
            print(f"INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim) VALUES ('{rua_id}', '{nome_anterior}', 1800, {ano_mudanca});")
            print(f"INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim) VALUES ('{rua_id}', '{nome_atual}', {ano_mudanca}, NULL);")
        else:
            print(f"INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim) VALUES ('{rua_id}', '{nome_atual}', 1800, NULL);")
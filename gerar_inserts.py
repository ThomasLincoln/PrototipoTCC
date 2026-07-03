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
        nome_1930 = linha.get('nome na plataforma (1930)', '').strip()
        grafias_raw = linha.get('Grafias', '').strip()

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
        nomes_ja_inseridos = set()
        if nome_anterior:
            print(f"INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim) VALUES ('{rua_id}', '{nome_anterior}', 1800, {ano_mudanca});")
            print(f"INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim) VALUES ('{rua_id}', '{nome_atual}', {ano_mudanca}, NULL);")
            nomes_ja_inseridos.update({nome_anterior.lower(), nome_atual.lower()})
        else:
            print(f"INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim) VALUES ('{rua_id}', '{nome_atual}', 1800, NULL);")
            nomes_ja_inseridos.add(nome_atual.lower())

        # =========================================================
        # Nome registrado na plataforma de 1930 e variantes de grafia
        # (ex.: "rua benjamin constant" vs. "Rua Benjamim Constant"),
        # que também são nomes históricos válidos para busca.
        # Agrupadas em um único registro (mesmo padrão já usado para
        # nomes concorrentes em 'nome anterior', ex.: rua_id 8), para
        # não poluir a cronologia com várias linhas no mesmo ano.
        # =========================================================
        variantes = []
        for variante in [nome_1930] + grafias_raw.split(';'):
            variante = variante.strip()
            if variante and variante.lower() not in nomes_ja_inseridos:
                variantes.append(variante)
                nomes_ja_inseridos.add(variante.lower())

        if variantes:
            nome_grafias = '; '.join(variantes).replace("'", "''")
            print(f"INSERT INTO historico_nominal (rua_id, nome, ano_inicio, ano_fim, fonte) VALUES ('{rua_id}', '{nome_grafias}', 1930, 1930, 'Nome na Plataforma (1930) / Grafias');")

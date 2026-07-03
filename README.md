# Pauliceia 2.0 — Protótipo TCC

Sistema de consulta espaço-temporal de logradouros históricos de São Paulo, utilizando **PostgreSQL + PostGIS** e interface em **Streamlit**.

## Pré-requisitos

- **Python 3.14+**
- **PostgreSQL 18+** com extensão **PostGIS**
- Sistema Linux (Ubuntu 26.04 recomendado)

## 1. Instalação das dependências do sistema

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib postgis postgresql-18-postgis-3
```

Verifique se o PostgreSQL está rodando:

```bash
systemctl status postgresql
# ou
pg_isready
```

## 2. Criar o banco de dados

```bash
sudo -u postgres createdb pauliceia_demo
sudo -u postgres psql pauliceia_demo -c "CREATE EXTENSION IF NOT EXISTS postgis;"
```

Crie um usuário (caso não exista) e dê permissão:

```bash
sudo -u postgres psql -c "CREATE USER thmas;"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE pauliceia_demo TO thmas;"
```

> **Nota**: O projeto conecta com `user='thmas'` sem senha (autenticação via peer/socket local). Se estiver usando outro usuário, altere em `demo.py` (linha 21) e `dashboard.py` (linha 21).

## 3. Preparar o ambiente Python

Já existe um ambiente virtual em `venv/`. Ative-o:

```bash
source venv/bin/activate
```

Caso prefira criar do zero:

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install psycopg2-binary streamlit folium streamlit-folium pandas
```

## 4. Popular o banco de dados

### Dados de demonstração (6 ruas com coordenadas geográficas):

```bash
psql pauliceia_demo -f prototipo_tcc.sql
```

Esse script cria as tabelas `logradouros` e `historico_nominal`, insere 6 ruas de exemplo com geometria (Avenida Paulista, Rua Augusta, Rua 15 de Novembro, etc.), e cria funções e views de consulta.

### Dados complementares (CSV com ~200 ruas — sem geometria):

```bash
psql pauliceia_demo -f dados_insercao.sql
```

> Este arquivo contém INSERTs gerados a partir de `dados.csv` pelo script `gerar_inserts.py`. As ruas inseridas aqui **não** possuem geometria (coordenadas), portanto podem não aparecer nos mapas.

## 5. Executar os programas

### Demonstração via terminal (modo texto):

```bash
source venv/bin/activate
python demo.py
```

Para o modo interativo:

```bash
python demo.py --interativo
```

### Dashboard web (Streamlit):

```bash
source venv/bin/activate
streamlit run dashboard.py
```

O Streamlit abrirá no navegador em `http://localhost:8501`.

## Estrutura do projeto

```
PrototipoTCC/
├── prototipo_tcc.sql     # Script SQL: tabelas, dados exemplo, funções, views
├── dashboard.py          # Dashboard Streamlit com mapa interativo (Folium)
├── demo.py               # Demonstração via terminal (CLI)
├── gerar_inserts.py      # Gera INSERTs SQL a partir do CSV
├── dados.csv             # Base de dados histórica (~200 ruas)
├── dados_insercao.sql    # INSERTs gerados do CSV
├── BD_Ontologia.xlsx     # Planilha da base de dados
├── venv/                 # Ambiente virtual Python
└── README.md             # Este arquivo
```

## Funcionalidades

### Dashboard (Streamlit) — 4 abas:
1. **Busca por Nome Histórico** — encontra o nome atual a partir de um nome antigo
2. **Cronologia da Rua** — exibe a linha do tempo de nomes de uma rua
3. **Filtro por Período** — mostra quais ruas existiam com determinado nome em um ano específico
4. **Estatísticas** — visão geral da base com dados agregados

### Funções PostgreSQL (no banco):
- `buscar_rua_por_nome_historico(nome)` — busca por nome antigo
- `cronologia_completa(rua_id)` — cronologia de nomes de uma rua
- `buscar_rua_em_periodo(nome, ano)` — busca por nome em ano específico
- Views: `v_estatisticas_ruas`, `v_ruas_com_historico`

## Solução de problemas

| Problema | Solução |
|---|---|
| `psycopg2.OperationalError: connection failed` | Verifique se o PostgreSQL está rodando (`pg_isready`) e se o banco `pauliceia_demo` existe |
| `relation "logradouros" does not exist` | Execute o script SQL: `psql pauliceia_demo -f prototipo_tcc.sql` |
| Mapa em branco no Streamlit | As ruas do CSV não têm geometria; use os dados de demonstração do `prototipo_tcc.sql` |
| `streamlit: command not found` | Ative o venv: `source venv/bin/activate` |

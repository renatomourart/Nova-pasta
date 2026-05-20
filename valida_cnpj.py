import pandas as pd
from sqlalchemy import create_engine
import requests
import time
import sys

# ==============================================================================
# 🔌 1. CONFIGURAÇÕES DE ARQUIVOS E BANCO DE DADOS
# ==============================================================================
ARQUIVO_INDUSTRIA = "clientes_industria.xlsx"  
COLUNA_CNPJ_PLANILHA = "CNPJ"  
COLUNA_NOME_PLANILHA = "NOME"  

conn_str = "mysql+mysqlconnector:/INSIRA OS DADOS DO BANCO AQUI (USUÁRIO:SENHA@HOST:PORTA/NOME_BANCO)"
engine = create_engine(conn_str)

print("="*100)
print("🚀 AUDITORIA MESTRE: CONCILIAÇÃO ERP + DATA ENRICHMENT TOTAL (BRASIL API)")
print("="*100)

# ==============================================================================
# 🧼 2. LEITURA E TRATAMENTO DA PLANILHA EXTERNA
# ==============================================================================
try:
    if ARQUIVO_INDUSTRIA.endswith('.xlsx'):
        df_externo = pd.read_excel(ARQUIVO_INDUSTRIA)
    else:
        df_externo = pd.read_csv(ARQUIVO_INDUSTRIA, sep=';', encoding='utf-8')
    print(f"✅ Planilha da indústria carregada: {len(df_externo)} registros.")
except Exception as e:
    print(f"❌ Erro ao ler a planilha: {e}")
    sys.exit()

for col in [COLUNA_CNPJ_PLANILHA, COLUNA_NOME_PLANILHA]:
    if col not in df_externo.columns:
        print(f"❌ Erro: A coluna '{col}' não foi encontrada na planilha.")
        print(f"💡 Colunas disponíveis: {list(df_externo.columns)}")
        sys.exit()

# Preserva o nome original mandado pela indústria na coluna solicitada
df_externo = df_externo.rename(columns={COLUNA_NOME_PLANILHA: 'NOME BASE'})

def padronizar_documento(doc):
    if not doc or pd.isna(doc) or str(doc).strip() == '':
        return None
    doc_str = str(doc).replace('.', '').replace('/', '').replace('-', '').strip()
    if not doc_str.isdigit(): 
        return None
    if len(doc_str) <= 11:
        return doc_str.zfill(11)  # CPF
    return doc_str.zfill(14)      # CNPJ

df_externo['DOC_LIMPO'] = df_externo[COLUNA_CNPJ_PLANILHA].apply(padronizar_documento)
df_externo = df_externo.dropna(subset=['DOC_LIMPO'])

# ==============================================================================
# 🗄️ 3. MAPEAMENTO DE CÓDIGOS JÁ EXISTENTES NO ERP (PES_CODIGO)
# ==============================================================================
print("\n🔍 Indexando códigos de clientes existentes no ERP...")
dict_erp = {}
try:
    query_base = """
        SELECT 
            PES_CODIGO AS COD,
            REPLACE(REPLACE(REPLACE(PES_CNPJCPF, '.', ''), '/', ''), '-', '') AS DOC_ERP 
        FROM pessoa 
        WHERE PES_CNPJCPF IS NOT NULL AND PES_CNPJCPF != ''
    """
    df_erp = pd.read_sql(query_base, engine)
    df_erp['DOC_ERP'] = df_erp['DOC_ERP'].apply(padronizar_documento)
    df_erp = df_erp.dropna(subset=['DOC_ERP'])
    
    # Cria dicionário com Series corrigido (S maiúsculo)
    dict_erp = pd.Series(df_erp.COD.values, index=df_erp.DOC_ERP).to_dict()
    print(f"✅ Base do ERP mapeada: {len(dict_erp)} documentos localizados.")
except Exception as e:
    print(f"❌ Erro ao ler a tabela pessoa do banco: {e}")
    sys.exit()

# ==============================================================================
# 🌐 4. VARREDURA COMPLETA NA API PARA TODOS OS CLIENTES DA LISTA
# ==============================================================================
print("\n🌐 Iniciando extração total de dados cadastrais e contatos...")
lista_final = []
total_registros = len(df_externo)

for idx, (index_id, row) in enumerate(df_externo.iterrows(), start=1):
    doc = row['DOC_LIMPO']
    nome_base = row['NOME BASE']
    cnpj_original = row[COLUNA_CNPJ_PLANILHA]
    
    # Verifica se já possui código no ERP, senão deixa com hífen
    cod_erp = int(dict_erp[doc]) if doc in dict_erp else '-'
    situacao_erp = 'CADASTRADO' if doc in dict_erp else 'NÃO CADASTRADO'
    
    # Tratamento para CPF (Limitação de API pública por LGPD)
    if len(doc) == 11:
        print(f"   👤 [{idx}/{total_registros}] CPF: {doc} -> Processado com sucesso.")
        lista_final.append({
            'CNPJ ORIGINAL': cnpj_original,
            'NOME BASE': nome_base,
            'COD': cod_erp,
            'SITUACAO_ERP': situacao_erp,
            'TIPO': 'CPF',
            'RAZAO_SOCIAL': 'REQUER CADASTRO MANUAL (CPF)',
            'NOME_FANTASIA': '-',
            'SITUACAO_RECEITA': 'N/D',
            'TELEFONE': '-',
            'EMAIL': '-',
            'CIDADE': '-',
            'UF': '-',
            'BAIRRO': '-',
            'LOGRADOURO': '-',
            'NUMERO': '-',
            'COMPLEMENTO': '-',
            'CEP': '-'
        })
        continue
        
    # Tratamento para CNPJ -> Puxa a ficha cadastral completa da Receita
    print(f"   🏢 [{idx}/{total_registros}] CNPJ: {doc} -> Buscando ficha completa...", end="", flush=True)
    url = f"https://brasilapi.com.br/api/cnpj/v1/{doc}"
    
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            dados = response.json()
            
            tel = '-'
            if dados.get('ddd_telefone_1'):
                tel = f"({dados.get('ddd_telefone_1')}) {dados.get('telefone_1')}"
                
            lista_final.append({
                'CNPJ ORIGINAL': cnpj_original,
                'NOME BASE': nome_base,
                'COD': cod_erp,
                'SITUACAO_ERP': situacao_erp,
                'TIPO': 'CNPJ',
                'RAZAO_SOCIAL': dados.get('razao_social', '-'),
                'NOME_FANTASIA': dados.get('nome_fantasia') if dados.get('nome_fantasia') else '-',
                'SITUACAO_RECEITA': dados.get('descricao_situacao_cadastral', 'ATIVA'),
                'TELEFONE': tel,
                'EMAIL': dados.get('email') if dados.get('email') else '-',
                'CIDADE': dados.get('municipio', '-'),      
                'UF': dados.get('uf', '-'),                 
                'BAIRRO': dados.get('bairro', '-'),
                'LOGRADOURO': dados.get('logradouro', '-'),
                'NUMERO': dados.get('numero', '-'),
                'COMPLEMENTO': dados.get('complemento') if dados.get('complemento') else '-',
                'CEP': dados.get('cep', '-')
            })
            print(" ✅ OK!")
        else:
            print(f" ⚠️ Código {response.status_code}")
            lista_final.append({'CNPJ ORIGINAL': cnpj_original, 'NOME BASE': nome_base, 'COD': cod_erp, 'SITUACAO_ERP': situacao_erp, 'TIPO': 'CNPJ', 'RAZAO_SOCIAL': 'ERRO DE RETORNO NA API', 'TELEFONE': '-', 'EMAIL': '-', 'CIDADE': '-', 'UF': '-', 'BAIRRO': '-', 'LOGRADOURO': '-', 'NUMERO': '-', 'COMPLEMENTO': '-', 'CEP': '-'})
    except Exception as e:
        print(" ❌ Timeout")
        lista_final.append({'CNPJ ORIGINAL': cnpj_original, 'NOME BASE': nome_base, 'COD': cod_erp, 'SITUACAO_ERP': situacao_erp, 'TIPO': 'CNPJ', 'RAZAO_SOCIAL': 'ERRO DE CONEXÃO', 'TELEFONE': '-', 'EMAIL': '-', 'CIDADE': '-', 'UF': '-', 'BAIRRO': '-', 'LOGRADOURO': '-', 'NUMERO': '-', 'COMPLEMENTO': '-', 'CEP': '-'})
        
    time.sleep(0.5)

df_resultado = pd.DataFrame(lista_final)
df_resultado = df_resultado.fillna('-')

# ==============================================================================
# 🚀 5. GRAVAÇÃO DO EXCEL PREMIUM COM COLUNAS AUTOAJUSTADAS
# ==============================================================================
nome_saida = "Auditoria_E_Enriquecimento_Clientes.xlsx"
try:
    from openpyxl.utils import get_column_letter
    with pd.ExcelWriter(nome_saida, engine='openpyxl') as writer:
        df_resultado.to_excel(writer, index=False, sheet_name='Base Consolidada')
        worksheet = writer.sheets['Base Consolidada']
        
        for col_idx in range(1, worksheet.max_column + 1):
            coluna_letra = get_column_letter(col_idx)
            tamanho_maximo = max([len(str(worksheet.cell(row=r, column=col_idx).value or '')) for r in range(1, worksheet.max_row + 1)])
            worksheet.column_dimensions[coluna_letra].width = max(tamanho_maximo + 2, 12)
            
    print("\n" + "="*100)
    print(f"✅ SUCESSO TOTAL! Planilha Master gerada na pasta: '{nome_saida}'")
    print("="*100)
except ImportError:
    df_resultado.to_csv("Auditoria_E_Enriquecimento_Clientes.csv", sep=';', index=False, encoding='utf-8-sig')

# 🚀 Auditoria e Enriquecimento de Base de Clientes (ERP x Indústria)

Um pipeline de Engenharia de Dados desenvolvido em Python para automatizar a conciliação entre bases de clientes fornecidas por indústrias parceiras e o banco de dados interno do ERP (MySQL). O script identifica *gaps* de cadastro e enriquece automaticamente os dados faltantes consumindo a **Brasil API**.

## 🧠 Arquitetura e Funcionalidades

* **Extração e Limpeza (Data Cleansing):** Leitura de planilhas `.xlsx` ou `.csv` externas com padronização via Expressões Regulares (Regex) para higienização de CPFs e CNPJs.
* **Conciliação de Banco de Dados:** Conexão direta com o banco MySQL do ERP para mapeamento de chaves primárias (`PES_CODIGO`) e execução de cruzamentos para identificar clientes não cadastrados.
* **Data Enrichment (Enriquecimento de Dados):** Integração com a *Brasil API* para buscar automaticamente a Razão Social oficial, Situação Cadastral, Endereço completo (separando Cidade e UF) e Dados de Contato (E-mail e Telefone) com base no CNPJ.
* **Governança e Tratamento LGPD:** Tratamento condicional inteligente que isola CPFs da busca em APIs públicas, garantindo conformidade com a LGPD e evitando quebras por *timeout*.
* **Exportação Executiva:** Geração de um dashboard em formato Excel (`.xlsx`) com autoajuste dinâmico de colunas utilizando a biblioteca `openpyxl`.

## 🛠️ Tecnologias Utilizadas

* **Python 3.x**
* **Pandas** (Manipulação e estruturação de DataFrames)
* **SQLAlchemy & MySQL Connector** (Integração e consultas robustas ao banco de dados)
* **Requests** (Consumo de APIs RESTful)
* **Openpyxl** (Formatação e geração avançada de relatórios Excel)

## ⚙️ Pré-requisitos e Instalação

Certifique-se de ter o Python instalado. Clone este repositório e instale as dependências necessárias:

```bash
# Clone o repositório
git clone [https://github.com/SEU_USUARIO/NOME_DO_REPOSITORIO.git](https://github.com/SEU_USUARIO/NOME_DO_REPOSITORIO.git)

# Acesse a pasta do projeto
cd NOME_DO_REPOSITORIO

# Instale as bibliotecas requeridas
pip install pandas sqlalchemy mysql-connector-python requests openpyxl
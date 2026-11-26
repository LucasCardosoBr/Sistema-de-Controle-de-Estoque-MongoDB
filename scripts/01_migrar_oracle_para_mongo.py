"""Migra os dados da C2 (Oracle) para o MongoDB.

Passos:
  1. conecta no Oracle;
  2. consulta cada tabela do projeto da C2 (FORNECEDORES e PRODUTOS);
  3. conecta no MongoDB;
  4. cria uma colecao com o mesmo nome de cada tabela (com indices);
  5. cria um documento para cada registro existente.

Uso (a partir da raiz do projeto):
    python3 scripts/01_migrar_oracle_para_mongo.py             # nao sobrescreve colecoes com documentos
    python3 scripts/01_migrar_oracle_para_mongo.py --recriar   # apaga e recria as colecoes
"""
import argparse
import os
import sys
from decimal import Decimal

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import oracledb
from pymongo import ASCENDING, MongoClient

from utils import config

# Ordem importa: fornecedores (pai) antes de produtos (filha).
TABELAS = ["fornecedores", "produtos"]

# colecao -> lista de (campo, unico?)
INDICES = {
    "fornecedores": [("id_fornecedor", True), ("cnpj", True)],
    "produtos": [("id_produto", True), ("id_fornecedor", False)],
}


def converter(valor):
    """Converte tipos do Oracle para tipos aceitos pelo MongoDB (Decimal -> int/float)."""
    if isinstance(valor, Decimal):
        return int(valor) if valor == valor.to_integral_value() else float(valor)
    return valor


def ler_tabela_oracle(conn, tabela):
    cur = conn.cursor()
    cur.execute("select * from " + tabela)
    colunas = [d[0].lower() for d in cur.description]
    documentos = [{c: converter(v) for c, v in zip(colunas, linha)} for linha in cur.fetchall()]
    cur.close()
    return documentos


def main():
    parser = argparse.ArgumentParser(description="Migra Oracle -> MongoDB")
    parser.add_argument("--recriar", action="store_true",
                        help="apaga as colecoes existentes antes de migrar")
    args = parser.parse_args()

    if not os.environ.get("ORACLE_USER") or not os.environ.get("ORACLE_PASSWORD"):
        sys.exit("Defina ORACLE_USER e ORACLE_PASSWORD no arquivo .env (copie de .env.example).")

    print("Conectando no Oracle ...")
    oracle = oracledb.connect(user=os.environ["ORACLE_USER"],
                              password=os.environ["ORACLE_PASSWORD"],
                              dsn=os.environ.get("ORACLE_DSN", "localhost:1521/XEPDB1"))
    print(f"Conectando no MongoDB ({config.MONGO_URI}, banco '{config.MONGO_DB}') ...")
    client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=4000)
    db = client[config.MONGO_DB]
    client.admin.command("ping")

    for tabela in TABELAS:
        documentos = ler_tabela_oracle(oracle, tabela)
        print(f"\nTabela {tabela.upper()}: {len(documentos)} registro(s) no Oracle")

        if args.recriar:
            db.drop_collection(tabela)
        elif tabela in db.list_collection_names() and db[tabela].count_documents({}) > 0:
            print(f"  Coleção '{tabela}' já possui documentos; ignorada (use --recriar para sobrescrever).")
            continue

        if tabela not in db.list_collection_names():
            db.create_collection(tabela)
            print(f"  Coleção '{tabela}' criada.")
        for campo, unico in INDICES[tabela]:
            db[tabela].create_index([(campo, ASCENDING)], unique=unico)

        if documentos:
            db[tabela].insert_many(documentos)
        print(f"  {db[tabela].count_documents({})} documento(s) na coleção '{tabela}'.")

    oracle.close()
    client.close()
    print("\nMigração concluída.")


if __name__ == "__main__":
    main()

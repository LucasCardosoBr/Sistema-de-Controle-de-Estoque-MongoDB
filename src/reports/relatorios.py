from conexion.mongo_queries import MongoQueries
from utils import console


class Relatorios:
    def __init__(self):
        self.db = MongoQueries()

    def quantidade_por_fornecedor(self):
        """Sumarizacao: $group em produtos (por fornecedor) + $lookup para o nome."""
        console.titulo("QUANTIDADE COMPRADA POR FORNECEDOR")
        pipeline = [
            {"$group": {
                "_id": "$id_fornecedor",
                "total_produtos": {"$sum": 1},
                "qtd_comprada": {"$sum": "$quantidade_comprada"},
                "valor_comprado": {"$sum": {"$multiply": ["$quantidade_comprada", "$preco_unitario"]}},
            }},
            {"$lookup": {"from": "fornecedores", "localField": "_id",
                         "foreignField": "id_fornecedor", "as": "fornecedor"}},
            {"$unwind": "$fornecedor"},
            {"$project": {"_id": 0, "fornecedor": "$fornecedor.nome", "total_produtos": 1,
                          "qtd_comprada": 1, "valor_comprado": 1}},
            {"$sort": {"qtd_comprada": -1}},
        ]
        docs = self.db.aggregate("produtos", pipeline)
        for d in docs:
            d["valor_comprado"] = round(d["valor_comprado"], 2)
        console.tabela_documentos(docs, ["fornecedor", "total_produtos", "qtd_comprada", "valor_comprado"])

    def estoque_baixo(self):
        """Juncao: produtos com estoque <= minimo, com dados do fornecedor ($lookup)."""
        console.titulo("PRODUTOS COM ESTOQUE BAIXO")
        pipeline = [
            {"$match": {"$expr": {"$lte": ["$quantidade_estoque", "$estoque_minimo"]}}},
            {"$lookup": {"from": "fornecedores", "localField": "id_fornecedor",
                         "foreignField": "id_fornecedor", "as": "fornecedor"}},
            {"$unwind": "$fornecedor"},
            {"$project": {"_id": 0, "id_produto": 1, "produto": "$nome",
                          "estoque": "$quantidade_estoque", "minimo": "$estoque_minimo",
                          "faltam": {"$subtract": ["$estoque_minimo", "$quantidade_estoque"]},
                          "fornecedor": "$fornecedor.nome", "telefone": "$fornecedor.telefone"}},
            {"$sort": {"faltam": -1, "produto": 1}},
        ]
        docs = self.db.aggregate("produtos", pipeline)
        console.tabela_documentos(docs, ["id_produto", "produto", "estoque", "minimo",
                                         "faltam", "fornecedor", "telefone"])

    def produtos_fornecedores(self):
        """Juncao: todos os produtos com o fornecedor correspondente ($lookup)."""
        console.titulo("PRODUTOS E SEUS FORNECEDORES")
        pipeline = [
            {"$lookup": {"from": "fornecedores", "localField": "id_fornecedor",
                         "foreignField": "id_fornecedor", "as": "fornecedor"}},
            {"$unwind": "$fornecedor"},
            {"$project": {"_id": 0, "id_produto": 1, "produto": "$nome",
                          "preco": "$preco_unitario", "estoque": "$quantidade_estoque",
                          "comprada": "$quantidade_comprada",
                          "fornecedor": "$fornecedor.nome", "cnpj": "$fornecedor.cnpj"}},
            {"$sort": {"fornecedor": 1, "produto": 1}},
        ]
        docs = self.db.aggregate("produtos", pipeline)
        console.tabela_documentos(docs, ["id_produto", "produto", "preco", "estoque",
                                         "comprada", "fornecedor", "cnpj"])

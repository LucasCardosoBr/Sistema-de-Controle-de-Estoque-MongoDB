from conexion.mongo_queries import MongoQueries
from controller.controller_fornecedor import ControllerFornecedor
from model.produto import Produto
from utils import config, console

COLECAO = "produtos"


class ControllerProduto:
    def __init__(self):
        self.db = MongoQueries()
        self.ctrl_fornecedor = ControllerFornecedor()

    # ---------- consultas auxiliares ----------
    def buscar(self, id_produto):
        doc = self.db.find_one(COLECAO, {"id_produto": int(id_produto)})
        if not doc:
            return None
        fornecedor = self.ctrl_fornecedor.buscar(doc["id_fornecedor"])
        return Produto(doc["id_produto"], doc["nome"], float(doc["preco_unitario"]),
                       doc["quantidade_estoque"], doc["estoque_minimo"],
                       doc["quantidade_comprada"], fornecedor)

    def listar(self):
        """Lista produtos com o nome do fornecedor (aggregate com $lookup)."""
        docs = self.db.aggregate(COLECAO, [
            {"$lookup": {"from": "fornecedores", "localField": "id_fornecedor",
                         "foreignField": "id_fornecedor", "as": "fornecedor"}},
            {"$unwind": "$fornecedor"},
            {"$project": {"_id": 0, "id_produto": 1, "nome": 1, "quantidade_estoque": 1,
                          "fornecedor": "$fornecedor.nome"}},
            {"$sort": {"id_produto": 1}},
        ])
        console.tabela_documentos(docs, ["id_produto", "nome", "quantidade_estoque", "fornecedor"])
        return {str(d["id_produto"]) for d in docs}

    def _escolher_fornecedor(self, atual=None):
        """Lista fornecedores e retorna o objeto escolhido (None se nao houver nenhum)."""
        ids = self.ctrl_fornecedor.listar()
        if not ids:
            console.erro("Cadastre um fornecedor antes de cadastrar produtos.")
            return None
        if atual is not None:
            id_sel = console.ler_opcao(ids | {""}, f"  ID do fornecedor [{atual}]: ")
            id_sel = id_sel or str(atual)
        else:
            id_sel = console.ler_opcao(ids, "  ID do fornecedor: ")
        return self.ctrl_fornecedor.buscar(id_sel)

    # ---------- inserir ----------
    def inserir(self):
        console.titulo("INSERIR PRODUTO")
        fornecedor = self._escolher_fornecedor()
        if fornecedor is None:
            return
        nome = console.ler_texto("Nome do produto", max_len=100)
        preco = console.ler_decimal("Preço unitário (R$)")
        estoque = console.ler_inteiro("Quantidade em estoque")
        minimo = console.ler_inteiro("Estoque mínimo")
        comprada = console.ler_inteiro("Quantidade comprada (total)")

        novo_id = self.db.proximo_id(COLECAO, "id_produto")
        self.db.insert_one(COLECAO, {
            "id_produto": novo_id, "nome": nome, "preco_unitario": preco,
            "quantidade_estoque": estoque, "estoque_minimo": minimo,
            "quantidade_comprada": comprada,
            "id_fornecedor": int(fornecedor.get_id_fornecedor()),
        })
        console.sucesso("Produto inserido:")
        print("  " + self.buscar(novo_id).to_string())

    # ---------- atualizar ----------
    def atualizar(self):
        console.titulo("ATUALIZAR PRODUTO")
        ids = self.listar()
        if not ids:
            return
        id_sel = console.ler_opcao(ids | {"0"}, "  ID do produto (0 cancela): ")
        if id_sel == "0":
            return
        prod = self.buscar(id_sel)
        print("  Atual: " + prod.to_string())
        print(config.MENU_ATUALIZAR)
        modo = console.ler_opcao({"0", "1", "2"})
        if modo == "0":
            return

        campos = ["nome", "preco", "estoque", "minimo", "comprada", "fornecedor"]
        if modo == "2":
            print("  Campos: 1-Nome  2-Preço  3-Estoque  4-Estoque mínimo  5-Qtd comprada  6-Fornecedor")
            campos = [campos[int(console.ler_opcao({"1", "2", "3", "4", "5", "6"})) - 1]]

        for campo in campos:
            if campo == "nome":
                prod.set_nome(console.ler_texto("Nome", atual=prod.get_nome(), max_len=100))
            elif campo == "preco":
                prod.set_preco_unitario(console.ler_decimal("Preço unitário", atual=prod.get_preco_unitario()))
            elif campo == "estoque":
                prod.set_quantidade_estoque(console.ler_inteiro("Quantidade em estoque", atual=prod.get_quantidade_estoque()))
            elif campo == "minimo":
                prod.set_estoque_minimo(console.ler_inteiro("Estoque mínimo", atual=prod.get_estoque_minimo()))
            elif campo == "comprada":
                prod.set_quantidade_comprada(console.ler_inteiro("Quantidade comprada", atual=prod.get_quantidade_comprada()))
            elif campo == "fornecedor":
                novo = self._escolher_fornecedor(prod.get_fornecedor().get_id_fornecedor())
                if novo is not None:
                    prod.set_fornecedor(novo)

        self.db.update_one(COLECAO, {"id_produto": int(prod.get_id_produto())}, {
            "nome": prod.get_nome(),
            "preco_unitario": prod.get_preco_unitario(),
            "quantidade_estoque": prod.get_quantidade_estoque(),
            "estoque_minimo": prod.get_estoque_minimo(),
            "quantidade_comprada": prod.get_quantidade_comprada(),
            "id_fornecedor": int(prod.get_fornecedor().get_id_fornecedor()),
        })
        console.sucesso("Produto atualizado:")
        print("  " + self.buscar(prod.get_id_produto()).to_string())

    # ---------- excluir ----------
    def excluir(self):
        console.titulo("REMOVER PRODUTO")
        ids = self.listar()
        if not ids:
            return
        id_sel = console.ler_opcao(ids | {"0"}, "  ID do produto (0 cancela): ")
        if id_sel == "0":
            return
        print("  " + self.buscar(id_sel).to_string())
        if not console.confirmar("Deseja realmente remover este produto?"):
            console.aviso("Remoção cancelada.")
            return
        # "produtos" nao e referenciada por nenhuma outra coleção.
        self.db.delete_one(COLECAO, {"id_produto": int(id_sel)})
        console.sucesso("Produto removido.")

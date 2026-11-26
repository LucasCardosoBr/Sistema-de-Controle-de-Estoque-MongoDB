from conexion.mongo_queries import MongoQueries
from model.fornecedor import Fornecedor
from utils import config, console

COLECAO = "fornecedores"


class ControllerFornecedor:
    def __init__(self):
        self.db = MongoQueries()

    # ---------- consultas auxiliares ----------
    def existe(self, id_fornecedor):
        return self.db.count(COLECAO, {"id_fornecedor": int(id_fornecedor)}) > 0

    def cnpj_existe(self, cnpj, ignorar_id=None):
        filtro = {"cnpj": cnpj}
        if ignorar_id is not None:
            filtro["id_fornecedor"] = {"$ne": int(ignorar_id)}
        return self.db.count(COLECAO, filtro) > 0

    def buscar(self, id_fornecedor):
        doc = self.db.find_one(COLECAO, {"id_fornecedor": int(id_fornecedor)})
        if not doc:
            return None
        return Fornecedor(doc["id_fornecedor"], doc["nome"], doc["cnpj"],
                          doc.get("telefone") or "", doc.get("email") or "")

    def listar(self):
        """Mostra a lista (campo principal + campos descritivos) e devolve os ids validos."""
        docs = self.db.find(COLECAO, projecao={"_id": 0, "id_fornecedor": 1, "nome": 1, "cnpj": 1},
                            ordem=[("id_fornecedor", 1)])
        console.tabela_documentos(docs, ["id_fornecedor", "nome", "cnpj"])
        return {str(d["id_fornecedor"]) for d in docs}

    def _pedir_cnpj(self, atual=None, ignorar_id=None):
        while True:
            cnpj = console.ler_texto("CNPJ (ex.: 12.345.678/0001-90)", atual=atual, max_len=18)
            if self.cnpj_existe(cnpj, ignorar_id):
                console.erro("Já existe um fornecedor com esse CNPJ.")
                atual = None
                continue
            return cnpj

    # ---------- inserir ----------
    def inserir(self):
        console.titulo("INSERIR FORNECEDOR")
        nome = console.ler_texto("Nome", max_len=100)
        cnpj = self._pedir_cnpj()
        telefone = console.ler_texto("Telefone (opcional)", obrigatorio=False, max_len=20)
        email = console.ler_texto("Email (opcional)", obrigatorio=False, max_len=100)

        novo_id = self.db.proximo_id(COLECAO, "id_fornecedor")
        self.db.insert_one(COLECAO, {
            "id_fornecedor": novo_id, "nome": nome, "cnpj": cnpj,
            "telefone": telefone or None, "email": email or None,
        })
        console.sucesso("Fornecedor inserido:")
        print("  " + self.buscar(novo_id).to_string())

    # ---------- atualizar ----------
    def atualizar(self):
        console.titulo("ATUALIZAR FORNECEDOR")
        ids = self.listar()
        if not ids:
            return
        id_sel = console.ler_opcao(ids | {"0"}, "  ID do fornecedor (0 cancela): ")
        if id_sel == "0":
            return
        forn = self.buscar(id_sel)
        print("  Atual: " + forn.to_string())
        print(config.MENU_ATUALIZAR)
        modo = console.ler_opcao({"0", "1", "2"})
        if modo == "0":
            return

        campos = ["nome", "cnpj", "telefone", "email"]
        if modo == "2":
            print("  Campos: 1-Nome  2-CNPJ  3-Telefone  4-Email")
            campos = [campos[int(console.ler_opcao({"1", "2", "3", "4"})) - 1]]

        for campo in campos:
            if campo == "nome":
                forn.set_nome(console.ler_texto("Nome", atual=forn.get_nome(), max_len=100))
            elif campo == "cnpj":
                forn.set_cnpj(self._pedir_cnpj(forn.get_cnpj(), forn.get_id_fornecedor()))
            elif campo == "telefone":
                forn.set_telefone(console.ler_texto("Telefone", obrigatorio=False,
                                                    atual=forn.get_telefone() or None, max_len=20))
            elif campo == "email":
                forn.set_email(console.ler_texto("Email", obrigatorio=False,
                                                 atual=forn.get_email() or None, max_len=100))

        self.db.update_one(COLECAO, {"id_fornecedor": int(forn.get_id_fornecedor())}, {
            "nome": forn.get_nome(), "cnpj": forn.get_cnpj(),
            "telefone": forn.get_telefone() or None, "email": forn.get_email() or None,
        })
        console.sucesso("Fornecedor atualizado:")
        print("  " + self.buscar(forn.get_id_fornecedor()).to_string())

    # ---------- excluir ----------
    def excluir(self):
        console.titulo("REMOVER FORNECEDOR")
        ids = self.listar()
        if not ids:
            return
        id_sel = console.ler_opcao(ids | {"0"}, "  ID do fornecedor (0 cancela): ")
        if id_sel == "0":
            return
        print("  " + self.buscar(id_sel).to_string())
        if not console.confirmar("Deseja realmente remover este fornecedor?"):
            console.aviso("Remoção cancelada.")
            return

        filhos = self.db.count("produtos", {"id_fornecedor": int(id_sel)})
        if filhos > 0:
            console.aviso(f"Este fornecedor possui {filhos} produto(s) vinculado(s).")
            if not console.confirmar("Remover também os produtos vinculados?"):
                console.aviso("Não é possível remover o fornecedor enquanto houver produtos. Cancelado.")
                return
            self.db.delete_many("produtos", {"id_fornecedor": int(id_sel)})
            console.sucesso(f"{filhos} produto(s) removido(s).")

        self.db.delete_one(COLECAO, {"id_fornecedor": int(id_sel)})
        console.sucesso("Fornecedor removido.")

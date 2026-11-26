from conexion.mongo_queries import MongoQueries
from utils import config, console


class SplashScreen:
    def __init__(self):
        self.db = MongoQueries()

    def _total(self, colecao):
        # db.<colecao>.countDocuments({})
        return self.db.count(colecao)

    def exibir(self):
        console.limpar()
        print(console.azul("""
  ╔══════════════════════════════════════════════════════════╗
  ║                                                          ║
  ║        SISTEMA DE CONTROLE DE ESTOQUE  (MongoDB)         ║
  ║                                                          ║
  ╚══════════════════════════════════════════════════════════╝"""))
        print(f"\n  Aplicação : {config.NOME_SISTEMA}")
        print(f"  Disciplina: {config.DISCIPLINA}")
        print(f"  Professor : {config.PROFESSOR}")
        print(f"  Semestre  : {config.SEMESTRE}")
        print("  Criado por: " + ", ".join(config.INTEGRANTES))

        print("\n  Total de documentos existentes:")
        for i, colecao in enumerate(("fornecedores", "produtos"), start=1):
            total = self._total(colecao)
            marca = console.verde("com documentos") if total else console.amarelo("vazia")
            print(f"    {i} - {colecao:<13}: {total:>4}  ({marca})")

"""Acesso ao MongoDB usando pymongo (sem ODM).

As operacoes usam os comandos nativos do MongoDB (find, insert_one, update_one,
delete_one, count_documents, aggregate). A conexao e aberta antes de cada
execucao e fechada em seguida.
"""
from pymongo import MongoClient

from utils import config


class MongoQueries:
    def __init__(self):
        self.client = None
        self.db = None

    def connect(self):
        self.client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=4000)
        self.db = self.client[config.MONGO_DB]
        return self.db

    def close(self):
        if self.client is not None:
            self.client.close()
            self.client = None
            self.db = None

    # ---------- operacoes genericas ----------
    def find(self, colecao, filtro=None, projecao=None, ordem=None):
        """db.colecao.find(filtro, projecao).sort(ordem) -> lista de dicts."""
        db = self.connect()
        try:
            cursor = db[colecao].find(filtro or {}, projecao or {"_id": 0})
            if ordem:
                cursor = cursor.sort(ordem)
            return list(cursor)
        finally:
            self.close()

    def find_one(self, colecao, filtro, ordem=None):
        db = self.connect()
        try:
            return db[colecao].find_one(filtro, {"_id": 0}, sort=ordem)
        finally:
            self.close()

    def count(self, colecao, filtro=None):
        """db.colecao.countDocuments(filtro)."""
        db = self.connect()
        try:
            return db[colecao].count_documents(filtro or {})
        finally:
            self.close()

    def proximo_id(self, colecao, campo):
        """Maior valor atual do campo + 1 (equivale a uma sequence)."""
        doc = self.find_one(colecao, {}, ordem=[(campo, -1)])
        return (doc[campo] + 1) if doc else 1

    def insert_one(self, colecao, documento):
        db = self.connect()
        try:
            db[colecao].insert_one(dict(documento))
        finally:
            self.close()

    def update_one(self, colecao, filtro, novos_valores):
        """db.colecao.updateOne(filtro, {$set: novos_valores})."""
        db = self.connect()
        try:
            return db[colecao].update_one(filtro, {"$set": novos_valores}).matched_count
        finally:
            self.close()

    def delete_one(self, colecao, filtro):
        db = self.connect()
        try:
            return db[colecao].delete_one(filtro).deleted_count
        finally:
            self.close()

    def delete_many(self, colecao, filtro):
        db = self.connect()
        try:
            return db[colecao].delete_many(filtro).deleted_count
        finally:
            self.close()

    def aggregate(self, colecao, pipeline):
        """db.colecao.aggregate(pipeline) -> lista de dicts."""
        db = self.connect()
        try:
            return list(db[colecao].aggregate(pipeline))
        finally:
            self.close()

# Sistema de Controle de Estoque (MongoDB)

Versão não relacional do projeto da C2. Aplicação de console em **Python** integrada ao **MongoDB**, que controla **produtos** e **fornecedores**, com relatórios de estoque baixo e de quantidade comprada.

- **Disciplina:** Banco de Dados — 2026/2
- **Professor:** Howard Roatti
- **Grupo:** Lucas Cardoso

Projeto da C2 (Oracle): https://github.com/LucasCardosoBr/Sistema-de-Controle-de-Estoque

## Funcionalidades

| Menu | O que faz |
|---|---|
| Relatórios | 1) quantidade e valor comprado por fornecedor (`$group`); 2) produtos com estoque baixo (`$lookup`); 3) produtos com seus fornecedores (`$lookup`) |
| Inserir documentos | Escolhe a coleção, pede cada atributo, insere e pergunta se deseja continuar |
| Remover documentos | Lista os documentos, pede confirmação e, se o fornecedor tiver produtos, avisa e oferece remover os produtos junto |
| Atualizar documentos | Altera todos os campos (Enter mantém o atual) ou um campo à escolha e exibe o documento atualizado |
| Sair | Encerra o programa |

Ao iniciar, a splash screen mostra o nome do sistema, o grupo e o total de documentos de cada coleção (`count_documents`).

## Modelo de dados

Diagrama relacional em [`docs/diagrama.pdf`](docs/diagrama.pdf) (fonte Mermaid em [`docs/diagrama.mmd`](docs/diagrama.mmd)).

`FORNECEDORES (1) ── fornece ──< (N) PRODUTOS`

No MongoDB, cada tabela vira uma coleção com o mesmo nome. A relação é feita por **referência**: o documento de `produtos` guarda o `id_fornecedor`. Os ids inteiros do modelo relacional são mantidos.

```json
// fornecedores
{ "id_fornecedor": 1, "nome": "Distribuidora Alfa", "cnpj": "11.111.111/0001-11",
  "telefone": "(27) 3000-1111", "email": "contato@alfa.com.br" }

// produtos
{ "id_produto": 1, "nome": "Caneta azul", "preco_unitario": 2.5, "quantidade_estoque": 8,
  "estoque_minimo": 20, "quantidade_comprada": 200, "id_fornecedor": 2 }
```

## Estrutura

```
.
├── README.md
├── PROMPTS.md
├── requirements.txt
├── .env.example
├── docs/            diagrama.mmd, diagrama.pdf, diagrama.png
├── scripts/         01_migrar_oracle_para_mongo.py (cria as coleções e migra os dados)
└── src/
    ├── main.py
    ├── conexion/    mongo_queries.py
    ├── model/       fornecedor.py, produto.py
    ├── controller/  controller_fornecedor.py, controller_produto.py
    ├── reports/     relatorios.py
    └── utils/       config.py, console.py, splash_screen.py
```

Não há ODM: as operações usam os comandos nativos do MongoDB por meio do `pymongo` (`find`, `insert_one`, `update_one`, `delete_one`, `count_documents`, `aggregate`).

## Como executar (Linux, VM LabDatabase)

O MongoDB roda no container `database_services-mongo-1` (porta 27017) da VM.

1. **Garanta que o MongoDB está no ar:**

   ```bash
   docker ps
   docker start database_services-mongo-1   # se o container estiver parado
   ```

2. **Clonar e instalar dependências** (Python 3.9+):

   ```bash
   git clone https://github.com/LucasCardosoBr/Sistema-de-Controle-de-Estoque-MongoDB.git
   cd Sistema-de-Controle-de-Estoque-MongoDB
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configurar a conexão:**

   ```bash
   cp .env.example .env
   nano .env
   ```

   Ajuste `MONGO_URI` e `MONGO_DB` se necessário. Os dados do Oracle (`ORACLE_*`) só são usados pelo script de migração.

4. **Criar as coleções e migrar os dados da C2.** Requer o Oracle no ar com as tabelas da C2 criadas (veja o repositório da C2):

   ```bash
   python3 scripts/01_migrar_oracle_para_mongo.py            # não sobrescreve coleções que já têm documentos
   python3 scripts/01_migrar_oracle_para_mongo.py --recriar  # apaga e recria as coleções
   ```

   O script conecta no Oracle, consulta `FORNECEDORES` e `PRODUTOS`, conecta no MongoDB, cria as coleções `fornecedores` e `produtos` (com índices únicos) e insere um documento por registro.

5. **Executar**

   ```bash
   python3 src/main.py
   ```

## Solução de problemas

- **"Não foi possível conectar ao MongoDB":** o container está parado (`docker start database_services-mongo-1`) ou `MONGO_URI` está errado.
- **Coleções vazias na splash screen:** rode o script de migração (passo 4).
- **`externally-managed-environment` no pip:** use o ambiente virtual (`python3 -m venv .venv`) como no passo 2.
- **Erro de autenticação no MongoDB:** se o container exigir usuário e senha, use `MONGO_URI=mongodb://usuario:senha@localhost:27017`.

## Vídeo demonstrativo

<!-- Cole aqui o link do vídeo no YouTube -->

# DER — banco `clinica_veterinaria.db` (versão 4)

Gerado automaticamente por `tools/gerar_der_mermaid.py` a partir do banco real
(chaves estrangeiras simples já cobertas por uma chave composta são omitidas do desenho).
O GitHub e o VS Code (com a extensão *Markdown Preview Mermaid Support*) desenham o diagrama abaixo.
Para exportar como imagem, cole o bloco em <https://mermaid.live>.

```mermaid
erDiagram
    Profissional ||--o{ Agendamento : "ID_Profissional"
    Animal ||--o{ Agendamento : "ID_Animal+ID_Cliente"
    Cliente ||--o{ Agendamento : "ID_Cliente"
    Servico ||--o{ Agendamento : "ID_Servico"
    Historico_saude ||--o{ Anexo_midia : "id_historico"
    Cliente ||--o{ Animal : "ID_cliente"
    Agendamento ||--o{ Historico_saude : "ID_Agendamento+ID_animal"
    Profissional ||--o{ Historico_saude : "ID_Profissional"
    Animal ||--o{ Historico_saude : "ID_animal"
    Cliente ||--o{ Notificacao : "ID_Cliente"
    Agendamento ||--o{ Notificacao : "ID_Agendamento"
    Servico ||--o{ Profissional_Servico : "ID_Servico"
    Profissional ||--o{ Profissional_Servico : "ID_Profissional"
    Animal ||--o{ Triagem_IA : "ID_Animal+ID_Cliente"
    Agendamento {
        INTEGER ID_Agendamento PK
        DATETIME Data_Hora
        VARCHAR status
        INT ID_Servico FK
        INT ID_Cliente FK
        INT ID_Animal FK
        INT ID_Profissional FK
    }
    Anexo_midia {
        INTEGER Id_anexo PK
        INT id_historico FK
        VARCHAR url_midia
        VARCHAR tipo_midia
    }
    Animal {
        INTEGER ID_animal PK
        INT ID_cliente FK
        VARCHAR nome
        VARCHAR especie
        VARCHAR raca
        DATE data_nascimento
        CHAR sexo
        VARCHAR porte
        INTEGER Ativo
    }
    Cliente {
        INTEGER ID_Cliente PK
        VARCHAR Nome
        VARCHAR Endereco
        VARCHAR Telefone
        VARCHAR CPF
        VARCHAR Email
        DATETIME Data_Cadastro
        INTEGER Ativo
        TEXT Senha_hash
    }
    Historico_saude {
        INTEGER ID_historico PK
        INT ID_animal FK
        INT ID_Profissional FK
        INT ID_Agendamento FK
        DATETIME data_registro
        VARCHAR tipo_registro
        TEXT descricao
        INTEGER Ativo
    }
    Log_alteracao {
        INTEGER ID_Log PK
        DATETIME Data_Hora
        VARCHAR Usuario
        VARCHAR Tabela
        INT ID_Registro
        VARCHAR Acao
        TEXT Detalhes
    }
    Notificacao {
        INTEGER ID_Notificacao PK
        INT ID_Agendamento FK
        INT ID_Cliente FK
        VARCHAR Canal
        TEXT Mensagem
        DATETIME Data_Envio
        INTEGER Lida
    }
    Profissional {
        INTEGER ID_Profissional PK
        VARCHAR Nome
        VARCHAR CRMV
        VARCHAR Especialidade
        VARCHAR Telefone
        INTEGER Ativo
    }
    Profissional_Servico {
        INT ID_Profissional PK,FK
        INT ID_Servico PK,FK
    }
    Servico {
        INTEGER Id_servico PK
        VARCHAR Nome_Servico
        TEXT Descricao
        VARCHAR Categoria
        INT duracao_min
        DECIMAL Preco
        INTEGER Ativo
    }
    Triagem_IA {
        INTEGER ID_Triagem PK
        INT ID_Animal FK
        INT ID_Cliente FK
        DATETIME Data_Hora
        TEXT Sintomas
        VARCHAR Duracao
        TEXT Respostas
        INTEGER Tem_Foto
        VARCHAR Urgencia_Regra
        VARCHAR Urgencia_IA
        VARCHAR Urgencia_Final
        TEXT Resultado
        VARCHAR Origem
        VARCHAR Status
        TEXT Observacao_Clinica
        VARCHAR Revisada_Por
        DATETIME Revisada_Em
    }
    Usuario_admin {
        INTEGER ID_Usuario PK
        VARCHAR Nome
        VARCHAR Login
        TEXT Senha_hash
        INTEGER Ativo
    }
```

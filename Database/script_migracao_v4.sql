-- ============================================================================
-- Script de Migração v4 - Triagem veterinária assistida por IA
-- Aplica sobre um banco já na versão 3. Executado automaticamente pelo sistema
-- (db.py), uma única vez, controlado por PRAGMA user_version.
--
-- Cria a tabela Triagem_IA: cada triagem feita pelo tutor (texto + respostas),
-- o resultado e a revisão da clínica. A FOTO NÃO É GRAVADA (só o indicador Tem_Foto).
--
-- Valores de urgência (ASCII, para comparar no código sem depender de acentos):
--   emergencia | prioritaria | rotina | nao_avaliada
-- ============================================================================

PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS Triagem_IA (
    ID_Triagem         INTEGER PRIMARY KEY AUTOINCREMENT,
    ID_Animal          INT NOT NULL,
    ID_Cliente         INT NOT NULL,
    Data_Hora          DATETIME NOT NULL,
    Sintomas           TEXT NOT NULL,
    Duracao            VARCHAR(10),
    Respostas          TEXT,                       -- JSON com as perguntas rápidas
    Tem_Foto           INTEGER NOT NULL DEFAULT 0, -- 0/1 (a imagem não é guardada)
    Urgencia_Regra     VARCHAR(15),                -- decidida pelas regras fixas (pode ser nula)
    Urgencia_IA        VARCHAR(15),                -- decidida pela IA (nula se a IA não respondeu)
    Urgencia_Final     VARCHAR(15) NOT NULL
        CHECK (Urgencia_Final IN ('emergencia', 'prioritaria', 'rotina', 'nao_avaliada')),
    Resultado          TEXT NOT NULL,              -- JSON mostrado ao tutor
    Origem             VARCHAR(10) NOT NULL
        CHECK (Origem IN ('gemini', 'simulado', 'regra')),
    Status             VARCHAR(10) NOT NULL DEFAULT 'Pendente'
        CHECK (Status IN ('Pendente', 'Revisada')),
    Observacao_Clinica TEXT,
    Revisada_Por       VARCHAR(100),
    Revisada_Em        DATETIME,
    -- o animal precisa pertencer ao cliente (mesma regra usada em Agendamento)
    FOREIGN KEY (ID_Animal, ID_Cliente) REFERENCES Animal(ID_animal, ID_cliente)
        ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_triagem_cliente_data ON Triagem_IA(ID_Cliente, Data_Hora);
CREATE INDEX IF NOT EXISTS idx_triagem_status       ON Triagem_IA(Status, Urgencia_Final);
CREATE INDEX IF NOT EXISTS idx_triagem_animal       ON Triagem_IA(ID_Animal);

-- Registro clínico: não se apaga (mesma política das demais tabelas)
CREATE TRIGGER IF NOT EXISTS trg_block_delete_triagem_ia
BEFORE DELETE ON Triagem_IA
BEGIN
    SELECT RAISE(ABORT, 'Operacao DELETE nao permitida na tabela Triagem_IA. Utilize apenas consulta, inclusao e alteracao.');
END;

COMMIT;

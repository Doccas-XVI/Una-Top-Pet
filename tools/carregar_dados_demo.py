"""
Carrega dados de DEMONSTRAÇÃO (clientes, animais, serviços, profissionais,
agendamentos e histórico) para as telas ficarem com cara de uso real.

Uso (na pasta do projeto):
    python tools/carregar_dados_demo.py

- É OPCIONAL e pode ser rodado mais de uma vez (não duplica registros).
- Todos os dados são fictícios. Os tutores de demonstração entram no app com a
  senha 123456 (e-mails @example.com).
- As datas dos agendamentos futuros são calculadas a partir de hoje, em dias úteis,
  e passam pelas mesmas regras do sistema (horário de funcionamento, conflito etc.).
- Isto altera o arquivo do banco: não faça commit do .db depois de rodar.
"""
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from werkzeug.security import generate_password_hash  # noqa: E402

import db as banco  # noqa: E402
import regras  # noqa: E402

SENHA_TUTORES = banco.SENHA_DEMO_TUTOR

SERVICOS = [  # nome, categoria, duração (min), preço, descrição
    ("Banho e Tosa", "Estética", 60, 85.00, "Banho com secagem e tosa higiênica"),
    ("Exame de Sangue", "Exame", 30, 180.00, "Hemograma completo"),
    ("Consulta Cirúrgica", "Especialidade", 45, 200.00, "Avaliação pré-operatória"),
]
PROFISSIONAIS = [  # nome, registro, especialidade, telefone
    ("Marcos Tosador", "EST-0001", "Estética animal", "(31) 98888-0001"),
]
HABILITACOES = {  # profissional (nome começa com) -> serviços
    "Dr. Lucas": ["Exame de Sangue"],
    "Dra. Fernanda": ["Consulta Cirúrgica", "Consulta Clínica Geral", "Exame de Sangue"],
    "Marcos": ["Banho e Tosa"],
}
CLIENTES = [  # nome, cpf, telefone, e-mail, endereço
    ("Bruno Carvalho", "987.654.321-00", "(31) 99999-0101", "bruno.carvalho@example.com", "Rua das Acácias, 120 - Savassi"),
    ("Camila Rocha", "876.543.210-11", "(31) 99999-0202", "camila.rocha@example.com", "Av. Brasil, 455 - Funcionários"),
    ("Diego Martins", "765.432.109-22", "(31) 99999-0303", "diego.martins@example.com", "Rua Bahia, 78 - Lourdes"),
]
ANIMAIS = [  # e-mail do tutor, nome, espécie, raça, nascimento, sexo, porte
    ("bruno.carvalho@example.com", "Pipoca", "Felina", "SRD", "2024-03-10", "F", "Pequeno"),
    ("bruno.carvalho@example.com", "Rex", "Canina", "Labrador", "2020-06-01", "M", "Grande"),
    ("camila.rocha@example.com", "Nina", "Canina", "Poodle", "2022-09-15", "F", "Pequeno"),
    ("diego.martins@example.com", "Bidu", "Canina", "Beagle", "2019-02-20", "M", "Médio"),
]
# Agendamentos futuros: (animal, serviço, profissional começa com, dias úteis à frente, hora)
FUTUROS = [
    ("Pipoca", "Banho e Tosa", "Marcos", 1, 9),
    ("Rex", "Consulta Clínica Geral", "Dr. Lucas", 2, 10),
    ("Nina", "Exame de Sangue", "Dra. Fernanda", 2, 14),
    ("Bidu", "Vacinação Polivalente V10", "Dr. Lucas", 3, 11),
]
# Já realizados, com registro no histórico:
# (animal, serviço, profissional, dias úteis atrás, hora, tipo, descrição, anexo)
REALIZADOS = [
    ("Bidu", "Consulta Clínica Geral", "Dr. Lucas", 8, 15, "Atendimento Clínico",
     "Consulta de rotina. Peso estável, boa disposição e sem queixas. Orientado manter a alimentação atual.", None),
    ("Nina", "Vacinação Polivalente V10", "Dr. Lucas", 6, 10, "Vacina",
     "Aplicada a dose da vacina polivalente V10. Sem reações no pós-vacina imediato.", "carteira_vacinacao_nina.pdf"),
    ("Rex", "Consulta Dermatológica", "Dr. Gabriel", 4, 14, "Consulta Especializada",
     "Quadro compatível com dermatite alérgica leve. Orientado banho com shampoo específico e retorno em 15 dias.", None),
]
# Cancelado: (animal, serviço, profissional, dias úteis à frente, hora)
CANCELADOS = [("Bidu", "Banho e Tosa", "Marcos", 4, 9)]


def dia_util(n):
    """Hoje (Brasília) + n dias úteis; n negativo = para trás. Só segunda a sexta."""
    d = regras.agora().date()
    passo = 1 if n >= 0 else -1
    falta = abs(n)
    while falta:
        d += timedelta(days=passo)
        if d.weekday() < 5:
            falta -= 1
    return d


def main():
    banco.migrar()
    con = banco.conectar()
    novos = {"servicos": 0, "profissionais": 0, "clientes": 0, "animais": 0, "agendamentos": 0, "historicos": 0}

    def um(sql, *p):
        r = con.execute(sql, p).fetchone()
        return r[0] if r else None

    for nome, cat, dur, preco, desc in SERVICOS:
        novos["servicos"] += con.execute(
            "INSERT OR IGNORE INTO Servico (Nome_Servico, Categoria, duracao_min, Preco, Descricao) VALUES (?,?,?,?,?)",
            (nome, cat, dur, preco, desc)).rowcount
    for nome, crmv, esp, tel in PROFISSIONAIS:
        novos["profissionais"] += con.execute(
            "INSERT OR IGNORE INTO Profissional (Nome, CRMV, Especialidade, Telefone) VALUES (?,?,?,?)",
            (nome, crmv, esp, tel)).rowcount
    for inicio, servicos in HABILITACOES.items():
        pid = um("SELECT ID_Profissional FROM Profissional WHERE Nome LIKE ?", inicio + "%")
        for s in servicos:
            sid = um("SELECT Id_servico FROM Servico WHERE Nome_Servico=?", s)
            if pid and sid:
                con.execute("INSERT OR IGNORE INTO Profissional_Servico VALUES (?,?)", (pid, sid))

    senha_hash = generate_password_hash(SENHA_TUTORES)
    for nome, cpf, tel, email, end in CLIENTES:
        novos["clientes"] += con.execute(
            "INSERT OR IGNORE INTO Cliente (Nome, Endereco, Telefone, CPF, Email, Senha_hash) VALUES (?,?,?,?,?,?)",
            (nome, end, tel, cpf, email, senha_hash)).rowcount
    for email, nome, esp, raca, nasc, sexo, porte in ANIMAIS:
        cid = um("SELECT ID_Cliente FROM Cliente WHERE lower(Email)=?", email)
        if cid and not um("SELECT 1 FROM Animal WHERE ID_cliente=? AND nome=?", cid, nome):
            con.execute("INSERT INTO Animal (ID_cliente, nome, especie, raca, data_nascimento, sexo, porte) "
                        "VALUES (?,?,?,?,?,?,?)", (cid, nome, esp, raca, nasc, sexo, porte))
            novos["animais"] += 1
    con.commit()

    def achar(animal, servico, prof):
        a = con.execute("SELECT ID_animal, ID_cliente FROM Animal WHERE nome=? ORDER BY ID_animal", (animal,)).fetchone()
        s = um("SELECT Id_servico FROM Servico WHERE Nome_Servico=?", servico)
        p = um("SELECT ID_Profissional FROM Profissional WHERE Nome LIKE ?", prof + "%")
        return (a["ID_animal"], a["ID_cliente"], s, p) if a and s and p else None

    # Só semeia agendamentos de tutores que ainda não têm nenhum (mantém o script repetível)
    donos_com_agenda = {r[0] for r in con.execute("SELECT DISTINCT ID_Cliente FROM Agendamento")}
    demo_emails = {c[3] for c in CLIENTES}
    demo_ids = {um("SELECT ID_Cliente FROM Cliente WHERE lower(Email)=?", e) for e in demo_emails}

    def pode(animal_id_cliente):
        return animal_id_cliente in demo_ids and animal_id_cliente not in donos_com_agenda

    for animal, servico, prof, dias, hora, tipo, desc, anexo in REALIZADOS:
        ids = achar(animal, servico, prof)
        if not ids or not pode(ids[1]):
            continue
        aid, cid, sid, pid = ids
        data = f"{dia_util(-dias)} {hora:02d}:00:00"
        cur = con.execute(
            "INSERT INTO Agendamento (Data_Hora, status, ID_Servico, ID_Cliente, ID_Animal, ID_Profissional) "
            "VALUES (?, 'Realizado', ?, ?, ?, ?)", (data, sid, cid, aid, pid))
        novos["agendamentos"] += 1
        h = con.execute(
            "INSERT INTO Historico_saude (ID_animal, ID_Profissional, ID_Agendamento, data_registro, tipo_registro, descricao) "
            "VALUES (?,?,?,?,?,?)", (aid, pid, cur.lastrowid, data, tipo, desc))
        novos["historicos"] += 1
        if anexo:
            con.execute("INSERT INTO Anexo_midia (id_historico, url_midia, tipo_midia) VALUES (?,?, 'pdf')", (h.lastrowid, anexo))

    for animal, servico, prof, dias, hora in FUTUROS:
        ids = achar(animal, servico, prof)
        if not ids or not pode(ids[1]):
            continue
        aid, cid, sid, pid = ids
        dt = regras.parse_datahora(f"{dia_util(dias)} {hora:02d}:00")
        erros = regras.validar_agendamento(con, cid, aid, pid, sid, dt)
        if erros:
            print(f"  (pulado) {animal} - {servico}: {' '.join(erros)}")
            continue
        con.execute("INSERT INTO Agendamento (Data_Hora, status, ID_Servico, ID_Cliente, ID_Animal, ID_Profissional) "
                    "VALUES (?, 'Agendado', ?, ?, ?, ?)", (regras.para_banco(dt), sid, cid, aid, pid))
        novos["agendamentos"] += 1

    for animal, servico, prof, dias, hora in CANCELADOS:
        ids = achar(animal, servico, prof)
        if not ids or not pode(ids[1]):
            continue
        aid, cid, sid, pid = ids
        con.execute("INSERT INTO Agendamento (Data_Hora, status, ID_Servico, ID_Cliente, ID_Animal, ID_Profissional) "
                    "VALUES (?, 'Cancelado', ?, ?, ?, ?)",
                    (f"{dia_util(dias)} {hora:02d}:00:00", sid, cid, aid, pid))
        novos["agendamentos"] += 1

    if any(novos.values()):
        con.execute("INSERT INTO Log_alteracao (Data_Hora, Usuario, Tabela, ID_Registro, Acao, Detalhes) "
                    "VALUES (?, 'sistema', 'Banco', NULL, 'dados_demo', ?)", (regras.agora_banco(), str(novos)))
    con.commit()
    con.close()
    print("Dados de demonstração carregados:", novos)
    print(f"Tutores de demonstração: e-mails @example.com, senha {SENHA_TUTORES}")


if __name__ == "__main__":
    main()

"""
seguranca.py - Limite de tentativas de login (admin e tutor).

As tentativas ficam na própria tabela Log_alteracao (Tabela='Login'), então o
bloqueio sobrevive a reinicializações do servidor e não exige mudança no banco.
Regra: 5 senhas erradas seguidas para o mesmo login/e-mail em 10 minutos
bloqueiam novas tentativas até as falhas antigas saírem da janela.
Um login correto zera a contagem.
"""
from datetime import timedelta

import regras

MAX_FALHAS = 5
JANELA_MIN = 10
MENSAGEM_BLOQUEIO = "Muitas tentativas incorretas. Tente novamente em alguns minutos."


def _chave(canal, identificador):
    return f"{canal}:{(identificador or '').strip().lower()[:80]}"


def bloqueado(db, canal, identificador):
    chave = _chave(canal, identificador)
    desde = (regras.agora() - timedelta(minutes=JANELA_MIN)).strftime(regras.FORMATO_DATAHORA)
    ultimo_ok = db.execute(
        "SELECT COALESCE(MAX(ID_Log), 0) FROM Log_alteracao "
        "WHERE Tabela='Login' AND Acao='login_ok' AND Detalhes=?", (chave,)).fetchone()[0]
    falhas = db.execute(
        "SELECT COUNT(*) FROM Log_alteracao WHERE Tabela='Login' AND Acao='login_falha' "
        "AND Detalhes=? AND Data_Hora>=? AND ID_Log>?", (chave, desde, ultimo_ok)).fetchone()[0]
    return falhas >= MAX_FALHAS


def registrar(db, canal, identificador, sucesso):
    """Grava o resultado da tentativa. Nunca grava a senha."""
    db.execute(
        "INSERT INTO Log_alteracao (Data_Hora, Usuario, Tabela, ID_Registro, Acao, Detalhes) "
        "VALUES (?, 'anonimo', 'Login', NULL, ?, ?)",
        (regras.agora_banco(), "login_ok" if sucesso else "login_falha", _chave(canal, identificador)))
    db.commit()

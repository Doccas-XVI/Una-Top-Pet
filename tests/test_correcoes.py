"""
Testes das correções de base (fuso horário, limite de login, conta e usuários do admin,
dados de demonstração, DER). Rodam sobre uma CÓPIA temporária do banco.
Uso (na pasta do projeto):  python tests/test_correcoes.py
"""
import os, sys, sqlite3, shutil, tempfile, subprocess, re
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp()
BANCO_TESTE = os.path.join(TMP, "t.db")
shutil.copyfile(os.path.join(RAIZ, "Database", "clinica_veterinaria.db"), BANCO_TESTE)
os.environ["UNATOPPET_DB"] = BANCO_TESTE
os.environ["UNATOPPET_SEM_ENV"] = "1"  # nunca usar o .env (chave real) nos testes
sys.path.insert(0, RAIZ)
import time
from datetime import datetime, timedelta
import app as A
import regras, seguranca

ok = fail = 0
def check(nome, cond, extra=""):
    global ok, fail
    if cond: ok += 1; print("  ✓", nome)
    else: fail += 1; print("  ✗ FALHOU:", nome, extra)

con = sqlite3.connect(BANCO_TESTE, isolation_level=None); con.row_factory = sqlite3.Row

def csrf(cl):
    with cl.session_transaction() as s: s["_csrf"] = "tok"
    return {"_csrf": "tok"}
def post(cl, url, data=None, **kw):
    return cl.post(url, data={**(data or {}), **csrf(cl)}, **kw)
H = {"X-Requested-With": "fetch"}

print("== C-01 Fuso horário (Brasília)")
if hasattr(time, "tzset"):
    os.environ["TZ"] = "UTC"; time.tzset()   # simula servidor em UTC
utc = datetime.utcnow()
dif = (regras.agora() - (utc - timedelta(hours=3))).total_seconds()
check("agora() = UTC-3 mesmo com servidor em UTC", abs(dif) < 5, dif)
check("agora_banco() no formato do banco", re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", regras.agora_banco()) is not None)

c = A.app.test_client()
post(c, "/admin/login", {"login": "admin", "senha": "admin123"})
# relógio fixo: sexta-feira 20/11/2026 10:00 (Brasília)
original = regras.agora
regras.agora = lambda: datetime(2026, 11, 20, 10, 0, 0)
def ag(hora, minuto=0):
    return post(c, "/admin/agendamentos/novo", {"ID_Cliente": "1", "ID_Animal": "1", "ID_Servico": "1", "ID_Profissional": "1",
                                                  "Data_Hora": f"2026-11-20T{hora:02d}:{minuto:02d}"})
r = ag(9); check("09:00 (antes do 'agora' de Brasília) é recusado como passado", "já passou" in r.get_data(as_text=True))
r = ag(11); check("11:00 (depois do 'agora' de Brasília) é aceito", r.status_code == 302)
c.get("/admin/clientes")
post(c, "/admin/clientes/1/editar", {"Nome": "Ana Carolina Mendes", "CPF": "12345678901", "Telefone": "31999990001", "Email": "ana.mendes@email.com", "Endereco": "x"})
ult = con.execute("select Data_Hora from Log_alteracao where Tabela='Cliente' order by ID_Log desc limit 1").fetchone()[0]
check("log grava a hora de Brasília", ult == "2026-11-20 10:00:00", ult)
n_ag = con.execute("select ID_Agendamento from Agendamento where ID_Cliente=1 and status='Agendado' order by ID_Agendamento desc limit 1").fetchone()[0]
post(c, f"/admin/agendamentos/{n_ag}/notificar")
env = con.execute("select Data_Envio from Notificacao order by ID_Notificacao desc limit 1").fetchone()[0]
check("notificação grava a hora de Brasília", env == "2026-11-20 10:00:00", env)
regras.agora = original

print("== C-02 Conta e usuários do admin")
h = c.get("/admin").get_data(as_text=True); check("painel avisa sobre a senha padrão", "senha padrão" in h)
r = c.get("/admin/conta"); check("GET /admin/conta", r.status_code == 200)
r = post(c, "/admin/conta", {"senha_atual": "errada", "nova_senha": "NovaSenha123", "confirmacao": "NovaSenha123"}); check("senha atual errada é recusada", "atual está incorreta" in r.get_data(as_text=True))
r = post(c, "/admin/conta", {"senha_atual": "admin123", "nova_senha": "curta", "confirmacao": "curta"}); check("senha curta é recusada", "pelo menos 8" in r.get_data(as_text=True))
r = post(c, "/admin/conta", {"senha_atual": "admin123", "nova_senha": "NovaSenha123", "confirmacao": "Outra123456"}); check("confirmação diferente é recusada", "não confere" in r.get_data(as_text=True))
r = post(c, "/admin/conta", {"senha_atual": "admin123", "nova_senha": "admin123", "confirmacao": "admin123"}); check("senha padrão não pode ser reutilizada", "senha padrão" in r.get_data(as_text=True))
r = post(c, "/admin/conta", {"senha_atual": "admin123", "nova_senha": "NovaSenha123", "confirmacao": "NovaSenha123"}); check("troca de senha ok", r.status_code == 302)
h = c.get("/admin").get_data(as_text=True); check("aviso da senha padrão some", "senha padrão do sistema" not in h)
c2 = A.app.test_client()
r = post(c2, "/admin/login", {"login": "admin", "senha": "admin123"}); check("senha antiga não entra mais", r.status_code == 200)
r = post(c2, "/admin/login", {"login": "admin", "senha": "NovaSenha123"}); check("senha nova entra", r.status_code == 302)
check("log da troca não vaza a senha", not any("NovaSenha123" in (d[0] or "") for d in con.execute("select Detalhes from Log_alteracao")))

r = post(c, "/admin/usuarios/novo", {"Nome": "Maria Recepção", "Login": "Maria Silva", "senha": "SenhaForte1", "confirmacao": "SenhaForte1"}); check("login inválido é recusado", "O login deve ter" in r.get_data(as_text=True))
r = post(c, "/admin/usuarios/novo", {"Nome": "Maria Recepção", "Login": "maria", "senha": "123", "confirmacao": "123"}); check("senha curta do novo usuário é recusada", "pelo menos 8" in r.get_data(as_text=True))
r = post(c, "/admin/usuarios/novo", {"Nome": "Maria Recepção", "Login": "maria", "senha": "SenhaForte1", "confirmacao": "SenhaForte1"}); check("cria usuário", r.status_code == 302)
r = post(c, "/admin/usuarios/novo", {"Nome": "Outra", "Login": "maria", "senha": "SenhaForte1", "confirmacao": "SenhaForte1"}); check("login duplicado é recusado", "Já existe um usuário" in r.get_data(as_text=True))
MID = con.execute("select ID_Usuario from Usuario_admin where Login='maria'").fetchone()[0]
c3 = A.app.test_client(); r = post(c3, "/admin/login", {"login": "maria", "senha": "SenhaForte1"}); check("novo usuário consegue entrar", r.status_code == 302)
r = post(c, f"/admin/usuarios/{MID}/editar", {"Nome": "Maria R.", "senha": "OutraSenha99", "confirmacao": "OutraSenha99"}); check("redefine a senha do usuário", r.status_code == 302)
c3b = A.app.test_client(); check("senha redefinida vale", post(c3b, "/admin/login", {"login": "maria", "senha": "OutraSenha99"}).status_code == 302)
r = post(c, f"/admin/usuarios/{MID}/inativar"); check("exclui (inativa) o usuário", con.execute("select Ativo from Usuario_admin where ID_Usuario=?", (MID,)).fetchone()[0] == 0)
r = c3b.get("/admin"); check("usuário excluído perde o acesso na hora (mesmo logado)", r.status_code == 302 and "/admin/login" in r.location)
c4 = A.app.test_client(); check("usuário excluído não entra", post(c4, "/admin/login", {"login": "maria", "senha": "OutraSenha99"}).status_code == 200)
post(c, f"/admin/usuarios/{MID}/reativar"); check("reativa usuário", con.execute("select Ativo from Usuario_admin where ID_Usuario=?", (MID,)).fetchone()[0] == 1)
eu = con.execute("select ID_Usuario from Usuario_admin where Login='admin'").fetchone()[0]
post(c, f"/admin/usuarios/{eu}/inativar"); check("não exclui o próprio usuário", con.execute("select Ativo from Usuario_admin where ID_Usuario=?", (eu,)).fetchone()[0] == 1)
post(c, f"/admin/usuarios/{MID}/inativar")
c5 = A.app.test_client(); post(c5, "/admin/login", {"login": "admin", "senha": "NovaSenha123"})
con.execute("update Usuario_admin set Ativo=0 where Login='maria'")
post(c5, f"/admin/usuarios/{eu}/inativar"); check("não exclui o último administrador ativo", con.execute("select Ativo from Usuario_admin where ID_Usuario=?", (eu,)).fetchone()[0] == 1)
check("telas de usuários abrem", c.get("/admin/usuarios").status_code == 200 and c.get("/admin/usuarios/novo").status_code == 200)

print("== C-06 Limite de tentativas de login")
cl = A.app.test_client()
codigos = [post(cl, "/admin/login", {"login": "alvo", "senha": f"x{i}"}).status_code for i in range(6)]
check("5 erros são respondidos normalmente e o 6º é bloqueado (429)", codigos == [200] * 5 + [429], codigos)
r = post(cl, "/admin/login", {"login": "alvo", "senha": "x"}); check("mensagem de bloqueio", "Muitas tentativas" in r.get_data(as_text=True))
r = post(A.app.test_client(), "/admin/login", {"login": "admin", "senha": "NovaSenha123"}); check("bloqueio de um login não afeta outro", r.status_code == 302)
# acerto zera a contagem
con.execute("update Usuario_admin set Ativo=1 where Login='maria'")  # (ficou inativa no teste anterior)
cl2 = A.app.test_client()
for i in range(4): post(cl2, "/admin/login", {"login": "admin", "senha": "errada"})
check("4 erros + senha certa entram", post(cl2, "/admin/login", {"login": "admin", "senha": "NovaSenha123"}).status_code == 302)
codigos = [post(A.app.test_client(), "/admin/login", {"login": "admin", "senha": "errada"}).status_code for _ in range(3)]
check("login correto zera a contagem de falhas", 429 not in codigos, codigos)
# janela de 10 min
con.execute("update Log_alteracao set Data_Hora='2000-01-01 00:00:00' where Tabela='Login' and Detalhes='admin:alvo'")
r = post(A.app.test_client(), "/admin/login", {"login": "alvo", "senha": "x"}); check("falhas antigas (fora da janela) não bloqueiam", r.status_code == 200)
t = A.app.test_client()
cods = [t.post("/api/login", json={"email": "ana.mendes@email.com", "senha": f"x{i}"}, headers=H).status_code for i in range(6)]
check("tutor: 5 x 401 e depois 429", cods == [401] * 5 + [429], cods)
r = t.post("/api/login", json={"email": "ana.mendes@email.com", "senha": "123456"}, headers=H); check("tutor bloqueado não entra nem com a senha certa", r.status_code == 429)
check("tentativas não gravam a senha", not any("x3" == (d[0] or "") or "123456" in (d[0] or "") for d in con.execute("select Detalhes from Log_alteracao where Tabela='Login'")))

print("== C-03 DER e C-05 dados de demonstração")
env = {**os.environ, "UNATOPPET_DB": BANCO_TESTE}
saida = subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "gerar_der_mermaid.py")], capture_output=True, text=True, env=env).stdout
tabelas = [r[0] for r in con.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
check("DER lista todas as tabelas do banco", all(re.search(rf"\n    {t} \{{", saida) for t in tabelas), [t for t in tabelas if f"    {t} {{" not in saida])
check("DER é um bloco Mermaid", "```mermaid\nerDiagram" in saida)
max_antes = con.execute("select max(ID_Agendamento) from Agendamento").fetchone()[0]
r1 = subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "carregar_dados_demo.py")], capture_output=True, text=True, env=env)
check("script de demonstração roda", r1.returncode == 0, r1.stderr[-300:])
n1 = con.execute("select (select count(*) from Cliente)||'/'||(select count(*) from Agendamento)||'/'||(select count(*) from Animal)").fetchone()[0]
r2 = subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "carregar_dados_demo.py")], capture_output=True, text=True, env=env)
n2 = con.execute("select (select count(*) from Cliente)||'/'||(select count(*) from Agendamento)||'/'||(select count(*) from Animal)").fetchone()[0]
check("rodar de novo não duplica nada", n1 == n2, (n1, n2))
check("agendamentos de demonstração futuros caem em dias úteis",
      all(datetime.strptime(r[0], "%Y-%m-%d %H:%M:%S").weekday() < 5
          for r in con.execute("select Data_Hora from Agendamento where ID_Agendamento > ?", (max_antes,))))
tt = A.app.test_client()
r = tt.post("/api/login", json={"email": "bruno.carvalho@example.com", "senha": "123456"}, headers=H); check("tutor de demonstração consegue entrar", r.status_code == 200)
d = tt.get("/api/dados", headers=H).get_json(); check("e vê os seus pets e agendamentos", len(d["pets"]) == 2 and len(d["agendamentos"]) >= 2)
for u in ["/admin", "/admin/clientes", "/admin/agendamentos", "/admin/historico", "/admin/profissionais"]:
    check(f"admin {u} abre com os dados novos", c.get(u).status_code == 200)

print(f"\n{ok} ok, {fail} falhas"); sys.exit(1 if fail else 0)

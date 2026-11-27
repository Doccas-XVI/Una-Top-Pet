"""
Gera o DER como IMAGEM (PNG e SVG) a partir do banco real, destacando o que mudou.

Cores: azul = tabelas do banco original (v2) | laranja = novas na v3 | roxo = nova na v4
       fundo amarelo e ★ = coluna nova dentro de uma tabela que já existia

Uso (na pasta do projeto):   python tools/gerar_der_imagem.py
Precisa do programa Graphviz instalado (comando `dot`): https://graphviz.org/download/
O banco precisa estar migrado (rode `python app.py` uma vez). Sai em docs/DER-v<versão>.png e .svg.
Sem o Graphviz, use docs/DER-v<versão>.md (Mermaid) e cole em https://mermaid.live
"""
import html
import os
import shutil
import sqlite3
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANCO = os.environ.get("UNATOPPET_DB", os.path.join(RAIZ, "Database", "clinica_veterinaria.db"))

# Estado do banco ORIGINAL (versão 2): tudo que não estiver aqui é novo
ORIGINAL = {
    "Agendamento": ["ID_Agendamento", "Data_Hora", "status", "ID_Servico", "ID_Cliente", "ID_Animal", "ID_Profissional"],
    "Anexo_midia": ["Id_anexo", "id_historico", "url_midia", "tipo_midia"],
    "Animal": ["ID_animal", "ID_cliente", "nome", "especie", "raca", "data_nascimento", "sexo", "porte"],
    "Cliente": ["ID_Cliente", "Nome", "Endereco", "Telefone", "CPF", "Email", "Data_Cadastro"],
    "Historico_saude": ["ID_historico", "ID_animal", "ID_Profissional", "ID_Agendamento", "data_registro", "tipo_registro", "descricao"],
    "Profissional": ["ID_Profissional", "Nome", "CRMV", "Especialidade", "Telefone"],
    "Servico": ["Id_servico", "Nome_Servico", "Descricao", "Categoria", "duracao_min", "Preco"],
}
NOVAS_V3 = {"Profissional_Servico", "Usuario_admin", "Log_alteracao", "Notificacao"}
NOVAS_V4 = {"Triagem_IA"}
COR = {"v2": "#0B3D91", "v3": "#B34700", "v4": "#6A1B9A"}   # fundo escuro + texto branco (alto contraste)
AGRUPAMENTO = {  # só organiza o desenho
    "cluster_admin": ("Administração e auditoria (v3)", ["Usuario_admin", "Log_alteracao"]),
}


def versao_da_tabela(t):
    return "v4" if t in NOVAS_V4 else "v3" if t in NOVAS_V3 else "v2"


def tipo_curto(tipo):
    return (tipo or "TEXT").upper().replace("INTEGER", "INT")


def lerbanco():
    con = sqlite3.connect(BANCO)
    versao = con.execute("PRAGMA user_version").fetchone()[0]
    tabelas = {}
    relacoes = []
    nomes = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for t in nomes:
        colunas = con.execute(f"PRAGMA table_info({t})").fetchall()
        grupos = {}
        for r in con.execute(f"PRAGMA foreign_key_list({t})"):
            grupos.setdefault(r[0], []).append(r)
        fk_cols = {r[3] for g in grupos.values() for r in g}
        tabelas[t] = [(c[1], tipo_curto(c[2]), bool(c[5]), c[1] in fk_cols, bool(c[3])) for c in colunas]
        conj = {i: ({r[3] for r in g}, g[0][2]) for i, g in grupos.items()}
        for i, g in grupos.items():
            cols, pai = conj[i]
            if any(j != i and pai == p2 and cols < c2 for j, (c2, p2) in conj.items()):
                continue  # FK simples já coberta por uma composta
            info = {c[1]: c for c in colunas}
            opcional = all(not info[x][3] for x in cols)
            relacoes.append((pai, t, opcional))
    return versao, tabelas, relacoes


def no_html(nome, colunas):
    v = versao_da_tabela(nome)
    linhas = [f'<TR><TD COLSPAN="3" BGCOLOR="{COR[v]}"><FONT COLOR="white" POINT-SIZE="17"><B>{html.escape(nome)}</B></FONT></TD></TR>']
    for col, tipo, pk, fk, notnull in colunas:
        nova = v == "v2" and col not in ORIGINAL.get(nome, [])
        fundo = ' BGCOLOR="#FFE680"' if nova else ""
        nome_col = f"<B>{html.escape(col)}</B>" if pk else html.escape(col)
        marca = "PK" if pk and not fk else "PK, FK" if pk else "FK" if fk else ""
        estrela = " ★" if nova else ""
        linhas.append(
            f'<TR><TD ALIGN="LEFT"{fundo}>{nome_col}{estrela}</TD><TD ALIGN="LEFT"{fundo}><FONT COLOR="#333333">{html.escape(tipo)}</FONT></TD>'
            f'<TD{fundo}>' + (f'<FONT COLOR="#B00020"><B>{marca}</B></FONT>' if marca else '&nbsp;') + '</TD></TR>')
    return ('<<TABLE BORDER="2" CELLBORDER="1" CELLSPACING="0" CELLPADDING="5" COLOR="black" BGCOLOR="white">'
            + "".join(linhas) + "</TABLE>>")


def gerar_dot(versao, tabelas, relacoes):
    d = ['digraph DER {', '  graph [rankdir=LR, bgcolor="white", pad=0.4, nodesep=0.55, ranksep=1.3, splines=ortho, fontname="DejaVu Sans",'
         f' labelloc=t, fontsize=26, label=<<B>Pets Una — DER do banco (versão {versao})</B>>];',
         '  node [shape=plain, fontname="DejaVu Sans", fontsize=13];',
         '  edge [color="#222222", penwidth=2, dir=both, arrowtail=tee, arrowhead=crow];']
    agrupadas = {t for _, ts in AGRUPAMENTO.values() for t in ts}
    for nome, colunas in tabelas.items():
        if nome not in agrupadas:
            d.append(f'  "{nome}" [label={no_html(nome, colunas)}];')
    for cid, (titulo, ts) in AGRUPAMENTO.items():
        d.append(f'  subgraph {cid} {{ label="{titulo}"; fontsize=16; fontname="DejaVu Sans Bold"; style="dashed"; color="#777777";')
        for nome in ts:
            if nome in tabelas:
                d.append(f'    "{nome}" [label={no_html(nome, tabelas[nome])}];')
        d.append("  }")
    for pai, filho, opcional in relacoes:
        d.append(f'  "{pai}" -> "{filho}"' + (' [arrowhead=crowodot];' if opcional else ';'))
    # legenda
    leg = ['<<TABLE BORDER="2" CELLBORDER="0" CELLSPACING="0" CELLPADDING="6" COLOR="black" BGCOLOR="white">',
           '<TR><TD COLSPAN="2" ALIGN="LEFT"><B>Legenda</B></TD></TR>']
    for chave, texto in (("v2", "Tabela do banco original"), ("v3", "Tabela nova — versão 3"), ("v4", "Tabela nova — versão 4 (triagem)")):
        leg.append(f'<TR><TD BGCOLOR="{COR[chave]}" WIDTH="26"> </TD><TD ALIGN="LEFT">{texto}</TD></TR>')
    leg.append('<TR><TD BGCOLOR="#FFE680" WIDTH="26">★</TD><TD ALIGN="LEFT">Coluna nova em tabela que já existia</TD></TR>')
    leg.append('<TR><TD ALIGN="LEFT" COLSPAN="2">Ligação: um lado “|” (um) → lado “pé de galinha” (muitos);<BR ALIGN="LEFT"/>círculo = ligação opcional</TD></TR></TABLE>>')
    d.append(f'  legenda [label={"".join(leg)}];')
    d.append("}")
    return "\n".join(d)


def main():
    if not shutil.which("dot"):
        print("Graphviz não encontrado (comando `dot`). Instale em https://graphviz.org/download/ "
              "ou use docs/DER-v<versão>.md no https://mermaid.live")
        return 1
    versao, tabelas, relacoes = lerbanco()
    base = os.path.join(RAIZ, "docs", f"DER-v{versao}")
    dot = gerar_dot(versao, tabelas, relacoes)
    for formato, extra in (("png", ["-Gdpi=170"]), ("svg", [])):
        subprocess.run(["dot", f"-T{formato}", *extra, "-o", f"{base}.{formato}"], input=dot.encode("utf-8"), check=True)
        print("Gravado em", f"{base}.{formato}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

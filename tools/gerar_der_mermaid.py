"""
Gera o DER em Mermaid a partir do banco REAL (tabelas, colunas, PK e FK).

Uso (na pasta do projeto):
    python tools/gerar_der_mermaid.py            # imprime o Markdown
    python tools/gerar_der_mermaid.py --salvar   # grava em docs/DER-v<versão do banco>.md

O banco precisa estar migrado (rode o sistema uma vez com `python app.py`).
Para exportar como imagem, cole o bloco no https://mermaid.live
"""
import os
import re
import sqlite3
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANCO = os.environ.get("UNATOPPET_DB", os.path.join(RAIZ, "Database", "clinica_veterinaria.db"))


def tipo_simples(tipo):
    """VARCHAR(100) -> VARCHAR (o Mermaid aceita só uma palavra por tipo)."""
    base = re.sub(r"\(.*?\)", "", tipo or "").strip().split(" ")[0]
    return base.upper() or "TEXT"


def versao_do_banco():
    con = sqlite3.connect(BANCO)
    try:
        return con.execute("PRAGMA user_version").fetchone()[0]
    finally:
        con.close()


def gerar():
    con = sqlite3.connect(BANCO)
    tabelas = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]

    entidades, relacoes = [], []
    for t in tabelas:
        colunas = con.execute(f"PRAGMA table_info({t})").fetchall()
        fks = {}
        for r in con.execute(f"PRAGMA foreign_key_list({t})"):
            fks.setdefault(r[0], []).append(r)  # r[0] = id da FK (agrupa FKs compostas)
        colunas_fk = {r[3] for grupo in fks.values() for r in grupo}

        linhas = []
        for _cid, nome, tipo, notnull, _padrao, pk in colunas:
            marcas = []
            if pk:
                marcas.append("PK")
            if nome in colunas_fk:
                marcas.append("FK")
            linhas.append(f"        {tipo_simples(tipo)} {nome}" + (f" {','.join(marcas)}" if marcas else ""))
        entidades.append(f"    {t} {{\n" + "\n".join(linhas) + "\n    }")

        info = {c[1]: c for c in colunas}
        # Omite FK simples quando já existe uma FK composta, para o mesmo pai, que a contém
        # (ex.: Agendamento -> Animal por ID_Animal e por ID_Animal+ID_Cliente).
        conjuntos = {i: ({r[3] for r in g}, g[0][2]) for i, g in fks.items()}
        redundantes = {i for i, (cols, pai) in conjuntos.items()
                       if any(j != i and pai == pai2 and cols < cols2 for j, (cols2, pai2) in conjuntos.items())}
        for i, grupo in fks.items():
            if i in redundantes:
                continue
            pai = grupo[0][2]
            cols = [r[3] for r in grupo]
            opcional = all(not info[c][3] for c in cols)
            # filho (muitos) -> pai (um)
            relacoes.append(f'    {pai} {"|o" if opcional else "||"}--o{{ {t} : "{"+".join(cols)}"')

    return "erDiagram\n" + "\n".join(relacoes) + "\n" + "\n".join(entidades) + "\n"


def main():
    diagrama = gerar()
    versao = versao_do_banco()
    texto = (
        f"# DER — banco `clinica_veterinaria.db` (versão {versao})\n\n"
        "Gerado automaticamente por `tools/gerar_der_mermaid.py` a partir do banco real\n"
        "(chaves estrangeiras simples já cobertas por uma chave composta são omitidas do desenho).\n"
        "O GitHub e o VS Code (com a extensão *Markdown Preview Mermaid Support*) desenham o diagrama abaixo.\n"
        "Para exportar como imagem, cole o bloco em <https://mermaid.live>.\n\n"
        "```mermaid\n" + diagrama + "```\n"
    )
    if "--salvar" in sys.argv:
        saida = os.path.join(RAIZ, "docs", f"DER-v{versao}.md")
        with open(saida, "w", encoding="utf-8") as f:
            f.write(texto)
        print("Gravado em", saida)
    else:
        print(texto)


if __name__ == "__main__":
    main()

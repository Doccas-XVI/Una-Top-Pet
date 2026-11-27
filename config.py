"""
config.py - Lê o arquivo .env (se existir) para as variáveis de ambiente.

Serve para guardar segredos (chave da IA, SECRET_KEY) FORA do Git: o .env está no
.gitignore. Variáveis que já existem no ambiente (ex.: definidas no arquivo WSGI do
PythonAnywhere) têm prioridade e nunca são sobrescritas.
Formato do .env:  CHAVE=valor   (uma por linha; linhas com # são comentários)
"""
import os

CAMINHO_ENV = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")


def carregar_env(caminho=CAMINHO_ENV):
    if os.environ.get("UNATOPPET_SEM_ENV") == "1":  # usado pelos testes: nunca ler a chave real
        return
    if not os.path.exists(caminho):
        return
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, _, valor = linha.partition("=")
            os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))

"""
Testa a ligação com o Gemini usando a chave do arquivo .env. NÃO mexe no banco.

Uso (na pasta do projeto, num computador com internet):
    python tools/testar_gemini.py            # faz uma triagem de exemplo pelo MESMO código do sistema
    python tools/testar_gemini.py --modelos  # lista os modelos que a sua chave pode usar

Se falhar, a mensagem diz o provável motivo (chave, modelo, cota ou internet).
A chave nunca é mostrada por inteiro.
"""
import json
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402

config.carregar_env()
import triagem_ia as T  # noqa: E402

EXEMPLO = {
    "especie": "Canina", "porte": "Médio", "sexo": "M", "idade": "3 anos", "duracao": "1a3",
    "sintomas": "Está coçando muito a orelha e balançando a cabeça desde ontem",
    "respostas": {"come": "sim", "bebe": "sim", "ativo": "sim", "vomito_diarreia": "nao"}, "tem_foto": False,
}


def dica(msg):
    m = msg.lower()
    if "http 400" in m or "http 401" in m or "http 403" in m:
        return "A chave ou o modelo foram recusados. Confira a chave no Google AI Studio e rode com --modelos."
    if "http 404" in m:
        return "Modelo não encontrado. Rode com --modelos e use um nome da lista em TRIAGEM_MODELO (no .env)."
    if "limite de uso" in m:
        return "A cota gratuita acabou. Espere um pouco ou use outra chave."
    if "falar com o serviço" in m:
        return ("Sem acesso à internet até o Google. Se estiver no PythonAnywhere grátis, tente "
                "TRIAGEM_PROXY=http://proxy.server:3128 no .env.")
    if "formato" in m or "ilegível" in m:
        return "A IA respondeu fora do formato esperado. Tente de novo ou troque o modelo."
    return "Veja a mensagem acima."


def listar_modelos(chave):
    req = urllib.request.Request(T.URL_BASE, headers={"x-goog-api-key": chave})
    try:
        with T._abrir(req, 20, os.environ.get("TRIAGEM_PROXY") or None) as r:
            dados = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        print(f"FALHOU ao listar modelos: HTTP {e.code}{T._detalhe_do_erro(e)}")
        return 1
    except Exception as e:  # noqa: BLE001
        print(f"FALHOU ao listar modelos: {type(e).__name__}. Sem internet?")
        return 1
    nomes = sorted(m["name"].split("/")[-1] for m in dados.get("models", [])
                   if "generateContent" in m.get("supportedGenerationMethods", []))
    print(f"{len(nomes)} modelos aceitam generateContent com esta chave. Alguns (gemini*):")
    for n in [n for n in nomes if n.startswith("gemini")][:25]:
        print("  ", n)
    print("Para trocar o modelo: TRIAGEM_MODELO=nome no arquivo .env")
    return 0


def main():
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        print("GEMINI_API_KEY não encontrada. Crie o arquivo .env (veja .env.example).")
        return 1
    modelo = os.environ.get("TRIAGEM_MODELO", "").strip() or T.MODELO_PADRAO
    print(f"Chave encontrada: {chave[:3]}…{chave[-3:]} ({len(chave)} caracteres) | modelo: {modelo}")
    if "--modelos" in sys.argv:
        return listar_modelos(chave)
    provedor = T.obter_provedor()
    if provedor.nome != "gemini":
        print("O sistema está em modo SIMULADO (TRIAGEM_PROVEDOR=simulado?). Nada foi enviado ao Gemini.")
        return 1
    try:
        saida = T.executar(provedor, EXEMPLO)
    except T.IndisponivelError as e:
        print(f"FALHOU: {e}\n-> {dica(str(e))}")
        return 1
    print("FUNCIONOU! Resposta do Gemini (já validada pelo sistema):")
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

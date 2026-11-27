"""
triagem_regras.py - Regras FIXAS de urgência da triagem (rodam ANTES da IA).

Por quê: sinais de emergência não podem depender de uma IA externa, que pode estar
fora do ar, sem cota ou errar. Se algum sinal da lista aparecer no texto, o sistema
mostra a orientação de emergência na hora, sem chamar a IA, e a IA nunca consegue
rebaixar esse resultado (urgência final = a mais grave entre regra e IA).

ATENÇÃO: esta é uma lista INICIAL, feita para errar para o lado da cautela (prefere
avisar à toa a deixar passar um caso grave). Ela deve ser REVISADA por um
médico-veterinário antes de uso real. Para ajustar, edite as listas abaixo: cada
regra tem um nível, um motivo (mostrado ao tutor) e padrões de texto.

Como funciona: o texto é normalizado (minúsculas, sem acento, sem pontuação) e
comparado com expressões regulares. Se a(s) palavra(s) logo antes do trecho
encontrado for uma negação ("não teve convulsão", "sem sangramento"), o trecho é
ignorado.
"""
import re
import unicodedata

EMERGENCIA = "emergencia"
PRIORITARIA = "prioritaria"
ROTINA = "rotina"
NAO_AVALIADA = "nao_avaliada"

# Quanto maior, mais grave. Usado para escolher a urgência final.
RANK = {NAO_AVALIADA: 0, ROTINA: 1, PRIORITARIA: 2, EMERGENCIA: 3}

ROTULOS = {
    EMERGENCIA: "Emergência",
    PRIORITARIA: "Atendimento prioritário",
    ROTINA: "Consulta de rotina",
    NAO_AVALIADA: "Não avaliada",
}


def mais_grave(a, b):
    """Devolve a urgência mais grave; valores vazios (None) são ignorados."""
    if not a:
        return b
    if not b:
        return a
    return a if RANK[a] >= RANK[b] else b


# (nível, motivo mostrado ao tutor, [padrões])  -- padrões já em texto normalizado
REGRAS = [
    # ---------------------------------------------------------------- EMERGÊNCIA
    (EMERGENCIA, "Possível dificuldade para respirar", [
        r"dificuldade (pra|para|de|em) respirar",
        r"falta de ar\b",
        r"nao (consegue|esta conseguindo|conseguia) respirar",
        r"respira(ndo)? (com )?dificuldade",
        r"respiracao (muito )?(dificil|ofegante|rapida|forcada)",
        r"respira(ndo)? (de|com a) boca aberta",
        r"(gengiva|gengivas|lingua|mucosa|mucosas) (esta |estao |ficou |ficaram )?"
        r"(azul|azuis|azulada|azuladas|roxa|roxas|arroxeada|arroxeadas|palida|palidas|branca|brancas)",
        r"engasgad[oa]|engasgou|sufocand[oa]|sufocad[oa]",
    ]),
    (EMERGENCIA, "Possível convulsão, desmaio ou perda de consciência", [
        r"convuls\w*",
        r"(ataque|crise) epileptic\w*",
        r"desmai\w*",
        r"inconsciente|desacordad[oa]",
        r"perdeu (a )?consciencia",
        r"nao (acorda|responde|reage)",
        r"paralis\w*",
        r"colaps\w*",
        r"tremor(es)? (forte|fortes|intenso|intensos|muito forte|incontrolavel|incontrolaveis)",
    ]),
    (EMERGENCIA, "Possível sangramento intenso", [
        r"hemorragia",
        r"sangr\w* (muito|bastante|intenso|intensa|em abundancia|sem parar)",
        r"muito sangue",
        r"sangue (em abundancia|por todo|nao para)",
        r"(sangramento|sangue) (que )?nao (para|estanca)",
        r"nao para de sangrar",
        r"vomit\w* (com )?sangue|vomitou sangue|sangue no vomito",
    ]),
    (EMERGENCIA, "Possível envenenamento ou intoxicação", [
        r"envenen\w*",
        r"intoxic\w*",
        r"raticida|chumbinho|veneno|inseticida",
        r"(comeu|ingeriu|engoliu|tomou|lambeu) (um |uma |o |a |varios |varias |muito |muitos |muitas )?"
        r"(remedio|remedios|medicamento|medicamentos|comprimido|comprimidos|pilula|pilulas|cloro|"
        r"agua sanitaria|desinfetante|anticongelante|soda caustica)",
        r"(picad|mordid)[oa] (por|de) (uma |um )?(cobra|serpente|escorpiao|aranha)",
    ]),
    (EMERGENCIA, "Possível trauma grave", [
        r"atropel\w*",
        r"(caiu|cai|despencou|pulou|queda) (de|da|do|pela|pelo) (altura|janela|sacada|varanda|laje|telhado|predio)",
        r"osso (exposto|aparecendo|para fora)",
        r"fratura exposta",
        r"baleado|(levou|tomou) (um )?tiro|\btiro (no|na|nas|nos) |ferimento (de|por) (tiro|arma)|esfaque\w*",
        r"objeto (cravado|espetado)|empalad[oa]",
    ]),
    (EMERGENCIA, "Possível problema grave no abdômen (inchaço ou ânsia sem vômito)", [
        r"(abdomen|abdome|barriga) (esta |ficou |ficando |fica )?(muito |bem |super )?(inchad\w*|distendid\w*|dur[ao]|estufad\w*)",
        r"(tenta|tentando|tentou|ansia de) vomitar (mas )?(sem|nao) (conseguir|sai|saiu|vomita|sair)",
        r"ansia (de vomito )?(sem|mas nao) (vomitar|sair|conseguir)",
    ]),
    (EMERGENCIA, "Possível dificuldade para urinar", [
        r"nao (consegue|esta conseguindo|conseguiu) (fazer xixi|urinar|mijar)",
        r"(forca|forcando|tenta|tentando) (para |pra )?(fazer xixi|urinar|mijar)( e| mas)? (nao|sem) (sai|sair|consegue)",
        r"nao (faz|fez|urina|urinou) (xixi )?(ha|faz|a) (mais de )?(um dia|1 dia|24 horas|dois dias|2 dias)",
    ]),
    (EMERGENCIA, "Possível golpe de calor", [
        r"golpe de calor",
        r"insolacao|insolado|superaquec\w*",
        r"(preso|trancado|deixado|deixaram|ficou|esteve) (no|dentro do) carro (fechado|com sol|quente)",
    ]),
    (EMERGENCIA, "Possível complicação no parto", [
        r"(parto|parir|dar a luz) (travado|com dificuldade|dificil)",
        r"nao consegue (parir|dar a luz)",
        r"(filhote|cria) (preso|presa|entalado|entalada)",
    ]),
    (EMERGENCIA, "Possível lesão grave no olho", [
        r"olho (saltado|saltando|para fora|perfurado|estourado)",
        r"(perdeu|perda de) (a )?visao (de repente|subita|repentina)",
        r"(cegou|ficou cego|ficou cega) (de repente|do nada)",
    ]),
    # ---------------------------------------------------------------- PRIORITÁRIO
    (PRIORITARIA, "Vômitos repetidos", [
        r"vomit\w* (mais de )?(\d+|varias|muitas|diversas|repetidas) vezes",
        r"vomita(ndo)? (sem parar|toda hora|o tempo todo|muito)",
    ]),
    (PRIORITARIA, "Diarreia intensa, com sangue ou prolongada", [
        r"diarreia (com sangue|sanguinolenta|intensa|forte|ha (mais de )?(\d+|dois|tres|varios))",
        r"fezes (com sangue|pretas|escuras|sanguinolentas)|melena",
    ]),
    (PRIORITARIA, "Sangue na urina", [
        r"sangue na urina|urina (com sangue|vermelha|sanguinolenta)|xixi (com sangue|vermelho)",
    ]),
    (PRIORITARIA, "Dias sem comer ou sem beber água", [
        r"(nao come|nao comeu|sem comer|nao quer comer) (ha|faz|por) (mais de )?"
        r"(2|3|4|5|dois|tres|quatro|cinco|varios|alguns|uns) dias",
        r"nao (bebe|tomou|toma) agua (ha|faz|por) (mais de )?(um dia|1 dia|dois dias|2 dias|24 horas|\d+ dias)",
    ]),
    (PRIORITARIA, "Dificuldade para andar, levantar ou perda de equilíbrio", [
        r"nao consegue (mais )?(andar|levantar|ficar em pe|se levantar|se mexer)",
        r"arrasta (as )?patas",
        r"cambaleand[oa]|cambaleia|andando torto|perdeu o equilibrio|cabeca inclinada|olhos balancando",
    ]),
    (PRIORITARIA, "Possível ingestão de corpo estranho", [
        r"(engoliu|comeu|ingeriu) (um |uma |o |a )?(osso|anzol|linha|agulha|brinquedo|meia|pano|pedra|bola|caroco|espeto|palito|plastico)",
    ]),
    (PRIORITARIA, "Possível ingestão de alimento perigoso para animais", [
        r"(comeu|ingeriu|engoliu) (um |uma |o |a |muito |muita |varios |varias )?(chocolate|uva|uvas|passas|cebola|alho|xilitol|lirio|macadamia)",
    ]),
    (PRIORITARIA, "Possível fratura ou ferida importante", [
        r"fratura|quebrou (a )?(pata|perna|osso)",
        r"ferida (profunda|grande|aberta)",
        r"(brigou|briga|brigaram) com (outro |um |o )?(cao|cachorro|gato|animal)",
        r"(foi )?(mordid|atacad)[oa] por",
    ]),
    (PRIORITARIA, "Sinais de dor intensa", [
        r"(grita|gritando|gritou|uivando) de dor",
        r"dor (muito )?(forte|intensa|insuportavel)",
    ]),
]

_COMPILADAS = [(nivel, motivo, [re.compile(p) for p in padroes]) for nivel, motivo, padroes in REGRAS]
_NEGADORES = {"nao", "sem", "nunca", "nenhum", "nenhuma", "nem", "jamais"}


def normalizar(texto):
    """minúsculas, sem acento, sem pontuação, espaços simples."""
    t = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode("ascii")
    t = re.sub(r"[^a-z0-9\s]", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def _negado(texto, inicio):
    """True se uma das 2 palavras imediatamente antes do trecho for uma negação."""
    antes = texto[:inicio].split()[-2:]
    return any(p in _NEGADORES for p in antes)


def _achou(padroes, texto):
    for rx in padroes:
        for m in rx.finditer(texto):
            # padrões que começam com "nao"/"sem" já carregam a própria negação
            if m.group(0).startswith(("nao ", "sem ")) or not _negado(texto, m.start()):
                return True
    return False


def avaliar_regras(sintomas, respostas=None, idade_meses=None):
    """
    Devolve {"urgencia": "emergencia" | "prioritaria" | None, "motivos": [str, ...]}.
    `respostas` = perguntas rápidas: come, bebe, ativo, vomito_diarreia ("sim"/"nao").
    `idade_meses` = idade do animal em meses (ou None se não informada).
    """
    texto = normalizar(sintomas)
    respostas = respostas or {}
    urgencia, motivos = None, []

    def marcar(nivel, motivo):
        nonlocal urgencia
        urgencia = mais_grave(urgencia, nivel)
        if motivo not in motivos:
            motivos.append(motivo)

    for nivel, motivo, padroes in _COMPILADAS:
        if _achou(padroes, texto):
            marcar(nivel, motivo)

    # combinações de respostas rápidas (nunca passam de "prioritária")
    nao_come = respostas.get("come") == "nao"
    nao_bebe = respostas.get("bebe") == "nao"
    apatico = respostas.get("ativo") == "nao"
    vomito_diarreia = respostas.get("vomito_diarreia") == "sim"
    if nao_come and nao_bebe:
        marcar(PRIORITARIA, "Não está comendo nem bebendo água")
    if apatico and (vomito_diarreia or nao_come):
        marcar(PRIORITARIA, "Está apático e com vômito, diarreia ou sem comer")
    if idade_meses is not None and idade_meses < 4 and (vomito_diarreia or nao_come):
        marcar(PRIORITARIA, "Filhote com vômito, diarreia ou sem comer")

    # os motivos de emergência vêm primeiro
    ordem = {m: i for i, (_n, m, _p) in enumerate(REGRAS)}
    motivos.sort(key=lambda m: ordem.get(m, 999))
    return {"urgencia": urgencia, "motivos": motivos}

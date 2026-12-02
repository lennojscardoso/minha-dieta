"""
minha-dieta — servidor MCP local para acompanhar uma alimentação saudável.

Projeto final "Meu conector, minha vida" (módulo Ambiente Claude).

Problema que resolve: comecei a cuidar da alimentação e esbarrei em três
coisas. Não sei quantas calorias e quanto de proteína devo comer por dia;
anotar o que comi em app de academia é chato e cheio de anúncio; e na hora de
montar o prato não sei o que cabe no que ainda falta para o dia. Este servidor
dá ao Claude a tabela brasileira de alimentos (TACO/Unicamp), calcula uma meta
diária com limites seguros, guarda o diário de refeições no meu computador e
sugere pratos que cabem no saldo do dia.

Regras técnicas (resumo — detalhes no README e na apresentação):
- Transporte stdio: processo local iniciado pelo host (Claude Desktop).
- Sem internet: nenhuma ferramenta acessa a rede. Os dados de alimentos vêm do
  arquivo local dados/taco.csv, somente leitura.
- Nenhuma ferramenta recebe caminho de arquivo, SQL ou comando.
- Meta calórica com limites de segurança no código: só para adultos, déficit
  máximo de 15% (até 500 kcal), nunca abaixo do piso mínimo nem do metabolismo
  basal, e sem déficit para quem já está abaixo do peso.
- Não dá diagnóstico nem orientação médica; as respostas lembram que a meta é
  uma estimativa e não substitui nutricionista.
- Diário em SQLite (dados/minha_dieta.db), consultas parametrizadas.
- Nada é impresso em stdout (canal do protocolo); logs vão para stderr.
"""

from __future__ import annotations

import csv
import logging
import random
import re
import sqlite3
import sys
import unicodedata
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------

PASTA_DADOS = Path(__file__).resolve().parent / "dados"
ARQ_TACO = PASTA_DADOS / "taco.csv"
ARQ_BANCO = PASTA_DADOS / "minha_dieta.db"

AVISO = ("Estimativa baseada na fórmula de Mifflin-St Jeor e na tabela TACO. "
         "Não substitui a orientação de nutricionista ou médico.")

FATORES_ATIVIDADE = {
    "sedentario": 1.2,      # pouco ou nenhum exercício
    "leve": 1.375,          # exercício leve 1-3x/semana
    "moderado": 1.55,       # exercício moderado 3-5x/semana
    "intenso": 1.725,       # exercício intenso 6-7x/semana
    "muito_intenso": 1.9,   # treino pesado diário ou trabalho físico
}
PISO_KCAL = {"masculino": 1500, "feminino": 1200}  # nunca recomendar abaixo disso
DEFICIT_MAX_PCT, DEFICIT_MAX_KCAL = 0.15, 500
SUPERAVIT_PCT, SUPERAVIT_MAX_KCAL = 0.10, 300

REFEICOES = {  # nome: fração da meta diária usada nas sugestões
    "cafe_da_manha": 0.20, "lanche_manha": 0.10, "almoco": 0.30,
    "lanche_tarde": 0.10, "jantar": 0.25, "ceia": 0.05,
}

logging.basicConfig(stream=sys.stderr, level=logging.INFO, format="[minha-dieta] %(message)s")
log = logging.getLogger("minha-dieta")

mcp = MCPServer(
    name="minha-dieta",
    version="1.0.0",
    instructions=(
        "Acompanha a alimentação do usuário com a tabela TACO (alimentos brasileiros). "
        "Use calcular_meta para definir a meta diária, registrar_refeicao para anotar o que "
        "foi comido, resumo_do_dia para o saldo e sugerir_refeicao para ideias de prato. "
        "Use sempre os números das ferramentas; não invente valores nutricionais. "
        "Não dê diagnóstico nem orientação médica, não incentive restrição extrema e, se o "
        "usuário relatar comer muito pouco ou sofrimento com comida, sugira com gentileza "
        "conversar com um profissional de saúde."
    ),
)

# ---------------------------------------------------------------------------
# Tabela TACO (somente leitura, carregada uma vez)
# ---------------------------------------------------------------------------


def _sem_acento(txt: str) -> str:
    return unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode().lower()


def _num(v: str) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def _carregar_taco() -> dict[int, dict]:
    alimentos = {}
    with ARQ_TACO.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not r["kcal"]:
                continue  # 6 itens da TACO sem energia (ex.: sal, adoçante) ficam de fora
            alimentos[int(r["id"])] = {
                "id": int(r["id"]), "nome": r["nome"], "categoria": r["categoria"],
                "kcal": _num(r["kcal"]), "proteina_g": _num(r["proteina_g"]),
                "carboidrato_g": _num(r["carboidrato_g"]), "gordura_g": _num(r["gordura_g"]),
                "fibra_g": _num(r["fibra_g"]), "sodio_mg": _num(r["sodio_mg"]),
                "_busca": _sem_acento(r["nome"]),
            }
    return alimentos


TACO = _carregar_taco()
POR_NOME = {a["nome"]: a for a in TACO.values()}
NUTRIENTES = ("kcal", "proteina_g", "carboidrato_g", "gordura_g", "fibra_g", "sodio_mg")


def _publico(a: dict) -> dict:
    return {k: v for k, v in a.items() if not k.startswith("_")}


def _porcao(a: dict, gramas: float) -> dict:
    f = gramas / 100
    return {k: round(a[k] * f, 1) for k in NUTRIENTES}


def _procurar(termo: str) -> list[dict]:
    """Busca sem acento; todas as palavras do termo precisam aparecer no nome."""
    palavras = [p for p in re.split(r"[\s,]+", _sem_acento(termo)) if p]
    if not palavras:
        return []
    achados = [a for a in TACO.values() if all(p in a["_busca"] for p in palavras)]
    # prioriza preparos prontos para comer e nomes mais curtos
    def peso(a):
        pronto = any(x in a["_busca"] for x in ("cozid", "grelhad", "assad")) or (
            a["categoria"].startswith(("Frutas", "Verduras")) and re.search(r"\bcrua?\b", a["_busca"]))
        return (0 if pronto else 1, len(a["nome"]))
    return sorted(achados, key=peso)


def _resolver_alimento(alimento: str | int) -> dict:
    if isinstance(alimento, int) or str(alimento).strip().isdigit():
        a = TACO.get(int(alimento))
        if not a:
            raise ToolError(f"não há alimento com id {alimento} na TACO")
        return a
    achados = _procurar(str(alimento))
    if not achados:
        raise ToolError(f"não encontrei {alimento!r} na TACO. Tente outra palavra com buscar_alimento.")
    exatos = [a for a in achados if a["_busca"] == _sem_acento(str(alimento)).strip()]
    if exatos:
        return exatos[0]
    if len(achados) == 1:
        return achados[0]
    opcoes = "; ".join(f"{a['id']} = {a['nome']}" for a in achados[:8])
    raise ToolError(f"{alimento!r} combina com {len(achados)} alimentos. Use o id ou um nome mais "
                    f"específico. Alguns: {opcoes}. Para ver todos, use buscar_alimento.")


# ---------------------------------------------------------------------------
# Banco de dados (perfil, meta e diário)
# ---------------------------------------------------------------------------

ESQUEMA = """
CREATE TABLE IF NOT EXISTS perfil (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    sexo TEXT, idade INTEGER, peso_kg REAL, altura_cm REAL, atividade TEXT, objetivo TEXT,
    tmb INTEGER, gasto_total INTEGER, meta_kcal INTEGER,
    proteina_g INTEGER, carboidrato_g INTEGER, gordura_g INTEGER, atualizado_em TEXT
);
CREATE TABLE IF NOT EXISTS registro (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT NOT NULL, refeicao TEXT NOT NULL,
    taco_id INTEGER NOT NULL, alimento TEXT NOT NULL, gramas REAL NOT NULL,
    kcal REAL, proteina_g REAL, carboidrato_g REAL, gordura_g REAL, fibra_g REAL, sodio_mg REAL,
    criado_em TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_registro_data ON registro(data);
"""


def _conectar() -> sqlite3.Connection:
    PASTA_DADOS.mkdir(exist_ok=True)
    con = sqlite3.connect(ARQ_BANCO)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)
    return con


def _perfil(con) -> sqlite3.Row | None:
    return con.execute("SELECT * FROM perfil WHERE id = 1").fetchone()


def _data(valor: str | None) -> str:
    v = (valor or "hoje").strip().lower()
    hoje = date.today()
    if v == "hoje":
        d = hoje
    elif v == "ontem":
        d = hoje - timedelta(days=1)
    else:
        try:
            d = date.fromisoformat(v)
        except ValueError as e:
            raise ToolError("data inválida: use AAAA-MM-DD, 'hoje' ou 'ontem'") from e
    if d > hoje:
        raise ToolError("não é possível registrar ou consultar datas futuras")
    if d < hoje - timedelta(days=366):
        raise ToolError("data muito antiga (limite: 1 ano)")
    return d.isoformat()


def _refeicao(valor: str) -> str:
    v = _sem_acento(valor or "").strip().replace(" ", "_").replace("-", "_")
    apelidos = {"cafe": "cafe_da_manha", "desjejum": "cafe_da_manha", "lanche": "lanche_tarde",
                "janta": "jantar", "lanche_da_manha": "lanche_manha", "lanche_da_tarde": "lanche_tarde"}
    v = apelidos.get(v, v)
    if v not in REFEICOES:
        raise ToolError(f"refeição inválida: {valor!r}. Use uma de: {', '.join(REFEICOES)}")
    return v


def _totais(linhas) -> dict:
    return {k: round(sum((l[k] or 0) for l in linhas), 1) for k in NUTRIENTES}


# ---------------------------------------------------------------------------
# Cálculo da meta (regras de segurança ficam aqui)
# ---------------------------------------------------------------------------


def calcular_meta_pura(sexo: str, idade: int, peso_kg: float, altura_cm: float,
                       atividade: str, objetivo: str) -> dict:
    sexo = _sem_acento(sexo).strip()
    sexo = {"m": "masculino", "homem": "masculino", "f": "feminino", "mulher": "feminino"}.get(sexo, sexo)
    if sexo not in PISO_KCAL:
        raise ToolError("sexo deve ser 'masculino' ou 'feminino' (a fórmula usa o sexo biológico)")
    atividade = _sem_acento(atividade).strip().replace(" ", "_")
    if atividade not in FATORES_ATIVIDADE:
        raise ToolError(f"atividade inválida. Use uma de: {', '.join(FATORES_ATIVIDADE)}")
    objetivo = _sem_acento(objetivo).strip()
    objetivo = {"emagrecer": "perder", "perder_peso": "perder", "ganhar_massa": "ganhar"}.get(objetivo, objetivo)
    if objetivo not in ("perder", "manter", "ganhar"):
        raise ToolError("objetivo deve ser 'perder', 'manter' ou 'ganhar'")
    if not 18 <= int(idade) <= 100:
        raise ToolError("o cálculo automático é só para adultos (18 a 100 anos). "
                        "Para menores de 18, a meta deve ser definida por um profissional de saúde.")
    if not 35 <= float(peso_kg) <= 300 or not 120 <= float(altura_cm) <= 230:
        raise ToolError("peso (35 a 300 kg) ou altura (120 a 230 cm) fora do intervalo aceito")

    idade, peso, altura = int(idade), float(peso_kg), float(altura_cm)
    tmb = 10 * peso + 6.25 * altura - 5 * idade + (5 if sexo == "masculino" else -161)
    gasto = tmb * FATORES_ATIVIDADE[atividade]
    imc = peso / (altura / 100) ** 2
    avisos = [AVISO]

    if objetivo == "perder":
        if imc < 18.5:
            meta = gasto
            avisos.append(f"IMC {imc:.1f} está abaixo de 18,5: não calculo déficit calórico. "
                          "A meta ficou na manutenção; converse com um profissional de saúde.")
        else:
            meta = gasto - min(gasto * DEFICIT_MAX_PCT, DEFICIT_MAX_KCAL)
            limite = max(PISO_KCAL[sexo], tmb)
            if meta < limite:
                meta = limite
                avisos.append("A meta foi elevada para não ficar abaixo do mínimo seguro "
                              f"({round(limite)} kcal = maior valor entre o piso de {PISO_KCAL[sexo]} kcal "
                              "e o metabolismo basal).")
    elif objetivo == "ganhar":
        meta = gasto + min(gasto * SUPERAVIT_PCT, SUPERAVIT_MAX_KCAL)
    else:
        meta = gasto

    meta = round(meta / 10) * 10
    g_prot = 1.6 if objetivo in ("perder", "ganhar") else 1.2
    proteina = min(peso * g_prot, meta * 0.35 / 4)          # no máx. 35% das calorias
    gordura = meta * 0.28 / 9                                 # 28% das calorias
    carbo = max(meta - proteina * 4 - gordura * 9, 0) / 4     # o restante
    return {
        "sexo": sexo, "idade": idade, "peso_kg": peso, "altura_cm": altura,
        "atividade": atividade, "objetivo": objetivo,
        "imc": round(imc, 1),
        "tmb": round(tmb), "gasto_total": round(gasto), "meta_kcal": int(meta),
        "proteina_g": round(proteina), "carboidrato_g": round(carbo), "gordura_g": round(gordura),
        "avisos": avisos,
    }


# ---------------------------------------------------------------------------
# Sugestão de refeições
# ---------------------------------------------------------------------------

PROTEINAS = ["Frango, peito, sem pele, grelhado", "Frango, coxa, sem pele, cozida",
             "Carne, bovina, patinho, sem gordura, grelhado", "Carne, bovina, músculo, sem gordura, cozido",
             "Porco, lombo, assado", "Salmão, sem pele, fresco, grelhado", "Pintado, grelhado",
             "Merluza, filé, assado", "Sardinha, assada", "Ovo, de galinha, inteiro, cozido/10minutos"]
CARBOS = ["Arroz, integral, cozido", "Arroz, tipo 1, cozido", "Batata, doce, cozida",
          "Batata, inglesa, cozida", "Mandioca, cozida"]
LEGUMINOSAS = ["Feijão, carioca, cozido", "Feijão, preto, cozido", "Lentilha, cozida", "Feijão, fradinho, cozido"]
CAFE_BASE = ["Pão, trigo, forma, integral", "Pão, trigo, francês", "Aveia, flocos, crua", "Pão, aveia, forma"]
LATICINIOS = ["Iogurte, natural", "Iogurte, natural, desnatado", "Queijo, minas, frescal", "Queijo, ricota"]
OLEAGINOSAS = ["Castanha-do-Brasil, crua", "Noz, crua", "Castanha-de-caju, torrada, salgada"]
PORCAO_PADRAO = {"Queijo, minas, frescal": 30, "Queijo, ricota": 40, "Aveia, flocos, crua": 30,
                 "Ovo, de galinha, inteiro, cozido/10minutos": 100, "Castanha-do-Brasil, crua": 15,
                 "Noz, crua": 15, "Castanha-de-caju, torrada, salgada": 15}


def _verduras() -> list[str]:
    fora = ("farinha", "mandioca", "batata", "cara", "nhoque", "cebolinha", "salsa", "alfavaca",
            "cebola", "jurubeba", "serralha", "catalonha", "taioba", "mostarda", "chicoria")
    return [a["nome"] for a in TACO.values()
            if a["categoria"].startswith("Verduras") and a["kcal"] < 60
            and re.search(r"crua|cozid", a["_busca"]) and not any(f in a["_busca"] for f in fora)
            and not (re.search(r"abobor|berinjela|abobrinha|chuchu", a["_busca"]) and "crua" in a["_busca"])]


def _frutas() -> list[str]:
    fora = ("polpa", "desidrat", "calda", "suco", "abacate", "coco", "cristalizad", "pasta",
            "cacau", "limao", "fruta-pao")
    return [a["nome"] for a in TACO.values()
            if a["categoria"].startswith("Frutas") and 20 <= a["kcal"] <= 130
            and re.search(r"\bcrua?\b", a["_busca"]) and not any(f in a["_busca"] for f in fora)]


VERDURAS, FRUTAS = _verduras(), _frutas()

# cada componente: (lista de alimentos, gramas padrão, ajustável?)
MODELOS = {
    "almoco": [(PROTEINAS, 120, False), (CARBOS, 120, True), (LEGUMINOSAS, 80, False), (VERDURAS, 100, False)],
    "jantar": [(PROTEINAS, 120, False), (CARBOS, 100, True), (LEGUMINOSAS, 60, False), (VERDURAS, 100, False)],
    "cafe_da_manha": [(CAFE_BASE, 50, True), (LATICINIOS, 150, False), (FRUTAS, 100, False)],
    "lanche_manha": [(FRUTAS, 120, True), (OLEAGINOSAS, 15, False)],
    "lanche_tarde": [(FRUTAS, 120, True), (LATICINIOS, 150, False)],
    "ceia": [(LATICINIOS, 170, True), (FRUTAS, 80, False)],
}


def _montar_opcao(refeicao: str, alvo: float, rng: random.Random, evitar: list[str]) -> dict | None:
    itens = []
    for lista, gramas, ajustavel in MODELOS[refeicao]:
        candidatos = [n for n in lista if n in POR_NOME and not any(e in _sem_acento(n) for e in evitar)]
        if not candidatos:
            continue
        nome = rng.choice(candidatos)
        g = PORCAO_PADRAO.get(nome, gramas)
        itens.append({"alimento": POR_NOME[nome], "gramas": g, "ajustavel": ajustavel})
    if not itens:
        return None
    fixo = sum(i["alimento"]["kcal"] * i["gramas"] / 100 for i in itens if not i["ajustavel"])
    for i in itens:
        if i["ajustavel"]:
            base = i["alimento"]["kcal"] * i["gramas"] / 100
            fator = (alvo - fixo) / base if base else 1
            i["gramas"] = max(5, round(i["gramas"] * min(max(fator, 0.5), 2.0) / 5) * 5)
    pratos = [{"alimento": i["alimento"]["nome"], "taco_id": i["alimento"]["id"], "gramas": i["gramas"],
               **_porcao(i["alimento"], i["gramas"])} for i in itens]
    return {"itens": pratos, "total": _totais(pratos)}


# ---------------------------------------------------------------------------
# Ferramentas expostas ao Claude
# ---------------------------------------------------------------------------

LEITURA = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)
ESCRITA = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def calcular_meta(sexo: str, idade: int, peso_kg: float, altura_cm: float,
                  atividade: str = "leve", objetivo: str = "manter") -> dict:
    """Calcula e salva a meta diária de calorias, proteína, carboidrato e gordura.

    sexo: 'masculino' ou 'feminino'
    idade: em anos (só adultos, 18 a 100)
    peso_kg: ex.: 82.5   altura_cm: ex.: 175
    atividade: sedentario, leve, moderado, intenso ou muito_intenso
    objetivo: perder, manter ou ganhar (peso). A perda usa déficit moderado e
    limitado; o servidor nunca calcula metas abaixo do mínimo seguro.
    """
    r = calcular_meta_pura(sexo, idade, peso_kg, altura_cm, atividade, objetivo)
    with closing(_conectar()) as con:
        con.execute(
            "INSERT OR REPLACE INTO perfil (id, sexo, idade, peso_kg, altura_cm, atividade, objetivo, "
            "tmb, gasto_total, meta_kcal, proteina_g, carboidrato_g, gordura_g, atualizado_em) "
            "VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (r["sexo"], r["idade"], r["peso_kg"], r["altura_cm"], r["atividade"], r["objetivo"],
             r["tmb"], r["gasto_total"], r["meta_kcal"], r["proteina_g"], r["carboidrato_g"],
             r["gordura_g"], datetime.now().isoformat(timespec="seconds")))
        con.commit()
    return {**r, "salvo": "meta gravada em dados/minha_dieta.db (substitui a anterior)"}


@mcp.tool(annotations=LEITURA)
def buscar_alimento(termo: str, limite: int = 10) -> dict:
    """Procura alimentos na tabela TACO e mostra calorias e nutrientes por 100 g.

    termo: palavras do nome, ex.: 'frango grelhado', 'feijao preto', 'banana'
    limite: quantos resultados (1 a 30)
    """
    termo = (termo or "").strip()[:60]
    if not termo:
        raise ToolError("informe o que procurar")
    achados = _procurar(termo)
    limite = max(1, min(int(limite), 30))
    return {"termo": termo, "encontrados": len(achados), "por_100g": [_publico(a) for a in achados[:limite]],
            "fonte": "TACO 4ª ed. (NEPA/Unicamp)"}


@mcp.tool(annotations=ESCRITA)
def registrar_refeicao(alimento: str, gramas: float, refeicao: str, data: str = "hoje") -> dict:
    """Anota no diário um alimento consumido.

    alimento: id da TACO (mais preciso) ou nome, ex.: 'arroz integral cozido'.
              Se o nome combinar com vários alimentos, o servidor devolve as opções.
    gramas: quantidade em gramas (1 a 2000)
    refeicao: cafe_da_manha, lanche_manha, almoco, lanche_tarde, jantar ou ceia
    data: 'hoje' (padrão), 'ontem' ou AAAA-MM-DD
    """
    a = _resolver_alimento(alimento)
    gramas = float(gramas)
    if not 1 <= gramas <= 2000:
        raise ToolError("gramas deve estar entre 1 e 2000")
    ref, dia = _refeicao(refeicao), _data(data)
    n = _porcao(a, gramas)
    with closing(_conectar()) as con:
        cur = con.execute(
            "INSERT INTO registro (data, refeicao, taco_id, alimento, gramas, kcal, proteina_g, "
            "carboidrato_g, gordura_g, fibra_g, sodio_mg, criado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (dia, ref, a["id"], a["nome"], gramas, *(n[k] for k in NUTRIENTES),
             datetime.now().isoformat(timespec="seconds")))
        con.commit()
        total_dia = _totais(con.execute("SELECT * FROM registro WHERE data = ?", (dia,)).fetchall())
        p = _perfil(con)
    return {"registro_id": cur.lastrowid, "data": dia, "refeicao": ref, "alimento": a["nome"],
            "gramas": gramas, **n, "total_do_dia_kcal": total_dia["kcal"],
            "meta_kcal": p["meta_kcal"] if p else None}


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=True, openWorldHint=False))
def remover_registro(registro_id: int) -> dict:
    """Apaga UM registro do diário (para corrigir um lançamento errado).
    O id aparece em registrar_refeicao e em resumo_do_dia.

    registro_id: número do registro
    """
    with closing(_conectar()) as con:
        r = con.execute("SELECT * FROM registro WHERE id = ?", (int(registro_id),)).fetchone()
        if not r:
            raise ToolError(f"não há registro com id {registro_id}")
        con.execute("DELETE FROM registro WHERE id = ?", (r["id"],))
        con.commit()
    return {"removido": {"id": r["id"], "data": r["data"], "refeicao": r["refeicao"],
                         "alimento": r["alimento"], "gramas": r["gramas"], "kcal": r["kcal"]}}


@mcp.tool(annotations=LEITURA)
def resumo_do_dia(data: str = "hoje") -> dict:
    """Mostra o que foi comido no dia, por refeição, e compara com a meta:
    calorias e macros consumidos, quanto falta e percentual da meta.

    data: 'hoje' (padrão), 'ontem' ou AAAA-MM-DD
    """
    dia = _data(data)
    with closing(_conectar()) as con:
        linhas = con.execute("SELECT * FROM registro WHERE data = ? ORDER BY id", (dia,)).fetchall()
        p = _perfil(con)
    por_refeicao = {}
    for r in linhas:
        por_refeicao.setdefault(r["refeicao"], []).append(r)
    total = _totais(linhas)
    saida = {
        "data": dia,
        "refeicoes": {ref: {"itens": [{"registro_id": r["id"], "alimento": r["alimento"],
                                       "gramas": r["gramas"], "kcal": r["kcal"]} for r in itens],
                            "kcal": _totais(itens)["kcal"]}
                      for ref, itens in sorted(por_refeicao.items(), key=lambda x: list(REFEICOES).index(x[0]))},
        "total": total,
    }
    if p:
        meta = {"kcal": p["meta_kcal"], "proteina_g": p["proteina_g"],
                "carboidrato_g": p["carboidrato_g"], "gordura_g": p["gordura_g"]}
        saida["meta"] = meta
        saida["falta"] = {k: round(meta[k] - total[k], 1) for k in meta}
        saida["pct_da_meta_kcal"] = round(100 * total["kcal"] / meta["kcal"], 1)
    else:
        saida["meta"] = "não definida: use calcular_meta"
    return saida


@mcp.tool(annotations=LEITURA)
def sugerir_refeicao(refeicao: str, kcal_alvo: int | None = None, evitar: list[str] | None = None,
                     variacao: int = 0) -> dict:
    """Sugere 3 opções de prato com alimentos da TACO, com porções em gramas
    ajustadas para caber nas calorias da refeição. Não grava nada.

    refeicao: cafe_da_manha, lanche_manha, almoco, lanche_tarde, jantar ou ceia
    kcal_alvo: (opcional) calorias desejadas; se omitido, usa a fatia da meta
               diária para essa refeição, limitada ao que ainda falta no dia
    evitar: (opcional) palavras de alimentos a evitar, ex.: ['porco', 'leite']
    variacao: mude o número (1, 2, 3...) para receber outras opções
    """
    ref = _refeicao(refeicao)
    evitar = [_sem_acento(e).strip()[:30] for e in (evitar or [])[:10] if e and e.strip()]
    notas = []
    hoje = date.today().isoformat()
    with closing(_conectar()) as con:
        p = _perfil(con)
        consumido = _totais(con.execute("SELECT * FROM registro WHERE data = ?", (hoje,)).fetchall())["kcal"]
    if kcal_alvo is not None:
        alvo = int(kcal_alvo)
        if not 80 <= alvo <= 1500:
            raise ToolError("kcal_alvo deve ficar entre 80 e 1500")
    else:
        meta = p["meta_kcal"] if p else 2000
        if not p:
            notas.append("Meta não definida: usei 2000 kcal/dia como referência. Use calcular_meta.")
        alvo = meta * REFEICOES[ref]
        saldo = meta - consumido
        if 0 < saldo < alvo:
            alvo = saldo
            notas.append(f"Ajustei ao saldo do dia ({round(saldo)} kcal).")
        elif saldo <= 0:
            notas.append("A meta do dia já foi atingida. As opções abaixo são leves, mas um dia "
                         "acima da meta não é problema: o que conta é a média da semana.")
            alvo = alvo * 0.6
        alvo = max(alvo, 150)
    rng = random.Random(f"{hoje}-{ref}-{variacao}")
    opcoes, vistos = [], set()
    for _ in range(15):
        o = _montar_opcao(ref, alvo, rng, evitar)
        if not o:
            break
        chave = tuple(i["alimento"] for i in o["itens"])
        if chave not in vistos:
            vistos.add(chave)
            opcoes.append(o)
        if len(opcoes) == 3:
            break
    if not opcoes:
        raise ToolError("não consegui montar opções com essas restrições; tente evitar menos itens")
    return {"refeicao": ref, "kcal_alvo": round(alvo), "opcoes": opcoes, "notas": notas,
            "aviso": "Sugestões genéricas a partir da TACO; ajuste a alergias, restrições e gosto."}


@mcp.tool(annotations=LEITURA)
def historico_semana(ate: str = "hoje") -> dict:
    """Resume os últimos 7 dias até a data informada: calorias e proteína por
    dia, média dos dias com registro e comparação com a meta (±10%).

    ate: 'hoje' (padrão), 'ontem' ou AAAA-MM-DD
    """
    fim = date.fromisoformat(_data(ate))
    inicio = fim - timedelta(days=6)
    with closing(_conectar()) as con:
        linhas = con.execute("SELECT * FROM registro WHERE data BETWEEN ? AND ?",
                             (inicio.isoformat(), fim.isoformat())).fetchall()
        p = _perfil(con)
    meta = p["meta_kcal"] if p else None
    dias = []
    for i in range(7):
        d = (inicio + timedelta(days=i)).isoformat()
        do_dia = [l for l in linhas if l["data"] == d]
        t = _totais(do_dia)
        situacao = "sem registro"
        if do_dia and meta:
            pct = t["kcal"] / meta
            situacao = "dentro da meta" if 0.9 <= pct <= 1.1 else ("acima" if pct > 1.1 else "abaixo")
        elif do_dia:
            situacao = "registrado (sem meta)"
        dias.append({"data": d, "kcal": t["kcal"], "proteina_g": t["proteina_g"], "situacao": situacao})
    com_registro = [d for d in dias if d["situacao"] != "sem registro"]
    media = round(sum(d["kcal"] for d in com_registro) / len(com_registro)) if com_registro else None
    saida = {"periodo": f"{inicio.isoformat()} a {fim.isoformat()}", "meta_kcal": meta,
             "dias_com_registro": len(com_registro), "media_kcal_dias_registrados": media, "dias": dias,
             "lembrete": "Dias sem registro completo puxam a média para baixo."}
    if media and p and media < PISO_KCAL.get(p["sexo"], 1200) and len(com_registro) >= 3:
        saida["atencao"] = ("A média registrada está abaixo do mínimo recomendado. Se o registro estiver "
                            "completo, vale conversar com um nutricionista ou médico.")
    return saida


if __name__ == "__main__":
    log.info("iniciando minha-dieta (stdio) — %d alimentos da TACO; dados em %s", len(TACO), PASTA_DADOS)
    mcp.run("stdio")

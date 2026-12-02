"""Testes das regras internas (sem Claude e sem internet).

Uso: python testes/teste_funcoes.py
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import minha_dieta_server as d  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

ok = falhas = 0


def confere(descricao, condicao, detalhe=""):
    global ok, falhas
    if condicao:
        ok += 1
        print(f"  ok    {descricao}")
    else:
        falhas += 1
        print(f"  FALHA {descricao} {detalhe}")


def recusa(descricao, func, *args):
    try:
        func(*args)
        confere(descricao, False, "(aceitou)")
    except ToolError:
        confere(descricao, True)


print("Tabela TACO")
confere("carregou cerca de 590 alimentos", 580 <= len(d.TACO) <= 600, len(d.TACO))
arroz = d._resolver_alimento("arroz integral cozido")
confere("arroz integral cozido = 124 kcal/100 g", arroz["kcal"] == 124, arroz)
confere("busca sem acento ('feijao preto cozido')", d._resolver_alimento("feijao preto cozido")["nome"] == "Feijão, preto, cozido")
confere("busca por id (1)", d._resolver_alimento("1")["nome"] == "Arroz, integral, cozido")
recusa("termo ambíguo pede o id ('frango')", d._resolver_alimento, "frango")
recusa("alimento inexistente", d._resolver_alimento, "pizza de marte")
confere("porção: 150 g de arroz = 186 kcal", d._porcao(arroz, 150)["kcal"] == 186.0)
faltando = [n for n in d.PROTEINAS + d.CARBOS + d.LEGUMINOSAS + d.CAFE_BASE + d.LATICINIOS + d.OLEAGINOSAS
            if n not in d.POR_NOME]
confere("todas as listas de sugestão existem na TACO", not faltando, faltando)
confere("há frutas e verduras para sugerir", len(d.FRUTAS) > 20 and len(d.VERDURAS) > 15)

print("Cálculo da meta (Mifflin-St Jeor)")
m = d.calcular_meta_pura("masculino", 30, 80, 178, "moderado", "manter")
# TMB = 10*80 + 6.25*178 - 5*30 + 5 = 1767,5 -> gasto = 1767,5 * 1,55 = 2739,6
confere("TMB homem 30a/80kg/178cm = 1768", m["tmb"] == 1768, m["tmb"])
confere("manter: meta = gasto arredondado (2740)", m["meta_kcal"] == 2740, m["meta_kcal"])
p = d.calcular_meta_pura("masculino", 30, 80, 178, "moderado", "perder")
confere("perder: déficit de no máximo 500 kcal", m["meta_kcal"] - p["meta_kcal"] <= 500, p["meta_kcal"])
confere("macros fecham com a meta (±40 kcal)",
        abs(p["proteina_g"] * 4 + p["carboidrato_g"] * 4 + p["gordura_g"] * 9 - p["meta_kcal"]) <= 40)

print("Limites de segurança")
f = d.calcular_meta_pura("feminino", 60, 50, 155, "sedentario", "perder")
confere("perder nunca fica abaixo do piso (1200) nem da TMB", f["meta_kcal"] >= max(1200, f["tmb"]), f)
b = d.calcular_meta_pura("feminino", 25, 44, 165, "leve", "perder")
confere("IMC < 18,5: sem déficit (meta = manutenção)", abs(b["meta_kcal"] - b["gasto_total"]) <= 5, b)
confere("IMC < 18,5: aviso para procurar profissional", any("profissional" in a for a in b["avisos"]))
recusa("menor de 18 anos é recusado", d.calcular_meta_pura, "feminino", 16, 55, 160, "leve", "perder")
recusa("peso fora do intervalo", d.calcular_meta_pura, "masculino", 30, 20, 170, "leve", "manter")
recusa("objetivo inválido ('secar 10kg')", d.calcular_meta_pura, "masculino", 30, 80, 178, "leve", "secar 10kg")

print("Datas e refeições")
recusa("data futura", d._data, "2999-01-01")
recusa("data em formato errado", d._data, "01/12/2026")
confere("'janta' vira 'jantar'", d._refeicao("janta") == "jantar")
recusa("refeição inválida", d._refeicao, "madrugada")

print("Sugestões")
o = d._montar_opcao("almoco", 600, random.Random(1), [])
confere("almoço com 4 itens", len(o["itens"]) == 4, o)
confere("almoço perto de 600 kcal (±150)", abs(o["total"]["kcal"] - 600) <= 150, o["total"])
sem_porco = [d._montar_opcao("almoco", 600, random.Random(i), ["porco"]) for i in range(20)]
confere("'evitar porco' é respeitado",
        all("porco" not in it["alimento"].lower() for op in sem_porco for it in op["itens"]))

print(f"\n{ok} ok, {falhas} falha(s)")
sys.exit(1 if falhas else 0)

"""Cliente de teste: conecta no servidor via stdio, como o Claude Desktop faria,
lista as ferramentas e simula um dia de uso com dados de exemplo.

ATENÇÃO: grava um perfil e refeições de exemplo em dados/minha_dieta.db.
Use --limpar para apagar o banco de teste no final.

Uso: python testes/cliente.py minha_dieta_server.py [--limpar]
"""
import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROTEIRO = [
    ("calcular_meta", {"sexo": "masculino", "idade": 35, "peso_kg": 88, "altura_cm": 176,
                       "atividade": "leve", "objetivo": "perder"}),
    ("buscar_alimento", {"termo": "frango grelhado", "limite": 3}),
    ("registrar_refeicao", {"alimento": "pao trigo frances", "gramas": 50, "refeicao": "cafe_da_manha"}),
    ("registrar_refeicao", {"alimento": "ovo galinha inteiro cozido", "gramas": 100, "refeicao": "cafe_da_manha"}),
    ("registrar_refeicao", {"alimento": "banana prata", "gramas": 90, "refeicao": "cafe_da_manha"}),
    ("registrar_refeicao", {"alimento": "arroz integral cozido", "gramas": 150, "refeicao": "almoco"}),
    ("registrar_refeicao", {"alimento": "feijao carioca cozido", "gramas": 100, "refeicao": "almoco"}),
    ("registrar_refeicao", {"alimento": "frango peito sem pele grelhado", "gramas": 130, "refeicao": "almoco"}),
    ("registrar_refeicao", {"alimento": "frango", "gramas": 100, "refeicao": "jantar"}),  # ambíguo
    ("resumo_do_dia", {}),
    ("sugerir_refeicao", {"refeicao": "jantar", "evitar": ["porco"]}),
    ("historico_semana", {}),
    ("calcular_meta", {"sexo": "feminino", "idade": 16, "peso_kg": 50, "altura_cm": 160,
                       "atividade": "leve", "objetivo": "perder"}),  # deve recusar
]


async def main(caminho: str) -> None:
    params = StdioServerParameters(command=sys.executable, args=[caminho])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            for t in (await s.list_tools()).tools:
                a = t.annotations
                print(f"ferramenta: {t.name:20} somente_leitura={a.read_only_hint} destrutiva={a.destructive_hint}")
            for nome, args in ROTEIRO:
                res = await s.call_tool(nome, args)
                texto = res.content[0].text if res.content else ""
                print(f"\n== {nome} {args} | erro={getattr(res, 'is_error', None)}\n{texto[:1500]}")


if __name__ == "__main__":
    servidor = next((a for a in sys.argv[1:] if not a.startswith("--")), "minha_dieta_server.py")
    asyncio.run(main(servidor))
    if "--limpar" in sys.argv:
        (Path(servidor).resolve().parent / "dados" / "minha_dieta.db").unlink(missing_ok=True)
        print("\n(banco de teste apagado)")

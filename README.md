# busca-passagens — Ravi skill

Skill do [Ravi](https://github.com/filipexyz/ravi) para **cotar e monitorar passagens aéreas**
via Google Flights (sem API oficial, usando [`fast-flights`](https://pypi.org/project/fast-flights/)).

O que o agente passa a saber fazer:

- 💰 Menor preço por companhia (LATAM, Gol, Azul...) em qualquer trecho/data
- 🕐 Itinerários com horário, aeroporto e preço (voos diretos ou com conexão)
- 🔗 Link do Google Flights pré-preenchido (com filtro opcional por companhia)
- 🔔 Monitor recorrente com baseline: sinaliza `QUEDA`/`ALVO` só quando o preço cai

## Instalar (Ravi)

```bash
ravi skills install --source https://github.com/rbbt-ai/ravi-skill-busca-passagens --all
ravi skills grant <agent> busca-passagens
```

## Uso direto (sem Ravi)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python fly.py prices --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 --adults 1
.venv/bin/python fly.py itin   --from SAO --to CNF --out 2026-10-30 --adults 1
.venv/bin/python fly.py link   --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 --airline LA
.venv/bin/python fly.py monitor --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 \
  --adults 1 --state rota.json --alert-below 550
```

Detalhes de interpretação (round-trip vs one-way, preço por adulto, buscas de grupo) e
guardrails estão no [SKILL.md](SKILL.md).

## Avisos

- Scraping não-oficial do Google Flights: pode quebrar sem aviso; preços são referência,
  o valor real fecha no checkout da companhia.
- Feito pela [Rbbt Lab](https://github.com/rbbt-ai). MIT.

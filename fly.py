#!/usr/bin/env python3
"""fly.py — busca de passagens aereas via Google Flights (fast-flights).

Subcomandos:
  prices   Menor preco por companhia aerea (round-trip ou one-way).
  itin     Itinerarios de um trecho com horario, aeroporto, cia e preco.
  link     Gera a URL do Google Flights pre-preenchida (compra).
  report   prices + link num relatorio unico.
  monitor  Compara o menor preco com um baseline em JSON e sinaliza queda.

Datas em ISO (YYYY-MM-DD). Aeroportos por codigo IATA de cidade ou aeroporto
(ex.: SAO cobre GRU/CGH/VCP; CNF = Confins/BH). Preco padrao por adulto quando
--adults 1. Moeda BRL, idioma pt-BR, classe economica.

Exemplos:
  fly.py prices  --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 --adults 2 --children 1
  fly.py itin    --from SAO --to CNF --out 2026-10-30 --adults 1        # so a ida
  fly.py link    --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 --adults 2 --children 1
  fly.py monitor --from SAO --to CNF --out 2026-10-30 --back 2026-11-03 --state bh.json
"""
import argparse, json, os, re, sys
from fast_flights import FlightQuery, Passengers, create_query, get_flights


def _query(frm, to, out, back, adults, children, trip=None, airline=None):
    extra = {"airlines": [airline]} if airline else {}
    flights = [FlightQuery(date=out, from_airport=frm, to_airport=to, **extra)]
    if back:
        flights.append(FlightQuery(date=back, from_airport=to, to_airport=frm, **extra))
    trip = trip or ("round-trip" if back else "one-way")
    return create_query(flights=flights, seat="economy", trip=trip,
                        passengers=Passengers(adults=adults, children=children),
                        currency="BRL", language="pt-BR")


def _offers(q):
    res = get_flights(q)
    return getattr(res, "flights", res)


def _fmt_time(dt):
    mo = re.search(r"time=\[(\d+)(?:,\s*(\d+))?\]", repr(dt))
    return f"{int(mo.group(1)):02d}:{int(mo.group(2) or 0):02d}" if mo else "??:??"


def _code(ap):
    c = getattr(ap, "code", None)
    if c:
        return c
    mo = re.search(r"code='([^']+)'", repr(ap))
    return mo.group(1) if mo else str(ap)


def _best_by_airline(frm, to, out, back, adults, children):
    best = {}
    for o in _offers(_query(frm, to, out, back, adults, children)):
        p = getattr(o, "price", None)
        airs = getattr(o, "airlines", None)
        if not isinstance(p, (int, float)) or not airs:
            continue
        k = " + ".join(airs) if len(airs) > 1 else airs[0]
        if k not in best or p < best[k]:
            best[k] = p
    return dict(sorted(best.items(), key=lambda x: x[1]))


def by_airline(a):
    return _best_by_airline(a.frm, a.to, a.out, a.back, a.adults, a.children)


def cheapest(frm, to, out, back, adults, children):
    best = _best_by_airline(frm, to, out, back, adults, children)
    if not best:
        return None, None
    cia = min(best, key=best.get)
    return best[cia], cia


def itineraries(frm, to, date, adults, children, directs_only=True):
    rows = []
    for o in _offers(_query(frm, to, date, None, adults, children, trip="one-way")):
        p = getattr(o, "price", None)
        airs = getattr(o, "airlines", None)
        legs = getattr(o, "flights", []) or []
        if not legs or not isinstance(p, (int, float)):
            continue
        stops = len(legs) - 1
        if directs_only and stops != 0:
            continue
        rows.append({"cia": " + ".join(airs) if airs else "?",
                     "from": _code(legs[0].from_airport), "dep": _fmt_time(legs[0].departure),
                     "to": _code(legs[-1].to_airport), "arr": _fmt_time(legs[-1].arrival),
                     "stops": stops, "price": p})
    rows.sort(key=lambda r: r["dep"])
    return rows


def cmd_prices(a):
    best = by_airline(a)
    if a.json:
        print(json.dumps(best, ensure_ascii=False)); return
    scope = f"{a.adults} adulto(s)" + (f" + {a.children} crianca(s)" if a.children else "")
    print(f"# {a.frm}->{a.to} ida {a.out}" + (f" volta {a.back}" if a.back else "") + f" | {scope}")
    for k, v in best.items():
        print(f"{k}\tR$ {v}")


def cmd_itin(a):
    rows = itineraries(a.frm, a.to, a.out, a.adults, a.children, directs_only=not a.all_stops)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False)); return
    print(f"# {a.frm}->{a.to} {a.out} | diretos={not a.all_stops} | {len(rows)} voos")
    for r in rows:
        print(f'{r["from"]} {r["dep"]} -> {r["to"]} {r["arr"]} | {r["cia"]} | R$ {r["price"]}'
              + ("" if r["stops"] == 0 else f' | {r["stops"]} parada(s)'))


def cmd_link(a):
    print(_query(a.frm, a.to, a.out, a.back, a.adults, a.children,
                 airline=getattr(a, "airline", None)).url())


def _top_cheapest(frm, to, date, adults, children, n=3):
    rows = itineraries(frm, to, date, adults, children, directs_only=True)
    rows.sort(key=lambda r: r["price"])
    return rows[:n]


def cmd_report(a):
    n = getattr(a, "top", 3) or 3
    backs = [b.strip() for b in (a.back or "").split(",") if b.strip()]
    header = f"✈️ {a.frm} → {a.to} · ida {a.out}"
    if backs:
        header += " · volta " + " ou ".join(backs)
    print(header)
    print("Preço por adulto, voos diretos.")
    print(f"\n🛫 IDA {a.out}:")
    for r in _top_cheapest(a.frm, a.to, a.out, a.adults, a.children, n):
        print(f'{r["from"]} {r["dep"]} → {r["to"]} {r["arr"]} · {r["cia"]} · R$ {r["price"]}')
    for bk in backs:
        print(f"\n🛬 VOLTA {bk}:")
        for r in _top_cheapest(a.to, a.frm, bk, a.adults, a.children, n):
            print(f'{r["from"]} {r["dep"]} → {r["to"]} {r["arr"]} · {r["cia"]} · R$ {r["price"]}')
    state = getattr(a, "state", None)
    if state and os.path.exists(state):
        try:
            st = json.load(open(state))
            vb = st.get("cheapest_back")
            print(f"\n💰 Piso ida+volta fechado: R$ {st.get('lowest')}/adulto "
                  f"({st.get('cheapest_airline')}" + (f", volta {vb}" if vb else "") + ")")
        except Exception:
            pass
    print()
    for bk in (backs or ([a.back] if a.back else [])):
        print(f"🔗 Volta {bk}: " + _query(a.frm, a.to, a.out, bk, a.adults, a.children).url())


def cmd_monitor(a):
    # --back aceita varias datas (CSV): cota cada volta e pega a mais barata no total
    backs = [b.strip() for b in (a.back or "").split(",") if b.strip()] or [None]
    results = []
    for bk in backs:
        try:
            price, cia = cheapest(a.frm, a.to, a.out, bk, a.adults, a.children)
        except Exception as e:
            print(f"ERRO|{e}"); sys.exit(2)
        if price is not None:
            results.append({"price": price, "cia": cia, "back": bk})
    if not results:
        print("ERRO|sem resultado"); sys.exit(2)
    win = min(results, key=lambda r: r["price"])
    cur, cur_cia, cur_back = win["price"], win["cia"], win["back"]
    st = {}
    if a.state and os.path.exists(a.state):
        try:
            st = json.load(open(a.state))
        except Exception:
            st = {}
    prev = st.get("lowest")
    new_low = min(cur, prev) if prev else cur
    hist = (st.get("history") or []) + [cur]
    st.update({"route": f"{a.frm}->{a.to} ida {a.out} voltas {','.join(b for b in backs if b)}",
               "lowest": new_low, "last": cur, "cheapest_airline": cur_cia, "cheapest_back": cur_back,
               "by_back": {(r["back"] or "one-way"): r["price"] for r in results},
               "history": hist[-120:]})
    if a.state:
        json.dump(st, open(a.state, "w"), ensure_ascii=False, indent=2)
    tag = cur_cia + (f", volta {cur_back}" if cur_back else "")
    if prev is not None and cur < prev:
        print(f"QUEDA|de R$ {prev} para R$ {cur} ({tag})")
    elif a.alert_below and cur <= a.alert_below:
        print(f"ALVO|R$ {cur} <= alvo R$ {a.alert_below} ({tag})")
    else:
        print(f"SEM_QUEDA|atual R$ {cur} | menor visto R$ {new_low} ({tag})")


def main():
    ap = argparse.ArgumentParser(prog="fly.py", description="Busca de passagens (Google Flights)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, need_back=False):
        p.add_argument("--from", dest="frm", required=True)
        p.add_argument("--to", dest="to", required=True)
        p.add_argument("--out", required=True, help="data ida YYYY-MM-DD")
        p.add_argument("--back", required=need_back, help="data volta YYYY-MM-DD")
        p.add_argument("--adults", type=int, default=1)
        p.add_argument("--children", type=int, default=0)
        p.add_argument("--json", action="store_true")

    p = sub.add_parser("prices"); common(p); p.set_defaults(func=cmd_prices)
    p = sub.add_parser("itin"); common(p); p.add_argument("--all-stops", dest="all_stops", action="store_true"); p.set_defaults(func=cmd_itin)
    p = sub.add_parser("link"); common(p); p.add_argument("--airline", help="filtra 1 cia por codigo IATA: LA=LATAM G3=Gol AD=Azul"); p.set_defaults(func=cmd_link)
    p = sub.add_parser("report"); common(p); p.add_argument("--state"); p.add_argument("--top", type=int, default=3); p.set_defaults(func=cmd_report)
    p = sub.add_parser("monitor"); common(p, need_back=False)
    p.add_argument("--state", help="arquivo JSON de baseline")
    p.add_argument("--alert-below", dest="alert_below", type=int)
    p.set_defaults(func=cmd_monitor)

    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()

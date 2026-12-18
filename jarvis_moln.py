"""Jarvis i molnet: bygger site/jarvis/index.html av samma data som Profit sheet (site/index.html, före kryptering).

Körs i GitHub Actions direkt efter build.py, så sidan är färsk var 15:e minut även när Johns dator sover.
Siffrorna (Today, Stores, Ads, månadsmålet) räknas här ur dagsrapportens data. Det som bara finns på datorn
(utbetalningar, P&L med företagskostnader, kalendern) kommer ur secreten JARVIS_STATE, som datorn skickar upp med
gemensamt/jarvis/moln_push.py när den är vaken. Brief, Claude, Products och Support kräver datorn och visas inte här.
Sidan är skrivskyddad: knapparna svarar "Preview only" och ändrar ingenting.

Mallen jarvis/today-mall.html och jarvis/favicons/ är kopior av gemensamt/jarvis/redesign/ (moln_push.py --mall).
Lokalt test: python3 jarvis_moln.py [dags.json]   (utan argument läses site/index.html)
"""
import base64, calendar, datetime, gzip, json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {"SE": "Isella SE", "DK": "Isella DK", "NO": "Makerly", "FI": "Isella FI", "DE": "Gritwear",
         "HOMELYST": "Homelyst", "HUSTOVALD": "Hus Tovald", "JUNO": "Juno", "EARLO": "Earlo"}
ICON = {"NO": "MAKERLY.png", "DE": "GRITWEAR.png", "HOMELYST": "HOMELYST.png", "HUSTOVALD": "HUSTOVALD.png", "JUNO": "JUNO.png", "EARLO": "EARLO.png"}
GOAL = 1000000  # månadsmål om datorn inte skickat något annat


def snapshot():
    raw = os.environ.get("JARVIS_STATE", "").strip()
    if not raw:
        return {}
    try:
        return json.loads(gzip.decompress(base64.b64decode(raw)))
    except Exception as e:
        print("JARVIS_STATE gick inte att läsa:", e)
        return {}


def title(name):
    p = name.split("//")
    if len(p) < 3:
        return "", name, ""
    prod, date = p[2], (p[3] if len(p) > 3 else "")
    m = re.match(r"(.*?)/(\d+\.\d+)$", prod)
    if m:
        prod, date = m.group(1), m.group(2)
    return p[0], prod.capitalize() if prod.isupper() else prod, date


def month(d, goal):
    """Samma fält som Jarvis /api/state month, räknat ur dagsrapportens dagssiffror (vinst per butik och dag i SEK)."""
    day = datetime.date.fromisoformat(d["generated"][:10])
    tot = lambda i: sum(d["stores"][c]["P"][i] for c in d["order"])
    ti = d["periods"]["Today"]["from"]
    done = day.day - 1
    days = [round(tot(i)) for i in range(ti - done, ti)]
    closed, today, dim = sum(days), round(tot(ti)), calendar.monthrange(day.year, day.month)[1]
    left = dim - done
    return {"goal": goal, "mtd": closed + today, "closed": closed, "today": today, "days": days, "days_in_month": dim, "days_left": left,
            "need_per_day": round((goal - closed) / left) if left else 0, "avg": round(closed / done) if done else None,
            "projected": round(closed / done * dim) if done else None}


def bygg(d, s):
    meta, N = d["scale"]["meta"], len(d["labels"])
    stores = []
    for code in d["order"]:
        sc, full = d["scale"]["stores"][code], d["stores"][code]
        camps = []
        for name, c in sc["camps"].items():
            land, prod, date = title(name)
            mt = meta.get(name, {})
            camps.append({"name": name, "land": land, "title": prod, "date": date, "active": mt.get("st") == "ACTIVE", "B": mt.get("B"), "id": mt.get("id"),
                          "R": c["R"], "S": c["S"], "P": c["P"], "O": c["O"],
                          "L": {per: v[name] for per, v in full.get("campsL", {}).items() if name in v},
                          "ads": [{"name": n, **{k: a[k] for k in "RSPO"}} for n, a in c["ads"].items() if sum(a["S"]) > 0]})
        stores.append({"name": NAMES.get(code, sc["name"]), "icon": ICON.get(code, "ISELLA.png"),
                       "R": sc["R"], "S": sc["S"], "P": sc["P"], "O": sc["O"], "LR": full["R"], "LS": full["S"], "LP": full["P"], "camps": camps})
    order = [k for k in ["Today", "Yesterday", "2 days", "3 days", "7 days", "This week", "This month", "Last month", "This year"] if k in d["periods"]]
    goal = s.get("goal") or GOAL
    day = datetime.date.fromisoformat(d["generated"][:10])
    D = {"at": d["generated"][-5:], "days": d["scale"]["days"], "off": N - 8, "periods": d["periods"], "order": order,
         "month": month(d, goal), "goal": s.get("day_goal") or round(goal / 31),
         "payouts": s.get("payouts") or {"days": [], "total": [], "today": 0},
         "lock": {"lounge": ["PLFrxnT6lqxzM", "PLFF-fRF7QM_Q", "PLCr5ioXPF3dU", "PLV_z38rD2nIQ", "PLNnPuThsDC1M"], "jazz": "https://www.youtube.com/watch?v=fDCDU0t-t6g&t=3796s"},
         "chats": [], "days_to_2027": (datetime.date(day.year + 1, 1, 1) - day).days, "stores": stores,
         "brief": {"answer": [], "do": [], "fyi": [], "wait": [], "private": [], "notes": []},
         "money": s.get("money") or {"months": [], "updated": d["generated"], "costs_until": None, "paid": 0},
         "cal": s.get("cal") or {"at": None, "events": []}, "metaFrom": d.get("meta_from"), "cloud": s.get("at") or ""}
    h = open(os.path.join(HERE, "jarvis", "today-mall.html"), encoding="utf-8").read()
    h = h.replace("__DATA__", json.dumps(D, ensure_ascii=False, separators=(",", ":"))).replace("__AT__", d["generated"])
    # Molnkopian: flikarna som kräver datorn döljs, och en rad säger vad som är färskt och vad som kommer från datorn
    note = "Cloud copy. Numbers update every 15 min." + (f" Payouts and Money from the Mac, {s['at']}." if s.get("at") else " Payouts and Money need the Mac.")
    h = h.replace("</head>", """<style>[data-v=brief],[data-v=claude],[data-v=products],[data-v=support],a[href="/old"],.eg0,.wrap .note__MONEY__{display:none!important}
#molnrad{margin:18px 4px 8px;font:12px/1.4 -apple-system,system-ui,sans-serif;color:#9aa3b2;text-align:center}</style></head>""", 1)
    h = h.replace("__MONEY__", ("" if s.get("money") else ",[data-v=money]") + ("" if s.get("cal") else ",[data-v=calendar]"))  # utan data från datorn finns ingen Money-flik
    i = h.rindex("</main>")
    h = h[:i] + f'<div id="molnrad">{note}</div>' + h[i:]
    return h


def main():
    if len(sys.argv) > 1:
        d = json.load(open(sys.argv[1], encoding="utf-8"))
    else:
        src = open(os.path.join(HERE, "site", "index.html"), encoding="utf-8").read()
        d, _ = json.JSONDecoder().raw_decode(src, src.index('{"prio"'))
    d.pop("dispatch", None)  # GitHub-nyckeln för budgetknapparna hör inte hemma i den här sidan
    out = os.path.join(HERE, "site", "jarvis")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "index.html"), "w", encoding="utf-8").write(bygg(d, snapshot()))
    shutil.copytree(os.path.join(HERE, "jarvis", "favicons"), os.path.join(out, "favicons"), dirs_exist_ok=True)
    print("Jarvis i molnet byggd:", d["generated"])


if __name__ == "__main__":
    main()

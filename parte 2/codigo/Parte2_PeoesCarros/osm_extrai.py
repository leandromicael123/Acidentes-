# -*- coding: utf-8 -*-
"""
osm_extrai.py: tira do ficheiro do OpenStreetMap de Portugal as passadeiras, as paragens, os semáforos e as escolas
do Continente e grava-os em CSV, para o relatório os ler em R.

Uso:   python3 osm_extrai.py <portugal.osm.pbf> <pasta de saída>
Fonte: extrato de Portugal do OpenStreetMap France (https://download.openstreetmap.fr/extracts/europe/portugal.osm.pbf).
Dados: © contribuidores do OpenStreetMap, licença ODbL (https://www.openstreetmap.org/copyright).
Precisa do pacote osmium (pyosmium): pip install osmium

Ficheiros gravados:
  passadeiras.csv       um nó por travessia de peões (highway=crossing, ou etiqueta crossing de passadeira), com as
                        etiquetas da travessia e a via de automóveis em que está (a de maior categoria, se houver várias)
  paragens.csv          paragens de autocarro e de elétrico (highway=bus_stop, railway=tram_stop, plataformas)
  semaforos.csv         nós com semáforos (highway=traffic_signals)
  escolas.csv           escolas e jardins de infância (amenity=school ou kindergarten): um ponto central por escola
  escolas_contorno.csv  pontos do contorno de cada escola, de 10 em 10 m (para medir a distância ao recinto)
  atividade.csv         comércio e serviços que atraem peões (lojas, cafés, restaurantes, farmácias, bancos, correios,
                        centros de saúde, etc.): um ponto por elemento (o centro, nas áreas)
"""

import csv
import math
import os
import sys

import osmium

LAT0, LAT1, LON0, LON1 = (
    36.9,
    42.2,
    -9.6,
    -6.1,
)  # retângulo do Continente (o mesmo do preparacao.py)
# categorias das vias de automóveis, da maior para a menor (o número é a ordem)
VIAS = {
    "motorway": 1,
    "motorway_link": 1,
    "trunk": 2,
    "trunk_link": 2,
    "primary": 3,
    "primary_link": 3,
    "secondary": 4,
    "secondary_link": 4,
    "tertiary": 5,
    "tertiary_link": 5,
    "unclassified": 6,
    "road": 6,
    "residential": 7,
    "living_street": 8,
    "service": 9,
}
PASSADEIRA = ("zebra", "marked", "uncontrolled", "traffic_signals")
# serviços que atraem peões, além das lojas (as escolas ficam à parte, no escolas.csv)
SERVICOS = {
    "cafe",
    "restaurant",
    "bar",
    "pub",
    "fast_food",
    "ice_cream",
    "pharmacy",
    "bank",
    "post_office",
    "marketplace",
    "clinic",
    "doctors",
    "dentist",
    "hospital",
    "library",
    "cinema",
    "theatre",
    "townhall",
    "community_centre",
}


def no_continente(lat, lon):
    return LAT0 <= lat <= LAT1 and LON0 <= lon <= LON1


def atividade(t):
    """Tipo do elemento se for comércio («shop») ou um dos SERVICOS; vazio se não for."""
    loja = t.get("shop", "")
    if loja and loja not in ("no", "vacant"):
        return "shop"
    servico = t.get("amenity", "")
    return servico if servico in SERVICOS else ""


class Nos(osmium.SimpleHandler):
    """1.ª passagem: nós (travessias, paragens, semáforos e escolas marcadas como ponto)."""

    def __init__(self):
        super().__init__()
        self.travessias, self.paragens, self.semaforos, self.escolas, self.atividade = (
            {},
            [],
            [],
            [],
            [],
        )

    def node(self, n):
        if not n.location.valid():
            return
        lat, lon = n.location.lat, n.location.lon
        if not no_continente(lat, lon):
            return
        t = n.tags
        hw, cr = t.get("highway", ""), t.get("crossing", "")
        if "railway" not in t and (hw == "crossing" or cr in PASSADEIRA):
            self.travessias[n.id] = {
                "id": n.id,
                "lat": f"{lat:.7f}",
                "lon": f"{lon:.7f}",
                "highway": hw,
                "crossing": cr,
                "crossing_ref": t.get("crossing_ref", ""),
                "crossing_markings": t.get("crossing:markings", ""),
                "crossing_signals": t.get("crossing:signals", ""),
                "crossing_island": t.get("crossing:island", ""),
                "traffic_calming": t.get("traffic_calming", ""),
                "tactile_paving": t.get("tactile_paving", ""),
                "button_operated": t.get("button_operated", ""),
                "via_classe": "",
                "via_ordem": 99,
                "via_maxspeed": "",
                "via_lanes": "",
                "via_oneway": "",
                "via_nome": "",
                "n_vias": 0,
            }
        if (
            hw == "bus_stop"
            or t.get("railway") == "tram_stop"
            or (
                t.get("public_transport") == "platform"
                and (t.get("bus") == "yes" or t.get("tram") == "yes")
            )
        ):
            self.paragens.append(
                [
                    n.id,
                    f"{lat:.7f}",
                    f"{lon:.7f}",
                    hw or t.get("railway", "") or "platform",
                    t.get("name", ""),
                ]
            )
        if hw == "traffic_signals":
            self.semaforos.append([n.id, f"{lat:.7f}", f"{lon:.7f}"])
        if t.get("amenity") in ("school", "kindergarten"):
            self.escolas.append(
                [
                    "n" + str(n.id),
                    t.get("amenity"),
                    t.get("name", ""),
                    f"{lat:.7f}",
                    f"{lon:.7f}",
                ]
            )
        tipo_a = atividade(t)
        if tipo_a:
            self.atividade.append(["n" + str(n.id), tipo_a, f"{lat:.7f}", f"{lon:.7f}"])


class Vias(osmium.SimpleHandler):
    """2.ª passagem: vias de automóveis que passam pelas travessias e contornos das escolas (áreas)."""

    def __init__(self, travessias):
        super().__init__()
        self.t = travessias
        self.escolas, self.contorno, self.atividade = [], [], []

    def way(self, w):
        classe = w.tags.get("highway", "")
        if classe not in VIAS:
            return
        for nd in w.nodes:
            x = self.t.get(nd.ref)
            if x is None:
                continue
            x["n_vias"] += 1
            if VIAS[classe] < x["via_ordem"]:  # fica a via de maior categoria
                x.update(
                    {
                        "via_classe": classe,
                        "via_ordem": VIAS[classe],
                        "via_maxspeed": w.tags.get("maxspeed", ""),
                        "via_lanes": w.tags.get("lanes", ""),
                        "via_oneway": w.tags.get("oneway", ""),
                        "via_nome": w.tags.get("name", ""),
                    }
                )

    def area(self, a):
        tipo = a.tags.get("amenity", "")
        eid = ("w" if a.from_way() else "r") + str(a.orig_id())
        tipo_a = atividade(a.tags)
        if tipo_a:  # comércio e serviços desenhados como área: fica o centro
            coords = [
                (nd.lat, nd.lon)
                for anel in a.outer_rings()
                for nd in anel
                if nd.location.valid()
            ]
            if coords:
                clat = sum(c[0] for c in coords) / len(coords)
                clon = sum(c[1] for c in coords) / len(coords)
                if no_continente(clat, clon):
                    self.atividade.append([eid, tipo_a, f"{clat:.7f}", f"{clon:.7f}"])
        if tipo not in ("school", "kindergarten"):
            return
        pontos = []
        for anel in a.outer_rings():
            coords = [(nd.lat, nd.lon) for nd in anel if nd.location.valid()]
            for (la1, lo1), (la2, lo2) in zip(coords, coords[1:]):
                dy = (la2 - la1) * 111194.9
                dx = (lo2 - lo1) * 111194.9 * math.cos(math.radians((la1 + la2) / 2))
                k = max(
                    1, int(math.ceil(math.hypot(dx, dy) / 10))
                )  # um ponto de 10 em 10 m
                for i in range(k):
                    pontos.append(
                        (la1 + (la2 - la1) * i / k, lo1 + (lo2 - lo1) * i / k)
                    )
        if not pontos:
            return
        clat = sum(p[0] for p in pontos) / len(pontos)
        clon = sum(p[1] for p in pontos) / len(pontos)
        if not no_continente(clat, clon):
            return
        self.escolas.append(
            [eid, tipo, a.tags.get("name", ""), f"{clat:.7f}", f"{clon:.7f}"]
        )
        self.contorno += [[eid, f"{la:.7f}", f"{lo:.7f}"] for la, lo in pontos]


def grava(nome, cab, linhas):
    with open(nome, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cab)
        w.writerows(linhas)
    print(f"  {os.path.basename(nome)}: {len(linhas)} linhas")


def main(pbf, saida):
    os.makedirs(saida, exist_ok=True)
    nos = Nos()
    nos.apply_file(
        pbf,
        filters=[
            osmium.filter.KeyFilter(
                "highway", "crossing", "railway", "public_transport", "shop", "amenity"
            )
        ],
    )
    print(
        "1.ª passagem: travessias",
        len(nos.travessias),
        "| paragens",
        len(nos.paragens),
        "| semáforos",
        len(nos.semaforos),
        "| escolas marcadas como ponto",
        len(nos.escolas),
    )
    vias = Vias(nos.travessias)
    vias.apply_file(
        pbf,
        locations=True,
        idx="flex_mem",
        filters=[osmium.filter.EmptyTagFilter()],
    )
    print(
        "2.ª passagem: escolas com contorno",
        len(vias.escolas),
        "| pontos do contorno",
        len(vias.contorno),
    )
    cab = list(next(iter(nos.travessias.values())).keys())
    grava(
        os.path.join(saida, "passadeiras.csv"),
        cab,
        [[x[c] for c in cab] for x in nos.travessias.values()],
    )
    grava(
        os.path.join(saida, "paragens.csv"),
        ["id", "lat", "lon", "tipo", "nome"],
        nos.paragens,
    )
    grava(os.path.join(saida, "semaforos.csv"), ["id", "lat", "lon"], nos.semaforos)
    # escolas: as marcadas como ponto e as que têm contorno (uma escola pode ter as duas coisas: fica o contorno e o ponto)
    grava(
        os.path.join(saida, "escolas.csv"),
        ["id", "tipo", "nome", "lat", "lon"],
        nos.escolas + vias.escolas,
    )
    grava(
        os.path.join(saida, "escolas_contorno.csv"),
        ["id", "lat", "lon"],
        vias.contorno + [[e[0], e[3], e[4]] for e in nos.escolas],
    )
    grava(
        os.path.join(saida, "atividade.csv"),
        ["id", "tipo", "lat", "lon"],
        nos.atividade + vias.atividade,
    )


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])

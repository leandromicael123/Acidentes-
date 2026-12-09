"""Valida as imagens exportadas; os CSV são validados pelo diagnóstico comum."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from PIL import Image, ImageChops

NOMES = {
    "fig-etapas", "fig-contexto", "fig-concelhos-portugal", "fig-concentracao",
    "fig-primeiras-visitas", "fig-ganhos", "fig-riscos-em-pares", "fig-pares",
    "fig-dag-selecao", "fig-dag-pares", "fig-lisboa", "fig-validacao", "fig-caracterizacao",
    "fig-area-absoluto", "fig-ortos-dgt", "fig-rede-viaria",
    "suplemento-contagens-taxas", "suplemento-importancia-modelos",
    "suplemento-classificacao-condutores",
}

def verifica(pasta, nomes):
    linhas = []
    for nome in sorted(nomes):
        p = pasta / (nome + ".png")
        with Image.open(p) as im:
            im.verify()
        with Image.open(p) as im:
            rgb = im.convert("RGB")
            largura, altura = rgb.size
            assert largura >= 1000 and altura >= 350, (nome, rgb.size)
            assert ImageChops.difference(rgb, Image.new("RGB", rgb.size, "white")).getbbox(), nome
            dpi = im.info.get("dpi", (0, 0))
            assert min(dpi) >= 219, (nome, dpi)
        linhas.append({"figura": nome, "largura": largura, "altura": altura,
                       "dpi": round(dpi[0]), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    return linhas

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pasta", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--rapido", action="store_true")
    args = parser.parse_args()
    nomes = {"fig-etapas", "dag_selecao", "dag_pares", "fig-ortos-dgt"} if args.rapido else NOMES
    linhas = verifica(args.pasta, nomes)
    if not args.rapido:
        encontrados = {p.stem for p in args.pasta.glob("*.png")}
        assert encontrados == NOMES, {
            "em_falta": sorted(NOMES - encontrados),
            "adicionais": sorted(encontrados - NOMES),
        }
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(linhas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(linhas)} figuras verificadas.")

if __name__ == "__main__":
    main()

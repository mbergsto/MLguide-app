import json
from pathlib import Path


INPUT_FILE = Path("ontology/wikidata-output/wikidata_output.json")
OUTPUT_FILE = Path("ontology/sparql/update/2026_03_19_wikidata_methods.ru")
BASE_URI = "http://h-da.de/ml-ontology/"


def sparql_string(text):
    text = text.replace("\\", "\\\\")
    text = text.replace('"', '\\"')
    text = text.replace("\n", " ")
    return f'"{text}"'


def build_triples(item):
    if len(item["selected_candidates"]) != 1:
        return []

    candidate = item["selected_candidates"][0]
    subject = f"<{BASE_URI}{item['local_uri'][1:]}>"
    uri = f"<{candidate['uri']}>"
    description = candidate.get("description", "").strip()

    triples = [f"{subject} rdfs:seeAlso {uri} ."]
    if description:
        triples.append(f"{subject} rdfs:comment {sparql_string(description)} .")
    return triples


def main():
    data = json.loads(INPUT_FILE.read_text(encoding="utf-8"))
    triples = []
    skipped = []
    inserted_methods = 0

    for item in data["results"]:
        item_triples = build_triples(item)
        if item_triples:
            triples.extend(item_triples)
            inserted_methods += 1
        else:
            skipped.append(item["local_uri"])

    lines = [
        "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>",
        "",
        "INSERT DATA {",
    ]
    lines.extend(f"  {triple}" for triple in triples)
    lines.append("}")
    lines.append("")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")

    print(f"wrote: {OUTPUT_FILE}")
    print(f"inserted methods: {inserted_methods}")
    print(f"skipped methods: {len(skipped)}")
    if skipped:
        print("skipped because selected_candidates != 1:")
        for local_uri in skipped:
            print(local_uri)


if __name__ == "__main__":
    main()

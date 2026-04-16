# Ontology

This folder contains the ontology files and scripts used by GraphDB.

It includes:

- TTL files for the ML ontology and article data
- SPARQL update files
- scripts for matching local ML methods to Wikidata
- generated Wikidata output files

## Main Files

```text
ontology/
+-- ttl-files/                         Current TTL files
+-- ttl-files-old/                     Older TTL files kept for reference
+-- sparql/apply_sparql_updates.sh     Applies SPARQL updates to GraphDB
+-- sparql/update/                     SPARQL updates waiting to be applied
+-- sparql/done/                       SPARQL updates already applied
+-- wikidata_match_methods.py          Finds Wikidata candidates for ML methods
+-- generate_wikidata_sparql_update.py Builds SPARQL updates from selected matches
+-- wikidata-output/                   JSON output from Wikidata matching
```

## TTL Files

Current ontology files are in:

```text
ontology/ttl-files/
```

Important files include:

```text
ml_ontology.ttl
ml_articles.ttl
ml_articles_schema.ttl
ml_task_families.ttl
method_mapping.ttl
```

These files are loaded into GraphDB or used as source files for updates.

## SPARQL Updates

New SPARQL update files should be placed in:

```text
ontology/sparql/update/
```

Apply them with:

```bash
ontology/sparql/apply_sparql_updates.sh
```

The script sends each `.ru` file to GraphDB through the running backend container.

By default it uses:

```text
BACKEND_CONTAINER=mlguide-backend
```

You can override it:

```bash
BACKEND_CONTAINER=my-backend ontology/sparql/apply_sparql_updates.sh
```

After an update has been applied and checked, move it to:

```text
ontology/sparql/done/
```

## Wikidata Matching

The script `wikidata_match_methods.py` searches Wikidata for local ML methods that are missing descriptions or links.

Run it from the repository root:

```bash
python ontology/wikidata_match_methods.py
```

It reads:

```text
ontology/ttl-files/ml-ontology-missing-methods-ml_approach.ttl
```

It writes JSON output to:

```text
ontology/wikidata-output/
```

The output should be reviewed manually before creating SPARQL updates.

## Creating Wikidata SPARQL Updates

After reviewing selected Wikidata candidates, run:

```bash
python ontology/generate_wikidata_sparql_update.py
```

This creates a SPARQL update file with `rdfs:seeAlso` links and comments for selected methods.

## Notes

- Keep manual ontology changes small and traceable.
- Use dated filenames for update files.
- Check generated SPARQL before applying it.
- The `done/` folder is a history of applied changes, not the place for new work.

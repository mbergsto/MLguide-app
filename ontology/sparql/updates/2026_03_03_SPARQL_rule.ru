PREFIX : <http://h-da.de/ml-ontology/>
        PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
        PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
        CONSTRUCT {
            ?s ?p ?o .
        }
        WHERE {
            ?p a rdf:Property ;
               :inheritance :broader_inherited .
            ?s skos:broader+ ?b .
            ?b ?p ?o .
        }
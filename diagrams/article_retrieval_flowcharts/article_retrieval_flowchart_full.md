```mermaid
flowchart TD
    subgraph Inputs
        Q[/queries.yaml/]
        M[/ML method dictionary/]
        K[/Paradigm keyword files/]
    end

    subgraph Pipeline
        R([Pipeline Runner])
        F([Fetch Articles])
        E([Extract Methods])
        C([Classify ML Paradigm])
        P([Upload to Postgres])
        G([Upload to ML Knowledge Graph])
    end

    subgraph Artifacts
        A[/abstracts_dataset.csv/]
        B[/abstracts_with_ml_methods.csv/]
        D[/abstracts_with_ml_paradigm.csv/]
        T[/out.ttl/]
    end

    subgraph External Systems
        S[(Scopus API)]
        PG[(Postgres)]
        KG[(ML Knowledge Graph)]
    end

    R --> F
    F --> E
    E --> C
    C --> P
    P --> G

    Q --> F
    S --> F
    PG <--> F
    F --> A

    A --> E
    M --> E
    PG <--> E
    E --> B

    B --> C
    K --> C
    C --> D

    B --> P
    P --> PG

    B --> G
    D --> G
    G --> T
    G --> KG


```

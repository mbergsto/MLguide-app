```mermaid
flowchart TD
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

    S --> F
    PG <--> F
    F --> A

    A --> E
    PG <--> E
    E --> B

    B --> C
    C --> D

    B --> P
    P --> PG

    B --> G
    D --> G
    G --> T
    G --> KG
```

- **Pipeline Runner**
  Orchestrates the article retrieval pipeline and executes the stages in sequence.
- **Fetch Articles**
  Retrieves article metadata and abstracts from Scopus while filtering out articles that already exist or have previously been skipped.
- **Extract Methods**
  Identifies machine learning methods in article abstracts and produces a filtered dataset of relevant articles.
- **Classify ML Paradigm**
  Assigns paradigm labels such as supervised, unsupervised, reinforcement, or unknown based on keyword matching.
- **Upload to Postgres**
  Stores processed article data and embedding vectors in the relational and vector database.
- **Upload to ML Knowledge Graph**
  Converts processed article data into Turtle format and uploads it to the ML knowledge graph.
- **abstracts_dataset.csv**
  Intermediate dataset containing the fetched article metadata and abstracts.
- **abstracts_with_ml_methods.csv**
  Intermediate dataset containing articles annotated with detected machine learning methods.
- **abstracts_with_ml_paradigm.csv**
  Intermediate dataset containing articles annotated with machine learning paradigm labels.
- **out.ttl**
  Turtle serialization generated before uploading processed article data to the ML knowledge graph.
- **Scopus API**
  External source used to retrieve article search results and abstracts.
- **Postgres**
  Stores processed articles, skipped article records, and embedding vectors.
- **ML Knowledge Graph**
  Stores structured machine learning knowledge and article-related relationships.

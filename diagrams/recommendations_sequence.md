```mermaid
sequenceDiagram
    actor U as User
    participant UI as Recommendation UI
    participant FS as Recommendation Frontend Service
    participant AC as API Client
    participant RR as Recommendations Router
    participant QB as SPARQL Query Builder
    participant KGC as Knowledge Graph Client
    participant KG as ML Knowledge Graph
    participant ARS as Article Ranking Service
    participant VDB as Article Embedding Vector DB

    U->>UI: Enter recommendation criteria and submit
    UI->>FS: Create recommendation request
    FS->>AC: Send recommendation request
    AC->>RR: POST /recommendations

    RR->>QB: Build candidate retrieval query
    QB-->>RR: Candidate query
    RR->>KGC: Execute candidate query
    KGC->>KG: Retrieve candidate methods
    KG-->>KGC: Candidate methods
    KGC-->>RR: Candidate method data

    alt No problem text provided
        RR-->>AC: Return candidate methods
    else Problem text provided
        RR->>QB: Build similarity retrieval query
        QB-->>RR: Similarity query
        RR->>KGC: Execute similarity query
        KGC->>KG: Retrieve article-method relations
        KG-->>KGC: Article-method relations
        KGC-->>RR: Similarity source data

        RR->>ARS: Rank articles and derive method signals
        ARS->>VDB: Retrieve embedding-based ranking data
        VDB-->>ARS: Article vector similarity data
        ARS-->>RR: Reranked candidate methods
        RR-->>AC: Return reranked methods
    end

    AC-->>FS: Recommendation results
    FS-->>UI: Render recommendations
```

- **User**
  The person submitting recommendation criteria and viewing the returned methods.
- **Recommendation UI**
  The user interface where recommendation criteria are entered and results are presented.
- **Recommendation Frontend Service**
  The frontend logic responsible for preparing recommendation requests and handling returned results.
- **API Client**
  The HTTP client used by the frontend to send requests to the backend API.
- **Recommendations Router**
  The backend entry point that receives recommendation requests and coordinates the recommendation workflow.
- **SPARQL Query Builder**
  The backend component that constructs SPARQL queries used to retrieve recommendation-related data.
- **Knowledge Graph Client**
  The backend client responsible for executing SPARQL queries against the knowledge graph.
- **ML Knowledge Graph**
  The structured knowledge base containing machine learning concepts, methods, tasks, articles, and their relationships.
- **Article Ranking Service**
  The backend component that ranks relevant articles from the problem description and derives signals used to improve method ranking.
- **Article Embedding Vector Database**
  The vector-database storing article-embedding data used for similarity-based ranking.

```mermaid
sequenceDiagram
    actor U as User
    participant UI as Method Details UI
    participant TR as Template Resolver
    participant NBS as Notebook Builder Service
    participant GNC as GitHub Notebook Client
    participant GH as GitHub API
    participant B as Browser
    participant C as Google Colab

    U->>UI: Open method details page
    UI->>TR: Resolve notebook template
    TR-->>UI: Selected template
    UI->>UI: Render notebook source from template
    UI->>NBS: Build notebook JSON
    NBS-->>UI: Notebook JSON

    U->>UI: Click Open in Colab
    UI->>GNC: Upload notebook and get Colab URL
    GNC->>GH: Upload notebook file
    GH-->>GNC: Uploaded notebook path
    GNC-->>UI: Colab URL

    UI->>B: Open Colab URL in new tab
    B->>C: Request notebook session
    C->>GH: Load notebook from GitHub
    GH-->>C: Notebook content
    C-->>B: Render notebook in Colab

```

- **Method Details UI**
  The interface that displays the selected method and prepares the generated notebook.
- **Template Resolver**
  Selects the notebook template that best matches the chosen method and task family.
- **Notebook Builder Service**
  Converts rendered notebook source code into notebook JSON format.
- **GitHub Notebook Client**
  Uploads the generated notebook to GitHub and returns a Colab-compatible URL.
- **GitHub API**
  Stores the uploaded notebook file in the configured repository.
- **Browser**
  Opens the generated Colab link in a new tab.
- **Google Colab**
  Loads and renders the notebook from the GitHub repository.

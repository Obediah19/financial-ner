# Financial Factsheet Intelligence Pipeline

A financial document processing and knowledge graph system designed to extract structured information from mutual fund factsheets and analyse portfolio relationships across Asset Management Companies (AMCs).

The project combines Natural Language Processing (NLP), PDF text extraction, rule-based portfolio parsing, and graph-based analysis to transform unstructured financial documents into structured data. It uses a custom-trained spaCy Named Entity Recognition (NER) model to identify financial entities, followed by portfolio extraction and knowledge graph construction.

The extracted information can be used to examine company holdings, sector exposure, portfolio overlap, and similarities between mutual funds. The system also includes a Streamlit interface that supports natural-language queries over the generated knowledge graph using Google's Gemini API.

## Key Features

- **Financial Named Entity Recognition:** Identifies financial entities in mutual fund factsheets using a custom-trained spaCy NER model.
- **PDF Information Extraction:** Extracts text from financial PDF documents using PyMuPDF.
- **Portfolio Extraction:** Identifies fund holdings, company names, sector classifications, and allocation percentages using layout-aware parsing techniques.
- **Multi-AMC Support:** Includes specialised table-of-contents extractors for Axis, HDFC, ICICI Prudential, Nippon India, and SBI factsheets.
- **Financial Knowledge Graph:** Represents relationships between AMCs, mutual funds, companies, and sectors using NetworkX.
- **Portfolio Analysis:** Supports queries involving company exposure, sector allocation, fund overlap, and portfolio similarity.
- **Company Name Resolution:** Uses aliases and fuzzy matching to handle variations in company names.
- **Neo4j Integration:** Exports graph nodes and relationships into CSV files compatible with Neo4j import workflows.
- **Natural Language Querying:** Provides a Streamlit-based interface using Gemini to interpret user questions and execute corresponding graph queries.
- **Model Evaluation:** Includes dataset validation and real-world PDF benchmarking utilities.

## Technology Stack

| Component | Technologies |
|---|---|
| Programming Language | Python |
| NLP and NER | spaCy |
| PDF Processing | PyMuPDF |
| Data Processing | JSON, Python |
| Knowledge Graph | NetworkX |
| Entity Matching | RapidFuzz |
| Interactive Interface | Streamlit |
| Language Model Integration | Google Gemini API |
| Graph Database Export | Neo4j CSV Import Format |

## System Architecture

The project is organised into three primary processing layers.

### 1. Financial Document Processing

The document processing layer extracts text and portfolio information from mutual fund factsheets.

It includes:
- PDF text extraction.
- Page identification and portfolio section detection.
- Table-of-contents extraction.
- Fund identification.
- Company and sector identification.
- Portfolio percentage extraction.
- Structured JSON generation.

The portfolio extraction pipeline uses a combination of text-cleaning rules, sector recognition, prefix and suffix matching, and inherited sector information to associate holdings with their corresponding classifications.

### 2. Financial NER and Structured Extraction

The custom spaCy model identifies the following entity categories:

| Entity | Description |
|---|---|
| AMC | Asset Management Company |
| FUND | Mutual fund or investment scheme |
| COMPANY | Company or financial instrument issuer |
| SECTOR | Industry or financial sector |
| PERCENTAGE | Portfolio allocation or holding percentage |

The trained model is stored in the `training_v9/model-best` directory.

The NER pipeline processes extracted PDF text in chunks to accommodate larger financial documents. Detected entities are stored with their text, entity label, and character offsets.

### 3. Knowledge Graph and Financial Analysis

The extracted portfolio information is converted into a directed graph using NetworkX.

The graph contains four primary node categories:

- AMC
- Fund
- Company
- Sector

Relationships between these entities represent portfolio ownership and organisational associations.

| Relationship | Description |
|---|---|
| `manages` | AMC manages a mutual fund |
| `holds` | Fund holds a company or instrument |
| `in_sector` | Company belongs to a sector |

Holding percentages are stored as attributes of the corresponding `holds` relationships.

The resulting graph supports financial relationship analysis without requiring every query to reprocess the original PDF documents.

## Project Structure

```text
financial-ner/
│
├── data/
│   └── neo4j/
│       ├── nodes.csv
│       └── edges.csv
│
├── models/
│   └── financial_ner_v6/
│
├── processed/
│   ├── final_dataset.json
│   ├── gold_dataset.json
│   ├── platinum_dataset.json
│   ├── ner_sentences.json
│   ├── fund_ontology.json
│   ├── sector_ontology.json
│   └── spacy_training_data_v*.json
│
├── src/
│   ├── factsheet_to_json.py
│   ├── predict.py
│   ├── predict_factsheet.py
│   ├── predict_portfolio.py
│   ├── entity_extraction.py
│   ├── text_extraction.py
│   ├── portfolio_extractor.py
│   ├── crop_recommender.py
│   │
│   ├── knowledge_graph.py
│   ├── export_neo4j.py
│   ├── llm_graph_agent.py
│   ├── chat_app.py
│   │
│   ├── toc_extractor.py
│   ├── toc_extractors/
│   │   ├── axis.py
│   │   ├── hdfc.py
│   │   ├── icici.py
│   │   ├── nippon.py
│   │   └── sbi.py
│   │
│   ├── dataset_generator.py
│   ├── generate_ner_dataset.py
│   ├── generate_spacy_data.py
│   ├── combine_all_v9.py
│   ├── evaluate_real_world.py
│   └── validate_dataset.py
│
├── training_v7/
├── training_v8a/
├── training_v9/
│   ├── model-best/
│   └── model-last/
│
├── README.md
└── .gitignore
```

*The directory structure is representative of the repository. Additional dataset-generation, debugging, evaluation, and model-training scripts are included.*

## Installation and Setup

### Prerequisites

Ensure that the following are installed:

- Python 3.10 or later
- Git
- pip
- A compatible spaCy installation
- A Google Gemini API key for the Streamlit natural-language interface

### 1. Clone the Repository

```bash
git clone https://github.com/Obediah19/financial-ner.git

cd financial-ner
```

### 2. Create a Virtual Environment

**Windows PowerShell**

```powershell
python -m venv venv

.\venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
python3 -m venv venv

source venv/bin/activate
```

### 3. Install Dependencies

The project uses the following Python libraries:

```bash
pip install spacy
pip install pymupdf
pip install networkx
pip install rapidfuzz
pip install streamlit
pip install google-generativeai
```

For additional functionality and dataset processing, install the relevant dependencies required by the scripts being used.

The repository currently does not contain a root-level `requirements.txt` file.

### 4. Prepare the Model

The repository includes trained spaCy model artifacts.

The V9 model is located at:

```text
training_v9/model-best/
```

Load the model using:

```python
import spacy

nlp = spacy.load("training_v9/model-best")
```

The model metadata specifies spaCy version compatibility as:

```text
>=3.8.13,<3.9.0
```

Use a compatible spaCy version when loading the model.

### 5. Prepare the Input Documents

The PDF processing scripts expect factsheets to be organised under:

```text
raw/
└── factsheets/
    ├── axis/
    ├── hdfc/
    ├── icici/
    ├── nippon/
    └── sbi/
```

The raw factsheets are not included in the tracked repository. Add the relevant PDF files before running the extraction pipeline.

## Running the Application

### 1. Extract Entities from a PDF

To run the trained NER model against a financial PDF:

```bash
cd src

python predict.py ../raw/factsheets/AXIS_001.pdf
```

The script performs the following operations:

1. Opens the PDF.
2. Extracts text from its pages.
3. Processes the extracted text in chunks.
4. Runs the trained spaCy NER model.
5. Identifies the configured financial entity categories.
6. Groups the extracted entities by label.
7. Saves the predictions as a JSON file.

The output is saved alongside the input PDF with the `.predictions.json` extension.

### 2. Extract Structured Factsheet Information

To process an entire factsheet and generate structured portfolio information:

```bash
cd src

python factsheet_to_json.py ../raw/factsheets/dsp/DSP_001.pdf
```

The script identifies portfolio pages, extracts the relevant text, and processes the holdings using the layout-aware parser.

The resulting structured JSON contains:

- AMC name
- Fund name
- Company holdings
- Sector classifications
- Holding percentages

A summary containing the number of funds, extracted holdings, and sector coverage is also generated.

### 3. Run the Portfolio Extraction Pipeline

For portfolio extraction using the dedicated parsing script:

```bash
cd src

python predict_portfolio.py ../raw/factsheets/AXIS_001.pdf
```

The output is saved as:

```text
AXIS_001.portfolio.json
```

This pipeline uses sector dictionaries, aliases, and parsing heuristics to associate company names with portfolio percentages and sector classifications.

### 4. Build the Knowledge Graph

The `knowledge_graph.py` module builds a directed graph from structured factsheet data.

From the `src` directory:

```bash
python knowledge_graph.py
```

The module reads structured JSON files from the `raw/factsheets` directory, constructs the graph, and saves it as:

```text
graph.pkl
```

If a previously generated graph exists, the module loads it rather than rebuilding it.

The graph can subsequently be queried using the analytical functions defined in the module.

### 5. Export Graph Data to Neo4j

To export the graph into Neo4j-compatible CSV files:

```bash
python export_neo4j.py
```

The export generates:

```text
data/
└── neo4j/
    ├── nodes.csv
    └── edges.csv
```

The node file contains entity identifiers, names, and labels.

The edge file contains relationship endpoints, relationship types, and holding percentages.

These files can be used with Neo4j's CSV import workflow to construct the corresponding graph database.

### 6. Launch the Financial Knowledge Graph Chat Interface

The repository includes a Streamlit application that supports natural-language queries over the financial knowledge graph.

Run the application from the `src` directory:

```bash
streamlit run chat_app.py
```

Enter a Gemini API key in the sidebar to enable natural-language query interpretation.

The application uses Gemini 2.5 Flash to classify user questions into supported query categories. The resulting intent and extracted parameters are passed to the corresponding graph-query functions.

The interface supports questions involving:

- Funds holding a particular company.
- Holdings within a specified sector.
- Funds containing two specified companies.
- Companies appearing across multiple AMCs.
- Funds investing across multiple sectors.
- AMC diversification.
- Company popularity across mutual funds.
- Sector allocation rankings.
- Comparisons between AMCs.
- Similarity between mutual funds.

The graph analysis itself is performed using NetworkX.

## Portfolio Analysis Capabilities

The knowledge graph module includes several analytical operations.

| Analysis | Description |
|---|---|
| Company Exposure | Identifies funds holding a particular company and their allocation percentages |
| Sector Exposure | Calculates AMC exposure to a selected sector |
| Fund Overlap | Identifies common company holdings between two funds |
| Fund Similarity | Calculates portfolio similarity using Jaccard similarity |
| AMC Diversification | Compares AMCs based on the number of represented sectors |
| Company Popularity | Ranks companies by the number of funds holding them |
| Sector Ranking | Ranks sectors using aggregated holding percentages |
| AMC Comparison | Compares company holdings across two AMCs |
| Similar Fund Discovery | Identifies funds with similar company holdings |

### Fund Similarity

The implementation uses the Jaccard similarity coefficient to compare the holdings of two funds.

The calculation is:

\[
J(A,B)=\frac{|A\cap B|}{|A\cup B|}
\]

Where:

- A represents the set of companies held by the first fund.
- B represents the set of companies held by the second fund.
- The intersection represents their shared holdings.
- The union represents all distinct holdings across both funds.

A higher score indicates greater overlap between the two portfolios.

## Model Information and Evaluation

The repository contains multiple iterations of financial NER models, including V6, V7, V8A, and V9.

The V9 model supports five entity categories:

- AMC
- FUND
- COMPANY
- SECTOR
- PERCENTAGE

According to the committed `training_v9/model-best/meta.json` metadata, the recorded evaluation metrics are:

| Metric | Recorded Score |
|---|---:|
| Precision | 97.00% |
| Recall | 99.09% |
| F1 Score | 98.04% |

These figures are the model's recorded spaCy evaluation results. They should not be interpreted as independently verified production performance or as a guarantee of accuracy across unseen financial documents.

The repository also contains `evaluate_real_world.py`, which provides an evaluation utility for processing unseen PDF factsheets and generating reports on entity counts, duplicate rates, fragments, and suspicious extractions.

## Dataset and Training Pipeline

The project includes a collection of financial datasets and supporting utilities for preparing spaCy training data.

The dataset development process includes:

1. Extracting text and portfolio information from financial factsheets.
2. Identifying funds and their associated holdings.
3. Preparing structured annotations for financial entities.
4. Converting annotated data into spaCy-compatible formats.
5. Combining datasets from multiple AMCs.
6. Splitting the consolidated dataset into training, development, and testing sets.
7. Validating entity annotations and dataset quality.

The V9 consolidation script combines datasets from Axis, ICICI, HDFC, SBI, and Nippon India.

It uses an 80:10:10 split for training, development, and testing.

Relevant scripts are available in the `src/` directory, including:

- `dataset_generator.py`
- `generate_ner_dataset.py`
- `generate_spacy_data.py`
- `combine_all_v9.py`
- `validate_dataset.py`
- `evaluate_real_world.py`

## Repository Limitations

- The pipeline primarily uses text extraction from PDFs. It is not a complete document-layout or vision-based extraction system.
- The portfolio parser relies on predefined rules and sector dictionaries. Unfamiliar layouts may require additional parsing logic.
- Table-of-contents extraction currently includes AMC-specific implementations.
- Financial entity extraction and portfolio relationship reconstruction are separate stages; correctly identifying entities does not automatically guarantee correct association between holdings and percentages.
- The knowledge graph depends on correctly structured input data.
- The current natural-language chat interface relies on Gemini API access for intent classification.
- The lightweight agent in `llm_graph_agent.py` uses predefined intent-matching logic and is not equivalent to the Gemini-backed Streamlit application.
- Graph analysis results depend on the quality, completeness, and consistency of the underlying factsheets.
- Some scripts are experimental or AMC-specific and may require changes to their input paths and execution directories.

## Contributing

Contributions are welcome.

For significant changes, open an issue describing the proposed modification before submitting a pull request. Changes to entity extraction, portfolio parsing, graph construction, or analytical operations should include appropriate validation and test cases.

## License

No license file is currently included in this repository. Permission for reuse and redistribution has therefore not been explicitly established.

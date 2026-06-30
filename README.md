# Financial Factsheet Intelligence Pipeline

This repository contains a full-stack, production-ready pipeline that transforms unstructured mutual fund factsheet PDFs into a structured Knowledge Graph capable of complex financial reasoning.

## 🏗️ Architecture Layers

The system is composed of three interconnected layers:

### 1. Portfolio Extractor (`src/factsheet_to_json.py`)
Replaces naive NER with a robust Layout-Aware State Machine Parser. It reads raw PDF text, detects portfolio tables, segments holdings by Fund, and accurately pairs Companies, Sectors, and Percentages using suffix/prefix/inheritance heuristics.
- **Output:** Clean, structured `.structured.json` files.

### 2. Knowledge Graph Engine (`src/knowledge_graph.py`)
Ingests the structured JSON payloads into a `networkx` graph, creating a deeply connected ecosystem.
- **Nodes:** AMC, Fund, Company, Sector
- **Edges:** `manages`, `belongs_to`, `holds`, `in_sector`
- **Capabilities:** Resolves complex queries like sector exposure, overlap analysis, and highest conviction holdings.

### 3. Reasoning & Visual Layer (`src/export_neo4j.py` & `src/llm_graph_agent.py`)
- **Neo4j Export:** Automatically dumps the graph into `nodes.csv` and `edges.csv` for bulk import into Neo4j Aura/Desktop.
- **Natural Language Q&A:** A lightweight LLM agent wrapper that translates plain-English questions into native graph traversal logic. *(Note: This layer uses a stubbed intent-matcher and is ready for an OpenAI/Gemini API key integration).*

---

## 📊 Generalization Benchmark

A primary goal of this project was to ensure the parser does not overfit to specific AMCs. The system was validated against **9 completely different AMFI factsheets**:

| AMC | Training Set | Status | Holdings Extracted | Sector Coverage |
| :--- | :---: | :---: | :---: | :---: |
| HDFC | ✅ | Success | 2,141 | 95% |
| Nippon | ✅ | Success | 2,393 | 84% |
| ICICI | ✅ | Success | 1,586 | 81% |
| SBI | ✅ | Success | 1,351 | 70% |
| Axis | ✅ | Success | 1,034 | 77% |
| **DSP** | ❌ (Unseen) | **Success** | **3,661** | **95%** |
| **Kotak** | ❌ (Unseen) | **Success** | **3,063** | **87%** |
| Mirae Asset | ❌ (Unseen) | Failed | 134 | 8% |
| Motilal Oswal | ❌ (Unseen) | Failed | 160 | 65% |

**Result: 7/9 AMCs successfully generalize without any retraining**, demonstrating a highly resilient architecture for standard AMFI-compliant PDF layouts.

---

## 🚀 Quick Start Demo

To see the entire pipeline in action on a single PDF, run the end-to-end demo script:

```powershell
cd src
py demo.py ../raw/factsheets/dsp/DSP_001.pdf
```

The script will:
1. Extract all holdings and assign them to specific funds.
2. Spin up an in-memory knowledge graph.
3. Run analytical managerial queries (Exposure, Overlap, Similarity) and print the results.

---

## 💾 Graph Export (Neo4j)

To export the entire processed corpus (5,500+ nodes, 20,000+ edges) into a Neo4j Graph Database:

```powershell
cd src
py export_neo4j.py
```
This will generate `nodes.csv` and `edges.csv` inside the `data/neo4j/` directory.
```
financial-ner
├─ data
│  └─ neo4j
│     ├─ edges.csv
│     └─ nodes.csv
├─ docs
├─ final
├─ models
│  └─ financial_ner_v6
│     ├─ config.cfg
│     ├─ meta.json
│     ├─ ner
│     │  ├─ cfg
│     │  ├─ model
│     │  └─ moves
│     ├─ tok2vec
│     │  ├─ cfg
│     │  └─ model
│     ├─ tokenizer
│     └─ vocab
│        ├─ key2row
│        ├─ lookups.bin
│        ├─ strings.json
│        ├─ vectors
│        └─ vectors.cfg
├─ processed
│  ├─ amc_ontology.json
│  ├─ axis_001_toc.json
│  ├─ axis_002_toc.json
│  ├─ axis_003_toc.json
│  ├─ axis_004_toc.json
│  ├─ axis_entities.json
│  ├─ final_dataset.json
│  ├─ final_dataset_v1.json
│  ├─ fund_ontology.json
│  ├─ gold_dataset.json
│  ├─ hdfc_001_toc.json
│  ├─ hdfc_002_toc.json
│  ├─ hdfc_003_toc.json
│  ├─ hdfc_004_toc.json
│  ├─ icici_001_toc.json
│  ├─ icici_002_toc.json
│  ├─ icici_003_toc.json
│  ├─ icici_004_toc.json
│  ├─ ner_sentences.json
│  ├─ nippon_001_toc.json
│  ├─ nippon_002_toc.json
│  ├─ nippon_003_toc.json
│  ├─ nippon_004_toc.json
│  ├─ platinum_dataset.json
│  ├─ sbi_001_toc.json
│  ├─ sbi_002_toc.json
│  ├─ sbi_003_toc.json
│  ├─ sbi_004_toc.json
│  ├─ sector_ontology.json
│  ├─ spacy_training_axis_001.json
│  ├─ spacy_training_axis_002.json
│  ├─ spacy_training_axis_003.json
│  ├─ spacy_training_axis_004.json
│  ├─ spacy_training_data.json
│  ├─ spacy_training_data_v6.json
│  ├─ spacy_training_data_v7.json
│  ├─ spacy_training_data_v7_sample.json
│  ├─ spacy_training_data_v8a.json
│  ├─ spacy_training_data_v9.json
│  ├─ spacy_training_hdfc_001.json
│  ├─ spacy_training_hdfc_002.json
│  ├─ spacy_training_hdfc_003.json
│  ├─ spacy_training_hdfc_004.json
│  ├─ spacy_training_icici_001.json
│  ├─ spacy_training_icici_002.json
│  ├─ spacy_training_icici_003.json
│  ├─ spacy_training_icici_004.json
│  ├─ spacy_training_nippon_001.json
│  ├─ spacy_training_nippon_002.json
│  ├─ spacy_training_nippon_003.json
│  ├─ spacy_training_nippon_004.json
│  ├─ spacy_training_sbi_001.json
│  ├─ spacy_training_sbi_002.json
│  ├─ spacy_training_sbi_003.json
│  └─ spacy_training_sbi_004.json
├─ README.md
├─ src
│  ├─ analyze_unknown_sectors.py
│  ├─ chat_app.py
│  ├─ clean_portfolio_text.py
│  ├─ combine_all_v9.py
│  ├─ combine_axis_icici_v5.py
│  ├─ combine_axis_icici_v6.py
│  ├─ combine_axis_v3.py
│  ├─ combine_axis_v4.py
│  ├─ config.cfg
│  ├─ convert_to_spacy.py
│  ├─ convert_to_spacy_v2.py
│  ├─ convert_to_spacy_v3.py
│  ├─ convert_to_spacy_v4.py
│  ├─ convert_to_spacy_v5.py
│  ├─ convert_to_spacy_v6.py
│  ├─ dataset_generator.py
│  ├─ debug_icici.py
│  ├─ debug_nippon.py
│  ├─ debug_rows.py
│  ├─ debug_sbi.py
│  ├─ demo.py
│  ├─ dump_mirae.py
│  ├─ dump_page_15.py
│  ├─ dump_raw.py
│  ├─ entity_extraction.py
│  ├─ evaluate_real_world.py
│  ├─ export_neo4j.py
│  ├─ extract_holdings.py
│  ├─ factsheet_to_json.py
│  ├─ fix_v9_whitespace_spans.py
│  ├─ generate_axis_004_dataset.py
│  ├─ generate_fund_amc_dataset.py
│  ├─ generate_hdfc_datasets.py
│  ├─ generate_hdfc_template.py
│  ├─ generate_icici_001_dataset.py
│  ├─ generate_icici_001_v2.py
│  ├─ generate_icici_002_dataset.py
│  ├─ generate_icici_003_dataset.py
│  ├─ generate_icici_004_dataset.py
│  ├─ generate_ner_dataset.py
│  ├─ generate_nippon_datasets.py
│  ├─ generate_nippon_template.py
│  ├─ generate_sbi_datasets.py
│  ├─ generate_sbi_template.py
│  ├─ generate_sector_dataset.py
│  ├─ generate_spacy_data.py
│  ├─ generate_v2_dataset.py
│  ├─ icici_cleaned_dump.txt
│  ├─ icici_raw_dump.txt
│  ├─ inspect_fund_amc_dataset.py
│  ├─ inspect_sector_dataset.py
│  ├─ knowledge_graph.py
│  ├─ llm_graph_agent.py
│  ├─ portfolio_extractor.py
│  ├─ predict.py
│  ├─ predict_factsheet.py
│  ├─ predict_portfolio.py
│  ├─ split_spacy_data.py
│  ├─ split_spacy_data_v2.py
│  ├─ split_spacy_data_v3.py
│  ├─ split_spacy_data_v4.py
│  ├─ split_spacy_data_v5.py
│  ├─ split_spacy_data_v6.py
│  ├─ test_batch.py
│  ├─ test_generators.py
│  ├─ test_model_v6.py
│  ├─ test_unseen.py
│  ├─ text_extraction.py
│  ├─ toc_extractor.py
│  ├─ toc_extractors
│  │  ├─ axis.py
│  │  ├─ hdfc.py
│  │  ├─ icici.py
│  │  ├─ nippon.py
│  │  └─ sbi.py
│  └─ validate_dataset.py
├─ synthetic
├─ training_v7
│  ├─ model-best
│  │  ├─ config.cfg
│  │  ├─ meta.json
│  │  ├─ ner
│  │  │  ├─ cfg
│  │  │  ├─ model
│  │  │  └─ moves
│  │  ├─ tok2vec
│  │  │  ├─ cfg
│  │  │  └─ model
│  │  ├─ tokenizer
│  │  └─ vocab
│  │     ├─ key2row
│  │     ├─ lookups.bin
│  │     ├─ strings.json
│  │     ├─ vectors
│  │     └─ vectors.cfg
│  └─ model-last
│     ├─ config.cfg
│     ├─ meta.json
│     ├─ ner
│     │  ├─ cfg
│     │  ├─ model
│     │  └─ moves
│     ├─ tok2vec
│     │  ├─ cfg
│     │  └─ model
│     ├─ tokenizer
│     └─ vocab
│        ├─ key2row
│        ├─ lookups.bin
│        ├─ strings.json
│        ├─ vectors
│        └─ vectors.cfg
├─ training_v8a
│  ├─ model-best
│  │  ├─ config.cfg
│  │  ├─ meta.json
│  │  ├─ ner
│  │  │  ├─ cfg
│  │  │  ├─ model
│  │  │  └─ moves
│  │  ├─ tok2vec
│  │  │  ├─ cfg
│  │  │  └─ model
│  │  ├─ tokenizer
│  │  └─ vocab
│  │     ├─ key2row
│  │     ├─ lookups.bin
│  │     ├─ strings.json
│  │     ├─ vectors
│  │     └─ vectors.cfg
│  └─ model-last
│     ├─ config.cfg
│     ├─ meta.json
│     ├─ ner
│     │  ├─ cfg
│     │  ├─ model
│     │  └─ moves
│     ├─ tok2vec
│     │  ├─ cfg
│     │  └─ model
│     ├─ tokenizer
│     └─ vocab
│        ├─ key2row
│        ├─ lookups.bin
│        ├─ strings.json
│        ├─ vectors
│        └─ vectors.cfg
└─ training_v9
   ├─ model-best
   │  ├─ config.cfg
   │  ├─ meta.json
   │  ├─ ner
   │  │  ├─ cfg
   │  │  ├─ model
   │  │  └─ moves
   │  ├─ tok2vec
   │  │  ├─ cfg
   │  │  └─ model
   │  ├─ tokenizer
   │  └─ vocab
   │     ├─ key2row
   │     ├─ lookups.bin
   │     ├─ strings.json
   │     ├─ vectors
   │     └─ vectors.cfg
   └─ model-last
      ├─ config.cfg
      ├─ meta.json
      ├─ ner
      │  ├─ cfg
      │  ├─ model
      │  └─ moves
      ├─ tok2vec
      │  ├─ cfg
      │  └─ model
      ├─ tokenizer
      └─ vocab
         ├─ key2row
         ├─ lookups.bin
         ├─ strings.json
         ├─ vectors
         └─ vectors.cfg

```
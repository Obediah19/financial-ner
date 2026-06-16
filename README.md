# Financial NER

A spaCy-based Named Entity Recognition (NER) system for extracting portfolio holdings information from Indian mutual fund factsheets.

## Entities

- COMPANY
- PERCENTAGE

## Current Model

financial_ner_v6

## Performance

| Metric | Score |
|---------|--------|
| Precision | 98.42% |
| Recall | 98.21% |
| F1 Score | 98.32% |

## Supported AMCs

### Used for training
- Axis Mutual Fund
- ICICI Prudential Mutual Fund

### Templates prepared
- HDFC Mutual Fund
- SBI Mutual Fund
- Nippon India Mutual Fund

## Example

Input:

ICICI Bank Limited
Banks
7.40%

Output:

ICICI Bank Limited → COMPANY

7.40% → PERCENTAGE

## Running the model

```python
import spacy

nlp = spacy.load("./models/financial_ner_v6")

doc = nlp(
    "ICICI Bank Limited\nBanks\n7.40%"
)

for ent in doc.ents:
    print(ent.text, ent.label_)
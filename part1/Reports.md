# Property Advertisement Extraction — Report

## 1. Project Overview

The objective of this project was to extract structured property information from 40 unstructured property advertisements using a locally running Large Language Model (LLM).

The Qwen3 1.7B model was used with llama.cpp through Python. The extracted information includes:

- Listing type
- Number of bedrooms
- Number of bathrooms
- Floor area in square metres
- Furnishing status
- Property view

## 2. Tools and Technologies

- **Programming Language:** Python
- **LLM:** Qwen3 1.7B
- **Inference Engine:** llama.cpp
- **Python Library:** llama-cpp-python
- **Output Format:** JSON

## 3. Processing Results

The program attempted to process all 40 property advertisements.

| Metric | Result |
|---|---:|
| Total advertisements | 40 |
| Successfully processed | 32 |
| Failed advertisements | 8 |
| Success rate | 80% |

### Failed Advertisements

The following advertisements failed during processing:

L07, L08, L13, L16, L20, L22, L30, L31.

These failures require further investigation and debugging.

## 4. Token Usage

Token usage recorded by the program:

| Token Metric | Count |
|---|---:|
| Input tokens | 11,694 |
| Output tokens | 2,160 |
| Total tokens | 13,854 |
| Average tokens per advertisement | 346.35 |

The average is calculated by dividing the total recorded tokens by all 40 advertisements.

## 5. Manual Evaluation

Ten advertisements were manually labelled before evaluating the model output.

The manually labelled data is stored in `my_labels.json`.

The model predictions should be compared against these manual labels to calculate field-level accuracy.

## 6. Challenges

- Some advertisements contain inconsistent or incomplete information.
- Property sizes are represented using different units, such as square feet and square metres.
- Some advertisements describe room dimensions instead of directly providing floor area.
- The local LLM did not successfully process all advertisements.
- Some outputs may require additional validation and correction.

## 7. Conclusion

The Qwen3 1.7B model was successfully integrated with Python using llama.cpp to extract structured information from property advertisements.

The program successfully processed 32 out of 40 advertisements, achieving an 80% processing success rate.

Further improvements are required to handle failed advertisements and improve extraction reliability.

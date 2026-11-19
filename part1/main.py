
import json
import re
from pathlib import Path

from llama_cpp import Llama


# --------------------------------------------------
# 1. FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
PART1_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "models" / "Qwen3-1.7B-Q4_K_M.gguf"
LISTINGS_PATH = PART1_DIR / "listings.json"
RESULTS_PATH = PART1_DIR / "results.json"


# --------------------------------------------------
# 2. LOAD MODEL
# --------------------------------------------------

print("Loading Qwen3 model...")

if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

if not LISTINGS_PATH.exists():
    raise FileNotFoundError(f"Listings file not found: {LISTINGS_PATH}")

llm = Llama(
    model_path=str(MODEL_PATH),
    n_ctx=2048,
    n_threads=4,
    verbose=False
)

print("Model loaded successfully!")


# --------------------------------------------------
# 3. EXTRACT FLOOR AREA
# --------------------------------------------------

def extract_floor_area(text):

    text = text.lower().replace(",", "")

    # Dimensions:
    # 12 x 14 ft
    # 16 ft x 14 ft
    # 10x12 feet
    # 14 by 14 feet
    # 13' x 15'

    dimension_pattern = (
        r"(\d+(?:\.\d+)?)\s*(?:ft|feet|')?\s*"
        r"(?:x|×|by)\s*"
        r"(\d+(?:\.\d+)?)\s*(?:ft|feet|')"
    )

    match = re.search(dimension_pattern, text)

    if match:
        length = float(match.group(1))
        width = float(match.group(2))

        area_sqft = length * width

        return round(area_sqft * 0.092903, 1)

    # Square feet: ranges and single values
    sqft_unit = r"(?:square feet|sq\.?\s*ft\.?|sqft)"

    sqft_range_pattern = (
        r"(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*"
        r"(\d+(?:\.\d+)?)\s*" + sqft_unit
    )

    match = re.search(sqft_range_pattern, text)

    if match:
        value = (
            float(match.group(1)) +
            float(match.group(2))
        ) / 2

        return round(value * 0.092903, 1)

    sqft_single_pattern = (
        r"(\d+(?:\.\d+)?)\s*" + sqft_unit
    )

    match = re.search(sqft_single_pattern, text)

    if match:
        value = float(match.group(1))
        return round(value * 0.092903, 1)

    # Square metres: ranges and single values
    sqm_unit = (
        r"(?:square metres?|square meters?|"
        r"sq\.?\s*m\.?|sqm|m²|m2)"
    )

    sqm_range_pattern = (
        r"(\d+(?:\.\d+)?)\s*(?:-|–|to)\s*"
        r"(\d+(?:\.\d+)?)\s*" + sqm_unit
    )

    match = re.search(sqm_range_pattern, text)

    if match:
        value = (
            float(match.group(1)) +
            float(match.group(2))
        ) / 2

        return round(value, 1)

    sqm_single_pattern = (
        r"(\d+(?:\.\d+)?)\s*" + sqm_unit
    )

    match = re.search(sqm_single_pattern, text)

    if match:
        return round(float(match.group(1)), 1)

    # No floor area found.
    # Perches and acres are not floor area.
    return None


# --------------------------------------------------
# 4. EXTRACT FURNISHING
# --------------------------------------------------

def extract_furnished(text):

    text = text.lower()

    if re.search(r"\bunfurnished\b|\bnot furnished\b", text):
        return "no"

    if re.search(
        r"\bsemi[- ]furnished\b|"
        r"\bpartly furnished\b|"
        r"\bpart furnished\b",
        text
    ):
        return "partly"

    if re.search(r"\bfully furnished\b|\bfurnished\b", text):
        return "yes"

    return None


# --------------------------------------------------
# 5. PARSE MODEL JSON
# --------------------------------------------------

def parse_model_response(response_text):

    if not response_text:
        raise ValueError("Empty response from model.")

    # Remove Qwen3 thinking section if present
    if "</think>" in response_text:
        response_text = response_text.split("</think>")[-1]

    response_text = response_text.replace("```json", "")
    response_text = response_text.replace("```", "")
    response_text = response_text.strip()

    start = response_text.find("{")
    end = response_text.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("No JSON object found in model response.")

    json_text = response_text[start:end + 1]

    return json.loads(json_text)


# --------------------------------------------------
# 6. VALIDATE MODEL OUTPUT
# --------------------------------------------------

def validate_result(result, listing_id):

    if not isinstance(result, dict):
        raise ValueError("Model output must be a JSON object.")

    required_fields = [
        "id",
        "listing_type",
        "bedrooms",
        "bathrooms",
        "floor_area_m2",
        "furnished",
        "view"
    ]

    for field in required_fields:
        if field not in result:
            raise ValueError(f"Missing field: {field}")

    result["id"] = listing_id

    allowed_types = ["room", "apartment", "house"]
    allowed_furnished = ["yes", "partly", "no"]
    allowed_views = ["sea", "lake", "garden", "city", "mountain"]

    if result["listing_type"] not in allowed_types:
        raise ValueError(
            f"Invalid listing type: {result['listing_type']}"
        )

    if result["furnished"] not in allowed_furnished + [None]:
        raise ValueError("Invalid furnishing value.")

    if result["view"] not in allowed_views + [None]:
        raise ValueError("Invalid view value.")

    for field in ["bedrooms", "bathrooms"]:
        value = result[field]

        if value is not None:
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(
                    f"{field} must be an integer or null."
                )

    if result["listing_type"] == "room":
        result["bedrooms"] = 1

    return result


# --------------------------------------------------
# 7. PROCESS ONE LISTING USING QWEN3
# --------------------------------------------------

def process_listing(listing):

    listing_id = listing.get("id")
    title = listing.get("title", "")
    advertisement_text = listing.get("text", "")

    combined_text = f"{title}. {advertisement_text}"

    prompt = f"""
/no_think

Extract property information from this advertisement.

Return ONLY one valid JSON object.

Use exactly these fields:

{{
    "id": "{listing_id}",
    "listing_type": null,
    "bedrooms": null,
    "bathrooms": null,
    "floor_area_m2": null,
    "furnished": null,
    "view": null
}}

Rules:

1. listing_type must be room, apartment, or house.
2. A single room or hotel room always has 1 bedroom.
3. bedrooms and bathrooms must be integers or null.
4. Missing information must be null.
5. Do not use land size as floor area.
6. Do not calculate floor area from perches or acres.
7. Square feet must be converted into square metres.
8. For dimensions, calculate length multiplied by width.
9. For size ranges, use the midpoint.
10. Trust advertisement text if title and text disagree.
11. furnished must be yes, partly, no, or null.
12. Unfurnished means no.
13. Semi-furnished means partly.
14. Fully furnished means yes.
15. view must be sea, lake, garden, city, mountain, or null.
16. Do not guess missing information.

Do not include explanations or markdown.

Advertisement:
{combined_text}
"""

    response = llm.create_chat_completion(
        messages=[
            {
                "role": "system",
                "content": (
                    "You extract structured property data. "
                    "Return only a valid JSON object. "
                    "Do not provide reasoning or explanations."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.0,
        max_tokens=700
    )

    usage = response.get("usage", {})

    choice = response["choices"][0]

    if choice.get("finish_reason") == "length":
        raise ValueError("Model response was truncated.")

    response_text = choice["message"].get("content", "")

    result = parse_model_response(response_text)

    # Always use the original listing ID
    result["id"] = listing_id

    # Deterministic Python extraction
    result["floor_area_m2"] = extract_floor_area(combined_text)

    result["furnished"] = extract_furnished(combined_text)

    # Validate extracted data
    result = validate_result(result, listing_id)

    return result, usage


# --------------------------------------------------
# 8. PROCESS ALL 40 LISTINGS
# --------------------------------------------------

def main():

    with open(LISTINGS_PATH, "r", encoding="utf-8") as file:
        listings = json.load(file)

    if isinstance(listings, dict):
        listings = listings.get("listings", [])

    if not isinstance(listings, list):
        raise ValueError("listings.json must contain a list.")

    results = []

    total_input_tokens = 0
    total_output_tokens = 0

    failed_listings = []

    for index, listing in enumerate(listings, start=1):

        print(
            f"\nProcessing listing {index}/{len(listings)}"
        )

        try:
            result, usage = process_listing(listing)

            results.append(result)

            total_input_tokens += usage.get("prompt_tokens", 0)
            total_output_tokens += usage.get("completion_tokens", 0)

            print(json.dumps(result, indent=2, ensure_ascii=False))

        except Exception as error:

            listing_id = listing.get("id", "Unknown")

            failed_listings.append(listing_id)

            print(f"Error processing {listing_id}: {error}")

        # Save after every listing so progress is not lost
        with open(RESULTS_PATH, "w", encoding="utf-8") as file:
            json.dump(results, file, indent=2, ensure_ascii=False)

    # --------------------------------------------------
    # 9. PROCESSING SUMMARY
    # --------------------------------------------------

    total_tokens = total_input_tokens + total_output_tokens

    print("\n========== PROCESSING SUMMARY ==========")

    print(f"Total listings: {len(listings)}")
    print(f"Successful listings: {len(results)}")
    print(f"Failed listings: {len(failed_listings)}")

    print(f"Input tokens: {total_input_tokens}")
    print(f"Output tokens: {total_output_tokens}")
    print(f"Total tokens: {total_tokens}")

    if len(listings) > 0:
        print(
            f"Average tokens per advert: "
            f"{total_tokens / len(listings):.2f}"
        )

    if failed_listings:
        print("\nFailed listing IDs:")
        print(", ".join(failed_listings))

    print(f"\nResults saved to: {RESULTS_PATH}")


# --------------------------------------------------
# 10. RUN PROGRAM
# --------------------------------------------------

if __name__ == "__main__":
    main()

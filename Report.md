from pathlib import Path
import pypandoc

report = r"""# Technical Assignment Report

## Part 1 – Property Advert Extraction

### Approach

I used the required **Qwen3 1.7B Q4_K_M GGUF model** locally through **llama.cpp**. I did not use a hosted language-model API. A Python script loads the property adverts, sends each advert to the local model with instructions to extract the required fields, and saves the model's response as structured JSON.

I used the assignment examples to guide the output format. The extraction covers details such as bedrooms, bathrooms, floor area, furnishing, view, rent and other property information. I also used JSON parsing and basic validation so that the output could be saved in a consistent format.

I prepared manual labels for 10 adverts as the evaluation reference. The evaluation should compare each extracted field with the corresponding manual label, rather than judging only whether the complete JSON object looks correct.

### Accuracy and token usage

The actual evaluation figures must come from the program's evaluation and token-usage output. They should not be estimated.

| Measurement | Result |
|---|---:|
| Number of manually labelled adverts | 10 |
| Field-level accuracy on the 10 adverts | `null` – insert measured result |
| Average input tokens per advert | `null` – insert measured result |
| Average output tokens per advert | `null` – insert measured result |

Replace these placeholders with the measured values before submission. If token usage is recorded separately for each advert, the report can include the average and, if useful, the range.

### What went wrong and what I would improve

During development, I encountered a compatibility issue because the installed Python `llama.cpp` package did not accept the `chat_template_kwargs` argument used in an earlier version of the code. I identified this from the error message and adjusted the model call to match the installed package interface.

A small local model can misunderstand short, incomplete or ambiguous adverts. For example, it may confuse a property's total area with another measurement, or fail to distinguish information that is not stated from information that is genuinely false. Output formatting can also be inconsistent.

I would improve this by making the extraction instructions more precise, validating every field and unit, and representing information that is not stated as `null` instead of guessing. I would also review incorrect fields in the 10 labelled examples and use those errors to improve the prompt. A larger evaluation set would give a more reliable measure of performance.

## Part 2 – Floor Plan to 3D Model

### Approach

I used a Python script (`build.py`) running inside **Blender 5.3**. The script reads `plan.json` and creates a 3D model using the supplied coordinates and dimensions. It creates a separate floor for each valid room, wall objects, and openings for doors, windows and fixed glazing. Room colours are assigned as materials, and the scene is exported as `out.glb`.

The script uses the plan coordinates in metres: plan X maps to Blender X, plan Y maps to Blender Y, and the floor surface is placed at Z = 0. Wall height and thickness are read from the plan. The GLB is exported using Blender's glTF exporter with its default axis settings and without enabling Draco compression.

### Wall and opening generation

Each wall is created as a rectangular 3D box centred on the supplied wall line. The wall line represents the centre of the wall. For each valid door, window or fixed-glazing entry, the script finds the referenced wall and calculates the opening position using the wall's start point and the opening offset.

The script creates a temporary box-shaped cutter at the opening's position and applies a Blender Boolean **Difference** operation to subtract it from the wall. The cutter is made deeper than the wall thickness so that it passes through the wall. The opening's width, height and sill height are used to position and size the cut. Frames, door panels, handles and glazing details are added after the wall cut.

The plan can contain opening measurements in centimetres as well as metres. The script converts centimetre-based fields such as `from_start_cm`, `width_cm`, `height_cm` and `sill_cm` into metres before validation and geometry creation.

### Validation and error handling

The script checks the plan before creating the model. It validates room corners, room areas, wall coordinates, wall lengths, opening dimensions, wall references and room colours. It also checks wall endpoint connectivity and detects overlapping openings on the same wall.

Invalid openings are skipped and recorded in `warnings.json`. For example, the supplied warning for door **D2** says that it references **W99**, which is not a valid wall in the plan. The script therefore cannot safely create that opening and records the problem rather than assigning it to a different wall.

The initial build produced wall-creation errors for several walls (W1, W2, W3, W4, W5, W6 and W8). The error message was:

`Vector addition: vectors must have the same dimensions for this operation`

The cause was inconsistent coordinate dimensions: the plan provides 2D X/Y points, while some Blender geometry operations use 3D X/Y/Z vectors. I updated the geometry code to convert wall endpoints into 3D vectors with Z = 0 before performing vector calculations. This correction was applied to both wall creation and opening-detail placement.

The initial validation also reported that the W2 end point and W3 start point were not connected to another wall within the script's connectivity tolerance. These are plan-geometry warnings, separate from the vector-dimension error. The coordinates are not silently changed; the warnings should be checked against the original floor plan.

### What I would improve

The model is a basic architectural representation rather than a complete construction model. Further improvements could include more robust wall-corner and wall-junction handling, support for more complex room polygons, and additional checks for Boolean results. I would also improve the glass material and add more realistic door and window details.

A successful GLB export alone does not prove that the geometry is correct. The exported `out.glb` should be opened in Blender or a glTF viewer and visually checked. The screenshot should show the generated flat clearly and be saved in the `part2` folder as requested.

## Final verification before submission

Before submitting, I will:

1. Run the required command:

   ```powershell
   blender --background --python build.py -- plan.json out.glb
   ```

2. Check that `out.glb` is generated and is not empty.
3. Review the newly generated `warnings.json` and confirm that the wall-creation vector errors have been resolved.
4. Review remaining plan warnings, including the invalid D2 wall reference and wall endpoint connectivity warnings.
5. Open `out.glb` in Blender or a glTF viewer, inspect the floors, walls and openings, and save a screenshot.
6. Replace the Part 1 accuracy and token-usage placeholders with actual measured results.

**Note:** The initial warnings described above are from an earlier build. The final warning list and visual correctness must be confirmed by running the updated script against the supplied `plan.json`. The report does not claim that the updated model has passed that final verification yet.
"""

output_path = Path("/mnt/data/REPORT.md")
pypandoc.convert_text(
    report,
    "md",
    format="md",
    outputfile=str(output_path),
    extra_args=["--standalone"]
)

print(f"Created: {output_path}")
print(f"Size: {output_path.stat().st_size} bytes")
from pathlib import Path
import pypandoc

report = r"""# Technical Assignment Report

## Part 1 – Property Advert Extraction

### Approach

I used the required **Qwen3 1.7B Q4_K_M GGUF model** locally through **llama.cpp**. I did not use a hosted language-model API. A Python script loads the property adverts, sends each advert to the local model with instructions to extract the required fields, and saves the model's response as structured JSON.

I used the assignment examples to guide the output format. The intention was to extract information such as bedrooms, bathrooms, floor area, furnishing, view, rent and other property details. I also used JSON parsing and basic checks so that the output could be saved in a consistent format.

I prepared manual labels for 10 adverts to use as the evaluation reference. The evaluation should compare each extracted field with the corresponding manual label, rather than judging only whether the complete JSON object looks correct.

### Accuracy and token usage

The actual evaluation figures were not available when this report was prepared, so I have not estimated or invented them.

| Measurement | Result |
|---|---:|
| Number of manually labelled adverts | 10 |
| Field-level accuracy on the 10 adverts | `null` – insert measured result |
| Average input tokens per advert | `null` – insert measured result |
| Average output tokens per advert | `null` – insert measured result |

These values should be filled from the evaluation and token-usage output produced by the program. If token usage is recorded separately for each advert, the report can include the average and, if useful, the range.

### What went wrong and what I would improve

During development, I encountered a compatibility issue because the installed Python `llama.cpp` package did not accept the `chat_template_kwargs` argument used in an earlier version of the code. I identified this from the error message and adjusted the model call to match the installed package interface.

A small local model can also misunderstand short, incomplete or ambiguous adverts. For example, it may confuse a property's total area with another measurement, or fail to distinguish information that is not stated from information that is genuinely false. Output formatting can also be inconsistent.

I would improve this by making the extraction instructions more precise, validating every field and unit, and representing information that is not stated as `null` instead of guessing. I would also review the incorrect fields in the 10 labelled examples and use those errors to improve the prompt. A larger evaluation set would give a more reliable measure of performance.

## Part 2 – Floor Plan to 3D Model

### Approach

I used a Python script (`build.py`) running inside **Blender 5.3**. The script reads `plan.json` and creates a 3D model using the supplied coordinates and dimensions. It creates room floors, wall objects, and openings for doors, windows and fixed glazing. Room colours are applied as materials, and the completed scene is exported as `out.glb`.

The script keeps the plan coordinates in metres, uses the X and Y coordinates from the plan, and places the floor surface at Z = 0. It also writes detected plan or build problems to `warnings.json` so that problems can be reported without silently changing the source plan.

### How I made the openings

For each valid door, window or fixed-glazing entry, the script finds the referenced wall and calculates the opening's centre from the wall's start point and the supplied offset. It creates the wall as a 3D box, then creates a temporary box-shaped cutter at the opening's position. A Blender Boolean **Difference** operation subtracts the cutter from the wall, creating an actual hole through the wall rather than drawing a door or window on its surface.

The cutter uses the opening's width and height, and is made deeper than the wall thickness so that it passes completely through the wall. For windows and fixed glazing, the script adds frame pieces and a glass panel. For doors, it adds a door panel and simple handles inside the opening.

The plan includes a centimetre-based window measurement. The script converts centimetres to metres before placing the opening, so the measurements use the same units as the rest of the plan.

### Plan problems found and how I handled them

- **Door D2 refers to wall W99, which does not exist in the supplied wall list.** The script cannot safely place this opening, so it skips D2 and records a warning in `warnings.json`. It does not invent a replacement wall.
- **Window WIN4 uses centimetre fields instead of metre fields.** The script converts `from_start_cm`, `width_cm`, `height_cm` and `sill_cm` to metres before validating and creating the opening.
- **There is a wall-endpoint mismatch around W2.** W2 ends at Y = 6.6, while the adjacent room boundary reaches Y = 7.0. The coordinates are preserved rather than silently moved. The validation checks wall endpoint connectivity and can report an endpoint that is not connected within its tolerance. This should be reviewed against the original plan.
- **Fixed glazing G1 is supplied separately from ordinary windows.** I handle it as a window-like opening, so it is cut through the wall and receives glazing details.
- **Invalid opening dimensions, missing wall references and overlapping openings are checked.** Invalid or conflicting openings are skipped and reported instead of being used to create unreliable geometry.

### What I would improve

The current model is a basic architectural representation, not a complete construction model. I would improve the handling of wall corners and junctions, support more complex room polygons, and make Boolean operations more robust for difficult geometry. I would also use a physically transparent glass material, improve door details, and add automated checks to confirm that every opening is correctly positioned and fully cut through its wall.

Finally, I would inspect the exported GLB in Blender or a glTF viewer and compare it with the original plan. A successful export alone does not prove that every wall, floor and opening is visually correct.

---

**Note:** The accuracy and token-usage values above are deliberately marked `null` because measured results were not available when this report was written. Replace them with the actual values from your evaluation before submitting.
"""

output_path = Path("/mnt/data/REPORT.md")
pypandoc.convert_text(report, "md", format="md", outputfile=str(output_path), extra_args=["--standalone"])
print(f"Created: {output_path}")
print(f"Size: {output_path.stat().st_size} bytes")

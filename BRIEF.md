# Twist Digital: AI Engineer Intern take-home assignment

**Your pack code:** PC7E
**Deadline:** Sunday 22 November 2026, 11:59 PM (Sri Lanka time)
**Questions:** the email this assignment came from

Thank you for applying. This assignment has **two small parts**. Each should take about **6 hours**. They match two everyday jobs in our work:

1. turning messy text into clean, structured data with AI
2. turning structured data into a 3D model with Blender

Your files are different from every other candidate's, so please do the work yourself. It's fine if you don't finish everything. Hand in what you have and tell us what you would do next.

---

## Before you start

- **`AI_LOG.md`:** if you used any AI tools, list them and say what you used each one for. Also describe one time the AI was wrong and how you noticed. If you used none, say so in `AI_LOG.md`.
- **You don't need to pay for anything.**
  - For Part 1, use [llama.cpp](https://github.com/ggml-org/llama.cpp) to run the **Qwen3 1.7B** model on your own laptop, with the file `Qwen3-1.7B-Q4_K_M.gguf` from [Hugging Face](https://huggingface.co/unsloth/Qwen3-1.7B-GGUF). That's about 1.2 GB to download in total. Everyone uses this same setup, so please don't use another model or tool. If your laptop can't run it, email us.
  - For Part 2, [Blender](https://www.blender.org/download/) is free.
- **Don't share your files or your solution** with anyone.

---

## Part 1: Room spec extractor (AI)

### What you get

- `part1/listings.json`: 40 short property and hotel adverts, written the messy way people post them online.
- `part1/examples.json`: 5 example adverts with the correct answers.

### What to do

Write a Python program that uses an LLM to turn each advert into this format:

```json
{"id": "L01", "listing_type": "apartment", "bedrooms": 2, "bathrooms": 1,
 "floor_area_m2": 88.3, "furnished": "yes", "view": "sea"}
```

In our work, new adverts come in every day. Think of your program as the first version of a tool that will read them all.

### Rules

1. `listing_type` is `room` (a single room or a hotel room), `apartment` or `house`.
2. A room or hotel room always has `bedrooms: 1`.
3. `floor_area_m2` is the floor area in square metres, rounded to 1 decimal place.
   - 1 sq ft = 0.092903 m².
   - "12 x 14 ft" means a room 12 ft by 14 ft.
4. If a size is given as a range, use the middle value.
5. Land size (perches, acres) is **not** floor area.
6. If the title and the text disagree, trust the text.
7. `furnished` is `yes`, `partly` or `no`.
8. `view` is `sea`, `lake`, `garden`, `city` or `mountain`.
9. If something isn't mentioned, use `null`. **Don't guess.**

### Also do

- **Check your own accuracy.** Before you look at your program's output, pick 10 adverts and write the correct answers yourself in `my_labels.json` (same format). Then measure how many fields your program got right on those 10.
- **Track tokens.** Running the model on your laptop is free, but in our work AI steps like this run on paid services, where every token is billed. Count the input and output tokens your run used, and give the tokens per advert in `REPORT.md`.

### Hand in (in `part1/`)

- your code
- `results.json`: all 40 answers in one list
- `my_labels.json`: your 10 hand-written answers

---

## Part 2: Plan-to-Blender builder (3D)

### What you get

- `part2/plan.json`: a floor plan of a small flat. Measurements are in metres.
  - `rooms` lists each room with its corner points and type.
  - `walls` lists each wall as a line from `start` to `end`. The line is the centre of the wall.
  - `doors` and `windows` list each opening.
    - `wall` is the wall it sits in.
    - `offset` is the distance from that wall's `start` point to the near edge of the opening.
    - `width` and `height` are its size. A window also has `sill`, its height above the floor.

### What to do

Write a Python script, `build.py`, so that this one command builds the flat in 3D and saves it as `out.glb`:

```
blender --background --python build.py -- plan.json out.glb
```

In our work, every floor plan is different. Think of `build.py` as the first version of a tool that will build many flats from plans like this one.

### Rules

1. **Walls:** `wall_height` high and `wall_thickness` thick (both are in the plan). The wall line runs through the middle of the wall.
2. **Openings:** each door and window is a hole cut through its wall at the right place and height.
3. **Floors:** one floor per room, covering the room. Give it a material whose **Base Color** is the RGB value for its room type in `room_colours`.
4. **Names:** walls `Wall_<wall id>` (for example `Wall_W3`), floors `Floor_<room id>` (for example `Floor_R2`).
5. **Position:** use the plan coordinates as they are. Plan x → Blender X, plan y → Blender Y, floor at Z = 0, 1 unit = 1 metre. Keep the exporter's default "+Y up" setting and don't use Draco compression.
6. **Problems:** check the plan before building. If something in it doesn't make sense, use your own judgment to deal with it, and keep building the rest. Your script must not crash. It also writes every problem it finds to `warnings.json`, in the same folder as `out.glb`, as a list like this: `[{"id": "<item id>", "problem": "<what is wrong>"}]`.

### Also do

Open your `out.glb` in a viewer (for example [gltf-viewer.donmccurdy.com](https://gltf-viewer.donmccurdy.com) or Blender itself). Check that it looks right, then save a screenshot.

### Hand in (in `part2/`)

- `build.py`
- `out.glb`
- `warnings.json` (written by the script)
- `screenshot.png`

---

## Going further (nice to have)

**Once the basics work**, improving on what we asked for, in either part, adds real value. Use your own judgment, and tell us in `REPORT.md` what you added and why.

---

## How to hand in

1. Put everything in **one private GitHub repository**. Please don't make it public. Add **morahela.s@gmail.com** as a collaborator (in the repository: **Settings → Collaborators → Add people**). Use this layout:

   ```
   part1/   code, results.json, my_labels.json
   part2/   build.py, out.glb, warnings.json, screenshot.png
   REPORT.md
   AI_LOG.md
   ```

2. Copy `check_my_files.py` into the repository and run `python check_my_files.py`. It checks that your files are in the right place and format, not whether your answers are right.
3. **Email the repository link** to the email this assignment came from before the deadline, with the subject **AI Engineer Intern (3D) assignment - PC7E**.

### What to write in `REPORT.md` (1–2 pages, simple and honest)

- **Part 1:**
  - your approach
  - your accuracy on your 10 labelled adverts
  - your tokens per advert
  - what went wrong or what you'd improve
- **Part 2:**
  - your approach
  - how you made the openings
  - which plan problems you found, and what you did about each one
  - what you'd improve

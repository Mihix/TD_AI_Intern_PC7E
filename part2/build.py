
import bpy
import json
import sys
import os
import math
from mathutils import Vector

# ============================================================
# 1. SETTINGS
# ============================================================

warnings = []
EPSILON = 1e-6
TOLERANCE = 0.02


def add_warning(item_id, problem):
    warnings.append({
        "id": str(item_id),
        "problem": str(problem)
    })
    print(f"WARNING [{item_id}]: {problem}")


def save_warnings(output_file):
    folder = os.path.dirname(output_file) or "."
    os.makedirs(folder, exist_ok=True)

    warning_file = os.path.join(folder, "warnings.json")

    with open(warning_file, "w", encoding="utf-8") as f:
        json.dump(warnings, f, indent=4)

    print("Warnings saved:", warning_file)


# ============================================================
# 2. COMMAND LINE
# ============================================================

def get_arguments():
    args = sys.argv

    if "--" not in args:
        raise ValueError("Missing -- before filenames")

    args = args[args.index("--") + 1:]

    if len(args) != 2:
        raise ValueError(
            "Usage: blender --background --python build.py "
            "-- plan.json out.glb"
        )

    return os.path.abspath(args[0]), os.path.abspath(args[1])


def load_plan(filename):
    if not os.path.isfile(filename):
        raise FileNotFoundError(f"Plan not found: {filename}")

    with open(filename, "r", encoding="utf-8") as f:
        plan = json.load(f)

    if not isinstance(plan, dict):
        raise ValueError("Plan must be a JSON object")

    return plan


# ============================================================
# 3. SAFE CONVERSION
# ============================================================

def number(value, default=None):
    try:
        result = float(value)
        return result if math.isfinite(result) else default
    except (TypeError, ValueError, OverflowError):
        return default


def valid_point(point):
    if not isinstance(point, (list, tuple)) or len(point) != 2:
        return None

    x = number(point[0])
    y = number(point[1])

    if x is None or y is None:
        return None

    return (x, y)


def vec3(point):
    """Convert plan XY coordinates into Blender XYZ coordinates."""
    return Vector((float(point[0]), float(point[1]), 0.0))


def opening_measurements(opening):
    if "from_start_cm" in opening:
        value = number(opening.get("from_start_cm"))
        offset = value / 100 if value is not None else None
    else:
        offset = number(opening.get("offset", 0))

    if "width_cm" in opening:
        value = number(opening.get("width_cm"))
        width = value / 100 if value is not None else None
    else:
        width = number(opening.get("width"))

    if "height_cm" in opening:
        value = number(opening.get("height_cm"))
        height = value / 100 if value is not None else None
    else:
        height = number(opening.get("height"))

    if "sill_cm" in opening:
        value = number(opening.get("sill_cm"))
        sill = value / 100 if value is not None else None
    else:
        sill = number(opening.get("sill", 0))

    if None in (offset, width, height, sill):
        return None

    return offset, width, height, sill


# ============================================================
# 4. GEOMETRY VALIDATION
# ============================================================

def point_on_wall(point, wall, tolerance=TOLERANCE):
    a = vec3(wall["start"])
    b = vec3(wall["end"])
    p = vec3(point)

    segment = b - a
    length_squared = segment.length_squared

    if length_squared <= EPSILON:
        return False

    t = (p - a).dot(segment) / length_squared

    if t < -EPSILON or t > 1 + EPSILON:
        return False

    closest = a + max(0, min(1, t)) * segment

    return (p - closest).length <= tolerance


def polygons_intersect(points):

    def orientation(a, b, c):
        return (
            (b[0] - a[0]) * (c[1] - a[1])
            - (b[1] - a[1]) * (c[0] - a[0])
        )

    def on_segment(a, b, p):
        return (
            min(a[0], b[0]) - EPSILON <= p[0]
            <= max(a[0], b[0]) + EPSILON
            and
            min(a[1], b[1]) - EPSILON <= p[1]
            <= max(a[1], b[1]) + EPSILON
        )

    def intersects(a, b, c, d):
        o1 = orientation(a, b, c)
        o2 = orientation(a, b, d)
        o3 = orientation(c, d, a)
        o4 = orientation(c, d, b)

        if (
            ((o1 > EPSILON and o2 < -EPSILON) or
             (o1 < -EPSILON and o2 > EPSILON))
            and
            ((o3 > EPSILON and o4 < -EPSILON) or
             (o3 < -EPSILON and o4 > EPSILON))
        ):
            return True

        if abs(o1) <= EPSILON and on_segment(a, b, c):
            return True
        if abs(o2) <= EPSILON and on_segment(a, b, d):
            return True
        if abs(o3) <= EPSILON and on_segment(c, d, a):
            return True
        if abs(o4) <= EPSILON and on_segment(c, d, b):
            return True

        return False

    count = len(points)

    for i in range(count):
        a = points[i]
        b = points[(i + 1) % count]

        for j in range(i + 1, count):
            if j == (i + 1) % count:
                continue
            if i == (j + 1) % count:
                continue

            c = points[j]
            d = points[(j + 1) % count]

            if intersects(a, b, c, d):
                return True

    return False


# ============================================================
# 5. VALIDATE FLOOR PLAN
# ============================================================

def validate_plan(plan):
    print("\nValidating floor plan...")

    wall_height = number(plan.get("wall_height"))
    wall_thickness = number(plan.get("wall_thickness"))

    if wall_height is None or wall_height <= 0:
        add_warning("PLAN", "Invalid wall_height")

    if wall_thickness is None or wall_thickness <= 0:
        add_warning("PLAN", "Invalid wall_thickness")

    for key in ("rooms", "walls", "doors", "windows", "fixed_glazing"):
        if not isinstance(plan.get(key, []), list):
            add_warning("PLAN", f"{key} must be a list")
            plan[key] = []

    if not isinstance(plan.get("room_colours", {}), dict):
        add_warning("PLAN", "room_colours must be an object")
        plan["room_colours"] = {}

    # --------------------------------------------------------
    # Rooms
    # --------------------------------------------------------

    room_ids = set()

    for room in plan["rooms"]:
        if not isinstance(room, dict):
            add_warning("ROOM", "Room entry is not an object")
            continue

        room_id = str(room.get("id", "UNKNOWN"))

        if room_id in room_ids:
            add_warning(room_id, "Duplicate room ID")
        room_ids.add(room_id)

        corners = room.get("corners", [])

        if not isinstance(corners, list) or len(corners) < 3:
            add_warning(room_id, "Room needs at least 3 corners")
            continue

        points = [valid_point(p) for p in corners]

        if any(p is None for p in points):
            add_warning(room_id, "Invalid room coordinates")
            continue

        area = abs(sum(
            points[i][0] * points[(i + 1) % len(points)][1]
            - points[(i + 1) % len(points)][0] * points[i][1]
            for i in range(len(points))
        )) / 2

        if area <= EPSILON:
            add_warning(room_id, "Room has zero area")

        if polygons_intersect(points):
            add_warning(room_id, "Room boundary has self-intersecting edges")

        if room.get("type") not in plan["room_colours"]:
            add_warning(
                room_id,
                f"No colour defined for room type: {room.get('type')}"
            )

    # --------------------------------------------------------
    # Walls
    # --------------------------------------------------------

    wall_lookup = {}
    wall_ids = set()

    for wall in plan["walls"]:
        if not isinstance(wall, dict):
            add_warning("WALL", "Wall entry is not an object")
            continue

        wall_id = str(wall.get("id", "UNKNOWN"))

        if wall_id in wall_ids:
            add_warning(wall_id, "Duplicate wall ID")
            continue

        wall_ids.add(wall_id)

        start = valid_point(wall.get("start"))
        end = valid_point(wall.get("end"))

        if start is None or end is None:
            add_warning(wall_id, "Invalid wall coordinates")
            continue

        length = math.dist(start, end)

        if length <= EPSILON:
            add_warning(wall_id, "Wall has zero length")
            continue

        wall_lookup[wall_id] = {
            "id": wall_id,
            "start": start,
            "end": end,
            "length": length
        }

    # Connectivity checks
    wall_values = list(wall_lookup.values())

    for wall in wall_values:
        for endpoint_name in ("start", "end"):
            point = wall[endpoint_name]

            connected = any(
                other["id"] != wall["id"]
                and point_on_wall(point, other)
                for other in wall_values
            )

            if not connected:
                add_warning(
                    wall["id"],
                    f"{endpoint_name} endpoint is not connected "
                    "to another wall"
                )

    # --------------------------------------------------------
    # Doors, windows and glazing
    # --------------------------------------------------------

    valid_openings = {wall_id: [] for wall_id in wall_lookup}
    opening_ids = set()

    for group_name in ("doors", "windows", "fixed_glazing"):

        for opening in plan[group_name]:

            if not isinstance(opening, dict):
                add_warning(group_name.upper(), "Invalid opening entry")
                continue

            opening_id = str(opening.get("id", "UNKNOWN"))

            if opening_id in opening_ids:
                add_warning(opening_id, "Duplicate opening ID")

            opening_ids.add(opening_id)

            wall_id = str(opening.get("wall", ""))

            if wall_id not in wall_lookup:
                add_warning(
                    opening_id,
                    f"References nonexistent or invalid wall: {wall_id}"
                )
                continue

            measurements = opening_measurements(opening)

            if measurements is None:
                add_warning(opening_id, "Invalid opening measurements")
                continue

            offset, width, height, sill = measurements
            wall = wall_lookup[wall_id]

            if offset < 0 or width <= 0 or height <= 0 or sill < 0:
                add_warning(opening_id, "Invalid opening dimensions")
                continue

            if offset + width > wall["length"] + EPSILON:
                add_warning(opening_id, "Opening extends beyond wall length")
                continue

            if wall_height is None or sill + height > wall_height + EPSILON:
                add_warning(opening_id, "Opening exceeds wall height")
                continue

            valid_openings[wall_id].append({
                "id": opening_id,
                "kind": group_name,
                "offset": offset,
                "width": width,
                "height": height,
                "sill": sill
            })

    # --------------------------------------------------------
    # Overlapping openings
    # --------------------------------------------------------

    for wall_id, openings in valid_openings.items():

        accepted = []

        for current in sorted(openings, key=lambda x: x["offset"]):

            conflict = None

            for previous in accepted:

                horizontal_overlap = (
                    current["offset"] <
                    previous["offset"] + previous["width"] - EPSILON
                    and
                    previous["offset"] <
                    current["offset"] + current["width"] - EPSILON
                )

                vertical_overlap = (
                    current["sill"] <
                    previous["sill"] + previous["height"] - EPSILON
                    and
                    previous["sill"] <
                    current["sill"] + current["height"] - EPSILON
                )

                if horizontal_overlap and vertical_overlap:
                    conflict = previous
                    break

            if conflict:
                add_warning(
                    current["id"],
                    f"Overlaps opening {conflict['id']} "
                    f"on wall {wall_id}; skipped"
                )
            else:
                accepted.append(current)

        valid_openings[wall_id] = accepted

    print("Validation completed.")
    print("Problems found:", len(warnings))

    return wall_lookup, valid_openings


# ============================================================
# 6. SCENE AND MATERIALS
# ============================================================

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def make_material(name, colour, roughness=0.7, metallic=0.0):

    material = bpy.data.materials.get(name)

    if material is None:
        material = bpy.data.materials.new(name=name)

    rgba = (
        float(colour[0]),
        float(colour[1]),
        float(colour[2]),
        1.0
    )

    material.diffuse_color = rgba
    material.use_nodes = True

    principled = material.node_tree.nodes.get("Principled BSDF")

    if principled:
        principled.inputs["Base Color"].default_value = rgba
        principled.inputs["Roughness"].default_value = roughness
        principled.inputs["Metallic"].default_value = metallic

    return material


def create_detail_box(name, center, dimensions, angle, material):

    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=center
    )

    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    obj.rotation_euler.z = angle

    if material:
        obj.data.materials.append(material)

    return obj


# ============================================================
# 7. OPENING FRAMES AND DETAILS
# ============================================================

def add_opening_frames(wall, openings, wall_thickness):

    # IMPORTANT: All geometry vectors are 3D.
    start = vec3(wall["start"])
    end = vec3(wall["end"])

    direction = end - start
    length = direction.length

    if length <= EPSILON:
        return

    angle = math.atan2(direction.y, direction.x)

    normal = Vector((
        -math.sin(angle),
        math.cos(angle),
        0.0
    ))

    local_x = Vector((
        math.cos(angle),
        math.sin(angle),
        0.0
    ))

    frame_material = make_material(
        "Opening_Frame_Material",
        (0.25, 0.16, 0.09),
        0.45
    )

    door_material = make_material(
        "Door_Wood_Material",
        (0.38, 0.22, 0.12),
        0.55
    )

    glass_material = make_material(
        "Window_Glass_Material",
        (0.30, 0.58, 0.75),
        0.2,
        0.1
    )

    handle_material = make_material(
        "Door_Handle_Material",
        (0.65, 0.55, 0.30),
        0.25,
        0.8
    )

    frame_width = 0.055
    frame_depth = 0.045

    for opening in openings:

        opening_id = opening["id"]
        kind = opening["kind"]

        center = start + direction.normalized() * (
            opening["offset"] + opening["width"] / 2
        )

        width = opening["width"]
        height = opening["height"]
        sill = opening["sill"]
        center_z = sill + height / 2

        # Frames on both wall faces
        for side in (-1, 1):

            face_center = center + normal * (
                side * (wall_thickness / 2 + frame_depth / 2)
            )

            # Left frame
            left_center = (
                face_center
                - local_x * (width / 2 - frame_width / 2)
                + Vector((0, 0, center_z))
            )

            create_detail_box(
                f"Frame_{opening_id}_Left_{side}",
                left_center,
                (frame_width, frame_depth, height),
                angle,
                frame_material
            )

            # Right frame
            right_center = (
                face_center
                + local_x * (width / 2 - frame_width / 2)
                + Vector((0, 0, center_z))
            )

            create_detail_box(
                f"Frame_{opening_id}_Right_{side}",
                right_center,
                (frame_width, frame_depth, height),
                angle,
                frame_material
            )

            # Top frame
            top_center = face_center + Vector((
                0,
                0,
                sill + height - frame_width / 2
            ))

            create_detail_box(
                f"Frame_{opening_id}_Top_{side}",
                top_center,
                (width, frame_depth, frame_width),
                angle,
                frame_material
            )

            # Bottom frame for windows
            if kind != "doors":

                bottom_center = face_center + Vector((
                    0,
                    0,
                    sill + frame_width / 2
                ))

                create_detail_box(
                    f"Frame_{opening_id}_Bottom_{side}",
                    bottom_center,
                    (width, frame_depth, frame_width),
                    angle,
                    frame_material
                )

        # Door panel
        if kind == "doors":

            panel_width = width - 0.04
            panel_height = height - 0.04

            if panel_width > 0.05 and panel_height > 0.05:

                create_detail_box(
                    f"DoorPanel_{opening_id}",
                    (center.x, center.y, center_z),
                    (panel_width, 0.035, panel_height),
                    angle,
                    door_material
                )

                handle_position = center + local_x * (
                    width / 2 - 0.12
                )

                for side in (-1, 1):

                    handle_center = (
                        handle_position
                        + normal * side * 0.04
                        + Vector((
                            0,
                            0,
                            min(1.0, height * 0.55)
                        ))
                    )

                    create_detail_box(
                        f"DoorHandle_{opening_id}_{side}",
                        handle_center,
                        (0.025, 0.025, 0.08),
                        angle,
                        handle_material
                    )

        # Window glass
        else:

            glass_width = width - 2 * frame_width
            glass_height = height - 2 * frame_width

            if glass_width > 0.03 and glass_height > 0.03:

                create_detail_box(
                    f"Glass_{opening_id}",
                    (center.x, center.y, center_z),
                    (glass_width, 0.018, glass_height),
                    angle,
                    glass_material
                )


# ============================================================
# 8. CREATE WALLS AND BOOLEAN OPENINGS
# ============================================================

def create_wall(wall, openings, wall_height, wall_thickness):

    wall_id = wall["id"]

    # IMPORTANT: Convert XY plan coordinates to XYZ.
    start = vec3(wall["start"])
    end = vec3(wall["end"])

    direction = end - start
    length = direction.length

    if length <= EPSILON:
        raise ValueError("Wall has zero length")

    angle = math.atan2(direction.y, direction.x)
    midpoint = (start + end) / 2

    # Create wall body
    bpy.ops.mesh.primitive_cube_add(
        size=1,
        location=(
            midpoint.x,
            midpoint.y,
            wall_height / 2
        )
    )

    wall_obj = bpy.context.object
    wall_obj.name = f"Wall_{wall_id}"

    wall_obj.dimensions = (
        length,
        wall_thickness,
        wall_height
    )

    bpy.ops.object.transform_apply(
        location=False,
        rotation=False,
        scale=True
    )

    wall_obj.rotation_euler.z = angle

    # Cut doors and windows
    for opening in openings:

        cutter_location = start + direction.normalized() * (
            opening["offset"] + opening["width"] / 2
        )

        cutter_z = opening["sill"] + opening["height"] / 2

        bpy.ops.mesh.primitive_cube_add(
            size=1,
            location=(
                cutter_location.x,
                cutter_location.y,
                cutter_z
            )
        )

        cutter = bpy.context.object
        cutter.name = f"TemporaryCut_{opening['id']}"

        cutter.dimensions = (
            opening["width"],
            wall_thickness * 4,
            opening["height"]
        )

        bpy.ops.object.transform_apply(
            location=False,
            rotation=False,
            scale=True
        )

        cutter.rotation_euler.z = angle

        # Boolean modifier
        bpy.context.view_layer.objects.active = wall_obj

        wall_obj.select_set(True)
        cutter.select_set(False)

        modifier = wall_obj.modifiers.new(
            name=f"Boolean_{opening['id']}",
            type="BOOLEAN"
        )

        modifier.operation = "DIFFERENCE"
        modifier.solver = "EXACT"
        modifier.object = cutter

        try:
            bpy.ops.object.modifier_apply(
                modifier=modifier.name
            )

        except Exception as error:

            add_warning(
                opening["id"],
                f"Boolean cut failed on {wall_id}: {error}"
            )

            if modifier.name in wall_obj.modifiers:
                wall_obj.modifiers.remove(modifier)

        finally:
            bpy.data.objects.remove(
                cutter,
                do_unlink=True
            )

    # Wall material
    wall_material = make_material(
        f"Wall_Material_{wall_id}",
        (0.78, 0.75, 0.69),
        0.85
    )

    wall_obj.data.materials.append(wall_material)
    wall_obj.name = f"Wall_{wall_id}"

    # Add frames after cutting
    if openings:
        try:
            add_opening_frames(
                wall,
                openings,
                wall_thickness
            )
        except Exception as error:
            add_warning(
                wall_id,
                f"Opening detail creation failed: {error}"
            )

    return wall_obj


# ============================================================
# 9. CREATE ROOM FLOORS
# ============================================================

def create_floor(room, room_colours):

    room_id = str(room.get("id", "UNKNOWN"))
    corners = room.get("corners", [])

    if not isinstance(corners, list):
        add_warning(room_id, "Invalid floor corners")
        return

    points = [valid_point(p) for p in corners]

    if len(points) < 3 or any(p is None for p in points):
        add_warning(room_id, "Floor skipped: invalid corners")
        return

    area = abs(sum(
        points[i][0] * points[(i + 1) % len(points)][1]
        - points[(i + 1) % len(points)][0] * points[i][1]
        for i in range(len(points))
    )) / 2

    if area <= EPSILON:
        add_warning(room_id, "Floor skipped: zero area")
        return

    if polygons_intersect(points):
        add_warning(room_id, "Floor skipped: self-intersecting polygon")
        return

    room_type = room.get("type")
    colour = room_colours.get(room_type)

    if (
        not isinstance(colour, (list, tuple))
        or len(colour) < 3
        or any(number(c) is None for c in colour[:3])
        or any(
            not 0 <= float(c) <= 1
            for c in colour[:3]
        )
    ):
        add_warning(room_id, "Floor skipped: invalid or missing room colour")
        return

    vertices = [
        (x, y, 0.0)
        for x, y in points
    ]

    faces = [tuple(range(len(vertices)))]

    mesh = bpy.data.meshes.new(f"FloorMesh_{room_id}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()

    floor = bpy.data.objects.new(
        f"Floor_{room_id}",
        mesh
    )

    bpy.context.collection.objects.link(floor)

    material = make_material(
        f"Floor_Material_{room_type}",
        colour,
        0.8
    )

    floor.data.materials.append(material)

    # Floor surface stays at Z=0.
    solidify = floor.modifiers.new(
        name="Floor_Thickness",
        type="SOLIDIFY"
    )

    solidify.thickness = 0.05
    solidify.offset = -1

    floor.name = f"Floor_{room_id}"


# ============================================================
# 10. BUILD COMPLETE FLAT
# ============================================================

def build_flat(plan, wall_lookup, valid_openings):

    wall_height = number(plan.get("wall_height"))
    wall_thickness = number(plan.get("wall_thickness"))

    if wall_height is None or wall_height <= 0:
        raise ValueError("Invalid wall_height")

    if wall_thickness is None or wall_thickness <= 0:
        raise ValueError("Invalid wall_thickness")

    clear_scene()

    # Floors
    print("\nCreating room floors...")

    for room in plan.get("rooms", []):

        if not isinstance(room, dict):
            continue

        try:
            create_floor(
                room,
                plan.get("room_colours", {})
            )

        except Exception as error:
            add_warning(
                room.get("id", "ROOM"),
                f"Floor creation failed: {error}"
            )

    # Walls
    print("\nCreating walls...")

    for wall_id, wall in wall_lookup.items():

        try:
            create_wall(
                wall,
                valid_openings.get(wall_id, []),
                wall_height,
                wall_thickness
            )

            print(f"Created Wall_{wall_id}")

        except Exception as error:

            add_warning(
                wall_id,
                f"Wall creation failed: {error}"
            )

    print("\n3D building completed.")


# ============================================================
# 11. EXPORT GLB
# ============================================================

def export_glb(output_file):

    folder = os.path.dirname(output_file)

    if folder:
        os.makedirs(folder, exist_ok=True)

    # Default exporter axis settings (+Y up).
    # Draco compression is not enabled.
    bpy.ops.export_scene.gltf(
        filepath=output_file,
        export_format="GLB"
    )

    if not os.path.isfile(output_file):
        raise RuntimeError("GLB file was not created")

    file_size = os.path.getsize(output_file)

    if file_size <= 0:
        raise RuntimeError("GLB file is empty")

    print("\nGLB exported successfully:", output_file)
    print("File size:", file_size, "bytes")


# ============================================================
# 12. MAIN
# ============================================================

def main():

    output_file = None

    try:

        input_file, output_file = get_arguments()

        print("\n================================")
        print("PLAN TO BLENDER BUILDER")
        print("================================")

        print("\nLoading:", input_file)

        plan = load_plan(input_file)

        wall_lookup, valid_openings = validate_plan(plan)

        build_flat(
            plan,
            wall_lookup,
            valid_openings
        )

        export_glb(output_file)

    except Exception as error:

        add_warning(
            "BUILD",
            f"Build process error: {error}"
        )

        print("\nBUILD ERROR:", error)

    finally:

        if output_file:

            try:
                save_warnings(output_file)

            except Exception as error:
                print("Warning save failed:", error)

    print("\n================================")
    print("BUILD PROCESS FINISHED")
    print("================================")


if __name__ == "__main__":
    main()

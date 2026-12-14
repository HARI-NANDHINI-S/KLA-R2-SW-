import json
import math


def hex_intersects_rect(cx, cy, R, rect):
    """Checks if a flat-topped hexagon centered at (cx, cy) with radius R
    strictly overlaps the interior of rectangle [x, y, w, h].
    """
    rx, ry, rw, rh = rect
    if rw <= 0 or rh <= 0:
        return False

    eps = 1e-9
    x_min, x_max = rx + eps, rx + rw - eps
    y_min, y_max = ry + eps, ry + rh - eps

    if x_min > x_max or y_min > y_max:
        return False

    half_h = (math.sqrt(3) * R) / 2.0
    if (
        cx + R <= x_min
        or cx - R >= x_max
        or cy + half_h <= y_min
        or cy - half_h >= y_max
    ):
        return False

    if x_min <= cx <= x_max and y_min <= cy <= y_max:
        return True

    # 3. Check if any rectangle corner lies inside the hexagon
    corners = [(x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max)]
    for px, py in corners:
        dx = abs(px - cx)
        dy = abs(py - cy)
        if dx <= R and dy <= half_h and (half_h * dx + (R / 2.0) * dy) <= R * half_h:
            return True

    for i in range(6):
        angle = math.pi / 3.0 * i
        vx = cx + R * math.cos(angle)
        vy = cy + R * math.sin(angle)
        if x_min <= vx <= x_max and y_min <= vy <= y_max:
            return True

  
    if (y_min <= cy + half_h <= y_max or y_min <= cy - half_h <= y_max) and not (
        cx + R / 2.0 < x_min or cx - R / 2.0 > x_max
    ):
        return True

    # Left/right vertices span [cy] at x = cx +/- R
    if (x_min <= cx + R <= x_max or x_min <= cx - R <= x_max) and (
        y_min <= cy <= y_max
    ):
        return True

    return False


def cover_rectangle_with_hexagons(rect, R):
    """Generates (col, row) integer grid indices on a global flat-topped hex grid
    anchored at (0, 0) that cover the given rectangle.
    """
    rx, ry, rw, rh = rect
    if rw <= 0 or rh <= 0:
        return set()

    dx = 1.5 * R
    dy = math.sqrt(3) * R

    # Determine integer column range overlapping [rx, rx + rw]
    col_start = math.floor((rx - R) / dx)
    col_end = math.ceil((rx + rw + R) / dx)

    grid_cells = set()

    for col in range(col_start, col_end + 1):
        cx = col * dx
        y_offset = 0.5 * dy if (col % 2 != 0) else 0.0

        # Determine integer row range overlapping [ry, ry + rh]
        row_start = math.floor((ry - (dy / 2.0) - y_offset) / dy)
        row_end = math.ceil((ry + rh + (dy / 2.0) - y_offset) / dy)

        for row in range(row_start, row_end + 1):
            cy = row * dy + y_offset
            if hex_intersects_rect(cx, cy, R, rect):
                grid_cells.add((col, row))

    return grid_cells


def parse_single_rect(val):
    """Converts a single rectangle representation into [x, y, w, h]."""
    if isinstance(val, list) and len(val) == 4:
        return [float(v) for v in val]
    if isinstance(val, dict):
        if all(k in val for k in ("x1", "y1", "x2", "y2")):
            x1, y1, x2, y2 = (
                float(val["x1"]),
                float(val["y1"]),
                float(val["x2"]),
                float(val["y2"]),
            )
            return [min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1)]
        return [
            float(val.get("x", val.get("left", 0))),
            float(val.get("y", val.get("top", val.get("bottom", 0)))),
            float(val.get("w", val.get("width", 0))),
            float(val.get("h", val.get("height", 0))),
        ]
    raise ValueError(f"Unsupported rectangle format: {val}")


def parse_item(item):
    """Safely extracts (list_of_rects, R) from the JSON item."""
    R = None
    for key in ("R", "r", "side", "side_length", "radius"):
        if key in item:
            R = float(item[key])
            break
    if R is None:
        raise KeyError(
            f"Could not find hexagon size key in: {list(item.keys())}"
        )

    rects = []
    if "care_areas" in item:
        for area in item["care_areas"]:
            rects.append(parse_single_rect(area))
    else:
        for key in ("rect", "rectangle", "box", "bounds"):
            if key in item:
                rects.append(parse_single_rect(item[key]))
                break

    if not rects:
        raise KeyError(
            f"Could not find rectangle coordinates in: {list(item.keys())}"
        )

    return rects, R


def process_item(item):
    rects, R = parse_item(item)
    unique_cells = set()

    # Deduplicate by integer (col, row) index so shared hexagons merge cleanly
    for rect in rects:
        unique_cells.update(cover_rectangle_with_hexagons(rect, R))

    dx = 1.5 * R
    dy = math.sqrt(3) * R

    centers = []
    for col, row in sorted(unique_cells):
        cx = col * dx
        cy = row * dy + (0.5 * dy if (col % 2 != 0) else 0.0)
        # Keep full 64-bit float precision (do NOT round to 6 decimals)
        centers.append([cx, cy])

    centers.sort()
    return centers


def main():
    input_filename = "Milestone1_input.json"
    output_filename = "output.json"

    try:
        with open(input_filename, "r") as infile:
            data = json.load(infile)
    except FileNotFoundError:
        print(f"Error: '{input_filename}' not found.")
        return
    except json.JSONDecodeError:
        print(f"Error: '{input_filename}' contains invalid JSON.")
        return

    try:
        if isinstance(data, list):
            output_data = [process_item(item) for item in data]
        elif isinstance(data, dict):
            if len(data) == 1 and isinstance(next(iter(data.values())), list):
                items = next(iter(data.values()))
                output_data = [process_item(item) for item in items]
            else:
                output_data = [process_item(data)]
        else:
            print("Error: Unexpected JSON format.")
            return

        total_count = sum(len(shot_list) for shot_list in output_data)

    except (KeyError, ValueError) as e:
        print(f"Schema Error: {e}")
        return

    with open(output_filename, "w") as outfile:
        json.dump(output_data, outfile, indent=4)

    print(
        f"Success! {total_count} total shot centers across {len(output_data)} layout(s) saved to '{output_filename}'."
    )


if __name__ == "__main__":
    main()

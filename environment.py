import tkinter as tk


class GridEnvironment:
    def __init__(self, rows=30, columns=30, cell_size=26):
        self.rows = rows
        self.columns = columns
        self.cell_size = cell_size

        self.terrain = [
            ["ground" for _ in range(columns)]
            for _ in range(rows)
        ]

        self.create_environment()

    def create_environment(self):
        building_areas = [
            (range(2, 8), range(3, 9)),
            (range(3, 9), range(20, 26)),
            (range(20, 26), range(2, 8)),
            (range(20, 26), range(21, 27)),
            (range(11, 15), range(3, 7)),
            (range(13, 17), range(23, 27)),
        ]

        for row_range, col_range in building_areas:
            for row in row_range:
                for col in col_range:
                    if self.in_bounds(row, col):
                        self.terrain[row][col] = "building"

        # Keep the main roads inside the grid, even on smaller test maps.
        road_row = min(14, self.rows - 1)
        road_col = min(15, self.columns - 1)

        for col in range(self.columns):
            self.terrain[road_row][col] = "road"

        for row in range(self.rows):
            self.terrain[row][road_col] = "road"

        restricted_areas = [
            (range(8, 12), range(24, 28)),
            (range(17, 20), range(10, 14)),
        ]

        for row_range, col_range in restricted_areas:
            for row in row_range:
                for col in col_range:
                    if self.in_bounds(row, col):
                        self.terrain[row][col] = "restricted"

        hazard_areas = [
            (range(24, 28), range(11, 16)),
            (range(8, 11), range(9, 13)),
        ]

        for row_range, col_range in hazard_areas:
            for row in row_range:
                for col in col_range:
                    if self.in_bounds(row, col):
                        self.terrain[row][col] = "hazard"

        # Anchor the safe zone near the upper-right corner at any map size.
        safe_start_col = max(0, self.columns - 4)
        safe_end_col = min(self.columns, safe_start_col + 3)

        for row in range(1, min(4, self.rows)):
            for col in range(safe_start_col, safe_end_col):
                self.terrain[row][col] = "safe"

    def in_bounds(self, row, col):
        return 0 <= row < self.rows and 0 <= col < self.columns

    def is_walkable(self, row, col):
        if not self.in_bounds(row, col):
            return False

        return self.terrain[row][col] not in ("building", "restricted")

    def can_move(self, current_position, target_position):
        current_row, current_col = current_position
        target_row, target_col = target_position

        if not self.is_walkable(current_row, current_col):
            return False

        if not self.is_walkable(target_row, target_col):
            return False

        distance = (
            abs(target_row - current_row)
            + abs(target_col - current_col)
        )

        return distance == 1

    def get_neighbours(self, row, col):
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        neighbours = []

        for row_change, col_change in directions:
            new_row = row + row_change
            new_col = col + col_change

            if self.is_walkable(new_row, new_col):
                neighbours.append((new_row, new_col))

        return neighbours

    def get_terrain(self, row, col):
        if not self.in_bounds(row, col):
            return None

        return self.terrain[row][col]

    def draw(self, canvas):
        colors = {
            "ground": "#D9E2D0",
            "road": "#777777",
            "building": "#455A64",
            "restricted": "#C65D5D",
            "hazard": "#E5A83B",
            "safe": "#77BFA3",
        }

        for row in range(self.rows):
            for col in range(self.columns):
                x1 = col * self.cell_size
                y1 = row * self.cell_size
                x2 = x1 + self.cell_size
                y2 = y1 + self.cell_size
                terrain_type = self.terrain[row][col]

                canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=colors[terrain_type],
                    outline="#AAB7B8"
                )


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Terminator 2 Simulation Environment")
    environment = GridEnvironment()
    canvas = tk.Canvas(
        root,
        width=environment.columns * environment.cell_size,
        height=environment.rows * environment.cell_size
    )
    canvas.pack(padx=10, pady=10)
    environment.draw(canvas)
    root.mainloop()

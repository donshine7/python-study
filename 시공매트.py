import matplotlib.pyplot as plt
import matplotlib.patches as patches

def solve_and_plot_corrected():
    # Parameters
    grid_size = 70
    
    # Dimensions (Based on user input)
    # Total Width: 1225 cm (Hallway 659 + Living 566)
    # Hallway Height: 112 cm
    # Living Room Height: 394 cm
    
    hallway_len = 659
    living_len = 566
    total_len = 1225
    
    hallway_height = 112
    living_height = 394
    
    # Define Coordinates (Origin 0,0 at Top-Left of Hallway/Wall)
    # Y goes DOWN (negative)
    # Polygon Shape:
    # 1. Top Edge: (0,0) -> (1225, 0)
    # 2. Right Edge: (1225, 0) -> (1225, -394)
    # 3. Bottom Edge (Living): (1225, -394) -> (659, -394)
    # 4. Inner Vertical: (659, -394) -> (659, -112)
    # 5. Bottom Edge (Hallway): (659, -112) -> (0, -112)
    # 6. Left Edge: (0, -112) -> (0, 0)
    
    # Intersection Logic
    def check_cell(x, y, size):
        # Cell is [x, x+size] x [y-size, y]
        cell_area = size * size
        
        # Determine intersection with the L-shape
        # We can simulate this by checking overlap with two rectangles:
        # Rect A (Hallway): [0, 659] x [-112, 0]
        # Rect B (Living):  [659, 1225] x [-394, 0]
        # Note: Top edge is continuous y=0.
        
        x_min, x_max = x, x + size
        y_max, y_min = y, y - size # y is top, y-size is bottom
        
        # Function to calc intersection area with a rect
        def intersect_rect(rx1, ry1, rx2, ry2): # ry1 is bottom, ry2 is top
            ix1 = max(x_min, rx1)
            iy1 = max(y_min, ry1)
            ix2 = min(x_max, rx2)
            iy2 = min(y_max, ry2)
            
            if ix1 < ix2 and iy1 < iy2:
                return (ix2 - ix1) * (iy2 - iy1)
            return 0
            
        area_a = intersect_rect(0, -hallway_height, hallway_len, 0)
        area_b = intersect_rect(hallway_len, -living_height, total_len, 0)
        
        total_overlap = area_a + area_b
        
        if total_overlap <= 0.1: return "Empty"
        elif total_overlap >= cell_area - 0.1: return "Full"
        else: return "Partial"

    # Grid Setup: Align to Top-Right (1225, 0) to minimize cuts in main area
    n_cols = (total_len // grid_size) + 2
    n_rows = (living_height // grid_size) + 2
    
    grid_map = {}
    
    # 1. Fill Grid Map
    for r in range(n_rows):
        for c in range(n_cols):
            # Coordinates for this cell (Top-Left of cell)
            # Row r, Col c (from right)
            x_left = total_len - (c + 1) * grid_size
            y_top = - r * grid_size
            
            grid_map[(r, c)] = check_cell(x_left, y_top, grid_size)
            
    # 2. Assign Types
    results = []
    stats = {"Type 1": 0, "Type 2": 0, "Type 3": 0}
    
    for r in range(n_rows):
        for c in range(n_cols):
            status = grid_map.get((r, c), "Empty")
            if status == "Empty": continue
            
            x_left = total_len - (c + 1) * grid_size
            y_top = - r * grid_size
            
            mat_type = ""
            color = ""
            label = ""
            
            # Condition 1: If Cut -> Type 1
            if status == "Partial":
                mat_type = "Type 1"
                color = "#4287f5" # Blue
                label = "T1(Cut)"
            else:
                # Full Mat - Check Neighbors
                # Neighbors: (r-1, c), (r+1, c), (r, c-1), (r, c+1)
                neighbors = [(r-1, c), (r+1, c), (r, c-1), (r, c+1)]
                walls = 0
                for nr, nc in neighbors:
                    if grid_map.get((nr, nc), "Empty") == "Empty":
                        walls += 1
                
                # Assign based on Walls
                if walls >= 2: # Corner
                    mat_type = "Type 3"
                    color = "#f54242" # Red
                    label = "T3"
                elif walls == 1: # Side
                    mat_type = "Type 2"
                    color = "#42f569" # Green
                    label = "T2"
                else: # Center (0 walls) or surrounded by mats
                    mat_type = "Type 1"
                    color = "#4287f5" # Blue
                    label = "T1"
            
            stats[mat_type] += 1
            results.append({
                "x": x_left, "y": y_top - grid_size, 
                "w": grid_size, "h": grid_size, 
                "color": color, "label": label
            })
            
    # 3. Visualization
    fig, ax = plt.subplots(figsize=(14, 8))
    ax.set_aspect('equal')
    
    # Draw Floor Plan Outline
    outline_x = [0, total_len, total_len, hallway_len, hallway_len, 0, 0]
    outline_y = [0, 0, -living_height, -living_height, -hallway_height, -hallway_height, 0]
    ax.plot(outline_x, outline_y, 'k-', linewidth=3, zorder=10)
    
    # Draw Mats
    for m in results:
        rect = patches.Rectangle((m['x'], m['y']), m['w'], m['h'], 
                                 linewidth=1, edgecolor='white', facecolor=m['color'], alpha=0.9)
        ax.add_patch(rect)
        ax.text(m['x']+35, m['y']+35, m['label'], ha='center', va='center', color='white', fontsize=7)
        
    # Legend & Title
    ax.set_title(f"Corrected Floor Mat Layout (Width: 112cm -> 394cm)\nCounts: Type 1(Cut/Center)={stats['Type 1']} | Type 2(Side)={stats['Type 2']} | Type 3(Corner)={stats['Type 3']}", fontsize=14)
    legend_elements = [
        patches.Patch(facecolor='#f54242', label='Type 3: Corner (Uncut)'),
        patches.Patch(facecolor='#42f569', label='Type 2: Side (Uncut)'),
        patches.Patch(facecolor='#4287f5', label='Type 1: Cut or Center'),
    ]
    ax.legend(handles=legend_elements, loc='lower left')
    
    ax.set_xlim(-50, total_len + 50)
    ax.set_ylim(-living_height - 50, 50)
    plt.tight_layout()
    plt.show()

solve_and_plot_corrected()
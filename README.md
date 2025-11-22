# 3D Voxel Level Design Simulator

A full-featured 3D voxel-based level editor built with Python and Pygame, featuring isometric rendering, multi-layer support, and comprehensive editing tools.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Pygame](https://img.shields.io/badge/Pygame-2.5+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## Features

- **Isometric 3D Rendering** - Real-time depth-sorted voxel rendering
- **12 Block Types** - Grass, Dirt, Stone, Wood, Brick, Water, Sand, Snow, Lava, Glass, Metal, Gold
- **8 Entity Types** - Player Spawn, Enemy Spawn, Chest, Door, Switch, Light, Waypoint, Trigger
- **Multi-Layer Editing** - 16 vertical layers with transparency for upper layers
- **Undo/Redo System** - Full history support (100+ actions)
- **Camera Controls** - Pan, zoom, and 4-direction rotation
- **Save/Load/Export** - JSON format for game engine integration

## Screenshots

```
┌─────────────────────────────────────────┐
│  [Blocks] [Entities]                    │
│  ┌──┬──┬──┬──┐                          │
│  │🟩│🟫│⬜│🟨│  Block Palette            │
│  ├──┼──┼──┼──┤                          │
│  │🟥│🟦│🟨│⬜│                          │
│  └──┴──┴──┴──┘         ◇◇◇◇            │
│                       ◇◇◇◇◇◇           │
│  Layer: 0 / 15       ◇◇◇◇◇◇◇◇          │
│  Voxels: 124        ◇◇◇◇◇◇◇◇◇◇         │
│  Entities: 3         ◇◇◇◇◇◇◇◇          │
│                       ◇◇◇◇◇◇           │
│  Controls:             ◇◇◇◇            │
│  H - Help                              │
└─────────────────────────────────────────┘
```

## Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/voxel-level-designer.git
cd voxel-level-designer

# Install dependencies
pip install -r requirements.txt

# Run the application
python voxel_level_designer.py
```

## Controls

| Action | Control |
|--------|---------|
| Place block/entity | Left Click |
| Remove block/entity | Right Click |
| Pan camera | Middle Mouse Drag |
| Zoom in/out | Scroll Wheel |
| Rotate view | Q / E |
| Layer up/down | W / S |
| Quick select block | 1-9 |
| Toggle block/entity mode | Tab |
| Toggle grid | G |
| Show help | H |
| Undo | Ctrl + Z |
| Redo | Ctrl + Y |
| Save level | Ctrl + S |
| Load level | Ctrl + O |
| Export level | Ctrl + E |
| Clear level | Ctrl + N |

## Export Format

Levels are exported in JSON format for easy integration with game engines:

```json
{
  "voxels": [
    {"x": 5, "y": 5, "z": 0, "type": 1}
  ],
  "entities": [
    {"x": 10, "y": 10, "z": 1, "type": 1, "properties": {}}
  ],
  "grid_size": {"x": 32, "y": 32, "z": 16}
}
```

## Technical Details

- **Language:** Python 3.8+
- **Graphics:** Pygame 2.5+
- **Rendering:** Custom isometric projection with depth sorting
- **Architecture:** Object-oriented design with separation of concerns

## Project Structure

```
├── voxel_level_designer.py  # Main application
├── requirements.txt         # Dependencies
├── README.md               # Documentation
├── level.json              # Save file (generated)
└── level_export.json       # Export file (generated)
```

## Skills Demonstrated

- Python & Pygame game development
- 3D graphics programming (isometric projection)
- UI/UX design and implementation
- Data structures and algorithms
- File I/O and serialization
- Object-oriented architecture

## License

MIT License - feel free to use this project for learning or building upon it.

## Author

Built with Python and Pygame

"""
3D Voxel Level Design Simulator
A full-featured isometric voxel editor built with Pygame

Features:
- Isometric 3D rendering with depth sorting
- Multiple block types with colors
- Camera controls (rotate, zoom, pan)
- Layer management
- Undo/redo system
- Entity placement
- Save/load/export functionality

Controls:
- Left Click: Place block/entity
- Right Click: Remove block
- Middle Mouse Drag: Pan camera
- Scroll Wheel: Zoom in/out
- Q/E: Rotate camera
- W/S: Move up/down layers
- 1-9: Select block type
- Ctrl+Z: Undo
- Ctrl+Y: Redo
- Ctrl+S: Save
- Ctrl+O: Load
- Ctrl+E: Export
- Tab: Toggle between blocks and entities
- G: Toggle grid
- H: Toggle help overlay
"""

import pygame
import json
import math
import os
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any
from enum import Enum
from copy import deepcopy
import colorsys

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1400
SCREEN_HEIGHT = 900
FPS = 60

# Grid settings
GRID_SIZE = 32  # Size of each voxel in isometric view
MAX_GRID_X = 32
MAX_GRID_Y = 32
MAX_GRID_Z = 16

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (64, 64, 64)
UI_BG = (45, 45, 55)
UI_PANEL = (55, 55, 65)
UI_BORDER = (80, 80, 90)
UI_HOVER = (70, 70, 85)
UI_SELECTED = (100, 150, 255)
GRID_COLOR = (100, 100, 120, 100)


class BlockType(Enum):
    """Enumeration of available block types"""
    GRASS = 1
    DIRT = 2
    STONE = 3
    WOOD = 4
    BRICK = 5
    WATER = 6
    SAND = 7
    SNOW = 8
    LAVA = 9
    GLASS = 10
    METAL = 11
    GOLD = 12


class EntityType(Enum):
    """Enumeration of available entity types"""
    PLAYER_SPAWN = 1
    ENEMY_SPAWN = 2
    CHEST = 3
    DOOR = 4
    SWITCH = 5
    LIGHT = 6
    WAYPOINT = 7
    TRIGGER = 8


# Block colors with top, left, and right face colors
BLOCK_COLORS = {
    BlockType.GRASS: ((86, 186, 86), (56, 136, 56), (66, 156, 66)),
    BlockType.DIRT: ((139, 90, 43), (99, 60, 23), (119, 75, 33)),
    BlockType.STONE: ((136, 136, 136), (96, 96, 96), (116, 116, 116)),
    BlockType.WOOD: ((160, 120, 60), (120, 80, 30), (140, 100, 45)),
    BlockType.BRICK: ((180, 80, 60), (140, 50, 35), (160, 65, 47)),
    BlockType.WATER: ((64, 164, 223), (44, 124, 183), (54, 144, 203)),
    BlockType.SAND: ((230, 210, 140), (190, 170, 100), (210, 190, 120)),
    BlockType.SNOW: ((250, 250, 255), (210, 210, 220), (230, 230, 237)),
    BlockType.LAVA: ((255, 100, 0), (200, 60, 0), (227, 80, 0)),
    BlockType.GLASS: ((200, 230, 255), (170, 200, 230), (185, 215, 242)),
    BlockType.METAL: ((180, 180, 190), (140, 140, 150), (160, 160, 170)),
    BlockType.GOLD: ((255, 215, 0), (200, 165, 0), (227, 190, 0)),
}

# Entity colors and symbols
ENTITY_INFO = {
    EntityType.PLAYER_SPAWN: ((0, 255, 0), "P"),
    EntityType.ENEMY_SPAWN: ((255, 0, 0), "E"),
    EntityType.CHEST: ((255, 200, 0), "C"),
    EntityType.DOOR: ((139, 69, 19), "D"),
    EntityType.SWITCH: ((255, 165, 0), "S"),
    EntityType.LIGHT: ((255, 255, 100), "L"),
    EntityType.WAYPOINT: ((100, 100, 255), "W"),
    EntityType.TRIGGER: ((255, 0, 255), "T"),
}


@dataclass
class Voxel:
    """Represents a single voxel in the world"""
    x: int
    y: int
    z: int
    block_type: BlockType


@dataclass
class Entity:
    """Represents an entity in the world"""
    x: int
    y: int
    z: int
    entity_type: EntityType
    properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Action:
    """Represents an undoable action"""
    action_type: str  # 'add_voxel', 'remove_voxel', 'add_entity', 'remove_entity'
    data: Any


class Camera:
    """Handles camera positioning and transformations"""

    def __init__(self):
        self.offset_x = SCREEN_WIDTH // 2
        self.offset_y = SCREEN_HEIGHT // 3
        self.zoom = 1.0
        self.rotation = 0  # 0, 1, 2, 3 for 4 rotation states
        self.target_zoom = 1.0
        self.zoom_speed = 0.1

    def world_to_screen(self, x: int, y: int, z: int) -> Tuple[int, int]:
        """Convert world coordinates to screen coordinates with isometric projection"""
        # Apply rotation
        rx, ry = self._rotate_point(x, y)

        # Isometric projection
        iso_x = (rx - ry) * (GRID_SIZE * self.zoom * 0.5)
        iso_y = (rx + ry) * (GRID_SIZE * self.zoom * 0.25) - (z * GRID_SIZE * self.zoom * 0.5)

        # Apply camera offset
        screen_x = int(iso_x + self.offset_x)
        screen_y = int(iso_y + self.offset_y)

        return screen_x, screen_y

    def screen_to_world(self, screen_x: int, screen_y: int, z: int) -> Tuple[int, int]:
        """Convert screen coordinates to world coordinates at given z level"""
        # Remove camera offset
        iso_x = (screen_x - self.offset_x) / (GRID_SIZE * self.zoom)
        iso_y = (screen_y - self.offset_y + z * GRID_SIZE * self.zoom * 0.5) / (GRID_SIZE * self.zoom)

        # Reverse isometric projection
        rx = iso_x + iso_y * 2
        ry = iso_y * 2 - iso_x

        # Reverse rotation
        x, y = self._unrotate_point(rx, ry)

        return int(round(x)), int(round(y))

    def _rotate_point(self, x: int, y: int) -> Tuple[float, float]:
        """Rotate point based on camera rotation"""
        if self.rotation == 0:
            return x, y
        elif self.rotation == 1:
            return y, MAX_GRID_X - 1 - x
        elif self.rotation == 2:
            return MAX_GRID_X - 1 - x, MAX_GRID_Y - 1 - y
        else:
            return MAX_GRID_Y - 1 - y, x

    def _unrotate_point(self, x: float, y: float) -> Tuple[float, float]:
        """Reverse rotation"""
        if self.rotation == 0:
            return x, y
        elif self.rotation == 1:
            return MAX_GRID_X - 1 - y, x
        elif self.rotation == 2:
            return MAX_GRID_X - 1 - x, MAX_GRID_Y - 1 - y
        else:
            return y, MAX_GRID_Y - 1 - x

    def pan(self, dx: int, dy: int):
        """Pan the camera"""
        self.offset_x += dx
        self.offset_y += dy

    def zoom_in(self):
        """Zoom in"""
        self.zoom = min(3.0, self.zoom * 1.1)

    def zoom_out(self):
        """Zoom out"""
        self.zoom = max(0.3, self.zoom / 1.1)

    def rotate_cw(self):
        """Rotate camera clockwise"""
        self.rotation = (self.rotation + 1) % 4

    def rotate_ccw(self):
        """Rotate camera counter-clockwise"""
        self.rotation = (self.rotation - 1) % 4


class VoxelWorld:
    """Manages the voxel world data"""

    def __init__(self):
        self.voxels: Dict[Tuple[int, int, int], Voxel] = {}
        self.entities: Dict[Tuple[int, int, int], Entity] = {}
        self.undo_stack: List[Action] = []
        self.redo_stack: List[Action] = []
        self.max_undo = 100

    def add_voxel(self, x: int, y: int, z: int, block_type: BlockType, record_action: bool = True) -> bool:
        """Add a voxel to the world"""
        if not self._is_valid_position(x, y, z):
            return False

        key = (x, y, z)
        old_voxel = self.voxels.get(key)

        if record_action:
            self.redo_stack.clear()
            self.undo_stack.append(Action(
                'add_voxel',
                {'pos': key, 'new_type': block_type, 'old_voxel': old_voxel}
            ))
            self._trim_undo_stack()

        self.voxels[key] = Voxel(x, y, z, block_type)

        # Remove any entity at this position
        if key in self.entities:
            del self.entities[key]

        return True

    def remove_voxel(self, x: int, y: int, z: int, record_action: bool = True) -> bool:
        """Remove a voxel from the world"""
        key = (x, y, z)
        if key not in self.voxels:
            return False

        old_voxel = self.voxels[key]

        if record_action:
            self.redo_stack.clear()
            self.undo_stack.append(Action(
                'remove_voxel',
                {'pos': key, 'old_voxel': old_voxel}
            ))
            self._trim_undo_stack()

        del self.voxels[key]
        return True

    def add_entity(self, x: int, y: int, z: int, entity_type: EntityType,
                   properties: Dict = None, record_action: bool = True) -> bool:
        """Add an entity to the world"""
        if not self._is_valid_position(x, y, z):
            return False

        key = (x, y, z)
        old_entity = self.entities.get(key)

        if record_action:
            self.redo_stack.clear()
            self.undo_stack.append(Action(
                'add_entity',
                {'pos': key, 'new_type': entity_type, 'properties': properties or {},
                 'old_entity': old_entity}
            ))
            self._trim_undo_stack()

        self.entities[key] = Entity(x, y, z, entity_type, properties or {})
        return True

    def remove_entity(self, x: int, y: int, z: int, record_action: bool = True) -> bool:
        """Remove an entity from the world"""
        key = (x, y, z)
        if key not in self.entities:
            return False

        old_entity = self.entities[key]

        if record_action:
            self.redo_stack.clear()
            self.undo_stack.append(Action(
                'remove_entity',
                {'pos': key, 'old_entity': old_entity}
            ))
            self._trim_undo_stack()

        del self.entities[key]
        return True

    def undo(self) -> bool:
        """Undo the last action"""
        if not self.undo_stack:
            return False

        action = self.undo_stack.pop()
        self.redo_stack.append(action)

        if action.action_type == 'add_voxel':
            if action.data['old_voxel']:
                self.voxels[action.data['pos']] = action.data['old_voxel']
            else:
                self.voxels.pop(action.data['pos'], None)
        elif action.action_type == 'remove_voxel':
            self.voxels[action.data['pos']] = action.data['old_voxel']
        elif action.action_type == 'add_entity':
            if action.data['old_entity']:
                self.entities[action.data['pos']] = action.data['old_entity']
            else:
                self.entities.pop(action.data['pos'], None)
        elif action.action_type == 'remove_entity':
            self.entities[action.data['pos']] = action.data['old_entity']

        return True

    def redo(self) -> bool:
        """Redo the last undone action"""
        if not self.redo_stack:
            return False

        action = self.redo_stack.pop()
        self.undo_stack.append(action)

        if action.action_type == 'add_voxel':
            self.voxels[action.data['pos']] = Voxel(
                *action.data['pos'], action.data['new_type']
            )
        elif action.action_type == 'remove_voxel':
            self.voxels.pop(action.data['pos'], None)
        elif action.action_type == 'add_entity':
            self.entities[action.data['pos']] = Entity(
                *action.data['pos'], action.data['new_type'], action.data['properties']
            )
        elif action.action_type == 'remove_entity':
            self.entities.pop(action.data['pos'], None)

        return True

    def _trim_undo_stack(self):
        """Trim undo stack to max size"""
        while len(self.undo_stack) > self.max_undo:
            self.undo_stack.pop(0)

    def _is_valid_position(self, x: int, y: int, z: int) -> bool:
        """Check if position is within bounds"""
        return 0 <= x < MAX_GRID_X and 0 <= y < MAX_GRID_Y and 0 <= z < MAX_GRID_Z

    def get_voxels_sorted(self, camera: Camera) -> List[Voxel]:
        """Get voxels sorted by depth for proper rendering"""
        def depth_key(voxel: Voxel) -> float:
            rx, ry = camera._rotate_point(voxel.x, voxel.y)
            return rx + ry + voxel.z * 0.1

        return sorted(self.voxels.values(), key=depth_key)

    def clear(self):
        """Clear the world"""
        self.voxels.clear()
        self.entities.clear()
        self.undo_stack.clear()
        self.redo_stack.clear()

    def to_dict(self) -> Dict:
        """Convert world to dictionary for saving"""
        return {
            'voxels': [
                {'x': v.x, 'y': v.y, 'z': v.z, 'type': v.block_type.value}
                for v in self.voxels.values()
            ],
            'entities': [
                {'x': e.x, 'y': e.y, 'z': e.z, 'type': e.entity_type.value,
                 'properties': e.properties}
                for e in self.entities.values()
            ],
            'grid_size': {'x': MAX_GRID_X, 'y': MAX_GRID_Y, 'z': MAX_GRID_Z}
        }

    def from_dict(self, data: Dict):
        """Load world from dictionary"""
        self.clear()

        for v in data.get('voxels', []):
            block_type = BlockType(v['type'])
            self.add_voxel(v['x'], v['y'], v['z'], block_type, record_action=False)

        for e in data.get('entities', []):
            entity_type = EntityType(e['type'])
            self.add_entity(e['x'], e['y'], e['z'], entity_type,
                          e.get('properties', {}), record_action=False)


class UIButton:
    """Simple UI button"""

    def __init__(self, x: int, y: int, width: int, height: int, text: str,
                 callback=None, color=None, tooltip: str = ""):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.callback = callback
        self.color = color or UI_PANEL
        self.hovered = False
        self.selected = False
        self.tooltip = tooltip

    def draw(self, screen: pygame.Surface, font: pygame.font.Font):
        """Draw the button"""
        color = UI_SELECTED if self.selected else (UI_HOVER if self.hovered else self.color)
        pygame.draw.rect(screen, color, self.rect)
        pygame.draw.rect(screen, UI_BORDER, self.rect, 2)

        text_surf = font.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle mouse events"""
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                if self.callback:
                    self.callback()
                return True
        return False


class BlockButton(UIButton):
    """Button for selecting block types"""

    def __init__(self, x: int, y: int, size: int, block_type: BlockType, callback=None):
        super().__init__(x, y, size, size, "", callback, tooltip=block_type.name)
        self.block_type = block_type
        self.colors = BLOCK_COLORS[block_type]

    def draw(self, screen: pygame.Surface, font: pygame.font.Font):
        """Draw the block button with colored faces"""
        # Draw background
        bg_color = UI_SELECTED if self.selected else (UI_HOVER if self.hovered else UI_PANEL)
        pygame.draw.rect(screen, bg_color, self.rect)

        # Draw mini isometric block
        cx, cy = self.rect.center
        size = self.rect.width // 3

        # Top face
        top_points = [
            (cx, cy - size),
            (cx + size, cy - size // 2),
            (cx, cy),
            (cx - size, cy - size // 2)
        ]
        pygame.draw.polygon(screen, self.colors[0], top_points)

        # Left face
        left_points = [
            (cx - size, cy - size // 2),
            (cx, cy),
            (cx, cy + size),
            (cx - size, cy + size // 2)
        ]
        pygame.draw.polygon(screen, self.colors[1], left_points)

        # Right face
        right_points = [
            (cx, cy),
            (cx + size, cy - size // 2),
            (cx + size, cy + size // 2),
            (cx, cy + size)
        ]
        pygame.draw.polygon(screen, self.colors[2], right_points)

        pygame.draw.rect(screen, UI_BORDER if not self.selected else WHITE, self.rect, 2)


class EntityButton(UIButton):
    """Button for selecting entity types"""

    def __init__(self, x: int, y: int, size: int, entity_type: EntityType, callback=None):
        super().__init__(x, y, size, size, "", callback, tooltip=entity_type.name)
        self.entity_type = entity_type
        self.color_info = ENTITY_INFO[entity_type]

    def draw(self, screen: pygame.Surface, font: pygame.font.Font):
        """Draw the entity button"""
        bg_color = UI_SELECTED if self.selected else (UI_HOVER if self.hovered else UI_PANEL)
        pygame.draw.rect(screen, bg_color, self.rect)

        # Draw entity symbol
        color, symbol = self.color_info
        pygame.draw.circle(screen, color, self.rect.center, self.rect.width // 3)

        text_surf = font.render(symbol, True, BLACK)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

        pygame.draw.rect(screen, UI_BORDER if not self.selected else WHITE, self.rect, 2)


class UI:
    """Main UI manager"""

    def __init__(self, screen_width: int, screen_height: int):
        self.font = pygame.font.SysFont('Consolas', 14)
        self.font_large = pygame.font.SysFont('Consolas', 18)
        self.font_small = pygame.font.SysFont('Consolas', 12)

        self.panel_width = 220
        self.panel_rect = pygame.Rect(0, 0, self.panel_width, screen_height)

        self.buttons: List[UIButton] = []
        self.block_buttons: List[BlockButton] = []
        self.entity_buttons: List[EntityButton] = []

        self.selected_block = BlockType.GRASS
        self.selected_entity = EntityType.PLAYER_SPAWN
        self.current_layer = 0
        self.mode = 'block'  # 'block' or 'entity'
        self.show_grid = True
        self.show_help = False
        self.status_message = ""
        self.status_timer = 0

        self._create_buttons()

    def _create_buttons(self):
        """Create UI buttons"""
        y_offset = 10

        # Mode toggle buttons
        self.block_mode_btn = UIButton(10, y_offset, 95, 30, "Blocks",
                                        lambda: self.set_mode('block'))
        self.entity_mode_btn = UIButton(115, y_offset, 95, 30, "Entities",
                                         lambda: self.set_mode('entity'))
        self.buttons.extend([self.block_mode_btn, self.entity_mode_btn])
        y_offset += 50

        # Block buttons
        btn_size = 40
        padding = 5
        cols = 4

        for i, block_type in enumerate(BlockType):
            col = i % cols
            row = i // cols
            x = 15 + col * (btn_size + padding)
            y = y_offset + row * (btn_size + padding)

            btn = BlockButton(x, y, btn_size, block_type,
                            lambda bt=block_type: self.select_block(bt))
            self.block_buttons.append(btn)

        y_offset += ((len(BlockType) - 1) // cols + 1) * (btn_size + padding) + 20

        # Entity buttons
        for i, entity_type in enumerate(EntityType):
            col = i % cols
            row = i // cols
            x = 15 + col * (btn_size + padding)
            y = y_offset + row * (btn_size + padding)

            btn = EntityButton(x, y, btn_size, entity_type,
                             lambda et=entity_type: self.select_entity(et))
            self.entity_buttons.append(btn)

        # Update initial selection
        self.block_buttons[0].selected = True
        self.entity_buttons[0].selected = True
        self.block_mode_btn.selected = True

    def set_mode(self, mode: str):
        """Set current editing mode"""
        self.mode = mode
        self.block_mode_btn.selected = (mode == 'block')
        self.entity_mode_btn.selected = (mode == 'entity')

    def select_block(self, block_type: BlockType):
        """Select a block type"""
        self.selected_block = block_type
        for btn in self.block_buttons:
            btn.selected = (btn.block_type == block_type)
        self.mode = 'block'
        self.block_mode_btn.selected = True
        self.entity_mode_btn.selected = False

    def select_entity(self, entity_type: EntityType):
        """Select an entity type"""
        self.selected_entity = entity_type
        for btn in self.entity_buttons:
            btn.selected = (btn.entity_type == entity_type)
        self.mode = 'entity'
        self.block_mode_btn.selected = False
        self.entity_mode_btn.selected = True

    def show_status(self, message: str, duration: int = 2000):
        """Show a status message"""
        self.status_message = message
        self.status_timer = pygame.time.get_ticks() + duration

    def draw(self, screen: pygame.Surface, world: VoxelWorld, camera: Camera):
        """Draw the UI"""
        # Draw panel background
        pygame.draw.rect(screen, UI_BG, self.panel_rect)
        pygame.draw.line(screen, UI_BORDER,
                        (self.panel_width, 0), (self.panel_width, SCREEN_HEIGHT), 2)

        # Draw mode buttons
        for btn in self.buttons:
            btn.draw(screen, self.font)

        # Draw block or entity buttons based on mode
        if self.mode == 'block':
            for btn in self.block_buttons:
                btn.draw(screen, self.font)
        else:
            for btn in self.entity_buttons:
                btn.draw(screen, self.font)

        # Draw info section
        info_y = 400
        pygame.draw.line(screen, UI_BORDER, (10, info_y), (self.panel_width - 10, info_y))
        info_y += 15

        # Current selection
        if self.mode == 'block':
            text = f"Block: {self.selected_block.name}"
        else:
            text = f"Entity: {self.selected_entity.name}"
        text_surf = self.font.render(text, True, WHITE)
        screen.blit(text_surf, (15, info_y))
        info_y += 25

        # Layer info
        text = f"Layer: {self.current_layer} / {MAX_GRID_Z - 1}"
        text_surf = self.font.render(text, True, WHITE)
        screen.blit(text_surf, (15, info_y))
        info_y += 25

        # Stats
        text = f"Voxels: {len(world.voxels)}"
        text_surf = self.font.render(text, True, LIGHT_GRAY)
        screen.blit(text_surf, (15, info_y))
        info_y += 20

        text = f"Entities: {len(world.entities)}"
        text_surf = self.font.render(text, True, LIGHT_GRAY)
        screen.blit(text_surf, (15, info_y))
        info_y += 20

        text = f"Rotation: {camera.rotation * 90}°"
        text_surf = self.font.render(text, True, LIGHT_GRAY)
        screen.blit(text_surf, (15, info_y))
        info_y += 20

        text = f"Zoom: {camera.zoom:.1f}x"
        text_surf = self.font.render(text, True, LIGHT_GRAY)
        screen.blit(text_surf, (15, info_y))
        info_y += 30

        # Undo/redo info
        text = f"Undo: {len(world.undo_stack)} | Redo: {len(world.redo_stack)}"
        text_surf = self.font_small.render(text, True, GRAY)
        screen.blit(text_surf, (15, info_y))
        info_y += 40

        # Controls hint
        pygame.draw.line(screen, UI_BORDER, (10, info_y), (self.panel_width - 10, info_y))
        info_y += 15

        controls = [
            "H - Toggle help",
            "LMB - Place",
            "RMB - Remove",
            "MMB - Pan",
            "Scroll - Zoom",
            "Q/E - Rotate",
            "W/S - Layer up/down",
            "Tab - Toggle mode",
            "G - Toggle grid",
            "Ctrl+Z/Y - Undo/Redo",
            "Ctrl+S - Save",
            "Ctrl+O - Load",
        ]

        for ctrl in controls:
            text_surf = self.font_small.render(ctrl, True, GRAY)
            screen.blit(text_surf, (15, info_y))
            info_y += 16

        # Status message
        if self.status_message and pygame.time.get_ticks() < self.status_timer:
            text_surf = self.font.render(self.status_message, True, (100, 255, 100))
            rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2 + self.panel_width // 2, 30))
            pygame.draw.rect(screen, UI_BG, rect.inflate(20, 10))
            screen.blit(text_surf, rect)

        # Help overlay
        if self.show_help:
            self._draw_help_overlay(screen)

        # Tooltip
        mouse_pos = pygame.mouse.get_pos()
        tooltip = None

        for btn in self.block_buttons if self.mode == 'block' else self.entity_buttons:
            if btn.hovered and btn.tooltip:
                tooltip = btn.tooltip
                break

        if tooltip:
            text_surf = self.font_small.render(tooltip, True, WHITE)
            rect = text_surf.get_rect(topleft=(mouse_pos[0] + 15, mouse_pos[1] + 15))
            pygame.draw.rect(screen, DARK_GRAY, rect.inflate(10, 6))
            screen.blit(text_surf, rect)

    def _draw_help_overlay(self, screen: pygame.Surface):
        """Draw help overlay"""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        help_text = [
            "=== 3D VOXEL LEVEL DESIGNER ===",
            "",
            "MOUSE CONTROLS:",
            "  Left Click      - Place block/entity",
            "  Right Click     - Remove block/entity",
            "  Middle Drag     - Pan camera",
            "  Scroll Wheel    - Zoom in/out",
            "",
            "KEYBOARD CONTROLS:",
            "  Q / E           - Rotate camera",
            "  W / S           - Layer up/down",
            "  1-9             - Quick select block",
            "  Tab             - Toggle block/entity mode",
            "  G               - Toggle grid display",
            "  H               - Toggle this help",
            "",
            "FILE OPERATIONS:",
            "  Ctrl + S        - Save level",
            "  Ctrl + O        - Load level",
            "  Ctrl + E        - Export level",
            "  Ctrl + N        - New/Clear level",
            "",
            "EDIT OPERATIONS:",
            "  Ctrl + Z        - Undo",
            "  Ctrl + Y        - Redo",
            "",
            "Press H to close this help"
        ]

        y = 100
        for line in help_text:
            if line.startswith("==="):
                text_surf = self.font_large.render(line, True, UI_SELECTED)
            elif line.endswith(":"):
                text_surf = self.font.render(line, True, (200, 200, 100))
            else:
                text_surf = self.font.render(line, True, WHITE)

            rect = text_surf.get_rect(center=(SCREEN_WIDTH // 2 + self.panel_width // 2, y))
            screen.blit(text_surf, rect)
            y += 22

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Handle UI events"""
        for btn in self.buttons:
            if btn.handle_event(event):
                return True

        current_buttons = self.block_buttons if self.mode == 'block' else self.entity_buttons
        for btn in current_buttons:
            if btn.handle_event(event):
                return True

        # Check if mouse is over panel
        if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            if hasattr(event, 'pos') and self.panel_rect.collidepoint(event.pos):
                return True

        return False


class VoxelRenderer:
    """Handles rendering of voxels and the grid"""

    def __init__(self):
        self.grid_surface = None
        self.grid_cache_key = None

    def draw_grid(self, screen: pygame.Surface, camera: Camera, current_layer: int):
        """Draw the ground grid"""
        # Create grid surface for current view
        for x in range(MAX_GRID_X + 1):
            start = camera.world_to_screen(x, 0, current_layer)
            end = camera.world_to_screen(x, MAX_GRID_Y, current_layer)
            pygame.draw.line(screen, GRID_COLOR, start, end, 1)

        for y in range(MAX_GRID_Y + 1):
            start = camera.world_to_screen(0, y, current_layer)
            end = camera.world_to_screen(MAX_GRID_X, y, current_layer)
            pygame.draw.line(screen, GRID_COLOR, start, end, 1)

    def draw_voxel(self, screen: pygame.Surface, voxel: Voxel, camera: Camera,
                   highlight: bool = False, alpha: int = 255):
        """Draw a single voxel with isometric faces"""
        x, y, z = voxel.x, voxel.y, voxel.z
        colors = BLOCK_COLORS[voxel.block_type]

        # Calculate screen position for all 8 corners of the cube
        s = GRID_SIZE * camera.zoom * 0.5
        h = GRID_SIZE * camera.zoom * 0.5  # Height

        cx, cy = camera.world_to_screen(x, y, z)

        # Define the 8 corners in screen space
        # Using isometric projection offsets
        top_n = (cx, cy - h)
        top_e = (cx + s, cy - h/2)
        top_s = (cx, cy)
        top_w = (cx - s, cy - h/2)
        bot_n = (cx, cy)
        bot_e = (cx + s, cy + h/2)
        bot_s = (cx, cy + h)
        bot_w = (cx - s, cy + h/2)

        # Draw faces (order matters for depth)
        # Top face
        top_face = [top_n, top_e, top_s, top_w]
        if alpha < 255:
            pygame.draw.polygon(screen, (*colors[0], alpha), top_face)
        else:
            pygame.draw.polygon(screen, colors[0], top_face)

        # Left face
        left_face = [top_w, top_s, bot_s, bot_w]
        if alpha < 255:
            pygame.draw.polygon(screen, (*colors[1], alpha), left_face)
        else:
            pygame.draw.polygon(screen, colors[1], left_face)

        # Right face
        right_face = [top_s, top_e, bot_e, bot_s]
        if alpha < 255:
            pygame.draw.polygon(screen, (*colors[2], alpha), right_face)
        else:
            pygame.draw.polygon(screen, colors[2], right_face)

        # Draw edges
        edge_color = (255, 255, 255, 100) if highlight else (0, 0, 0, 50)
        pygame.draw.polygon(screen, edge_color, top_face, 1)
        pygame.draw.polygon(screen, edge_color, left_face, 1)
        pygame.draw.polygon(screen, edge_color, right_face, 1)

        if highlight:
            pygame.draw.polygon(screen, WHITE, top_face, 2)

    def draw_entity(self, screen: pygame.Surface, entity: Entity, camera: Camera,
                    highlight: bool = False):
        """Draw an entity marker"""
        cx, cy = camera.world_to_screen(entity.x, entity.y, entity.z)
        cy -= int(GRID_SIZE * camera.zoom * 0.25)  # Offset to sit on top of grid

        color, symbol = ENTITY_INFO[entity.entity_type]
        radius = int(12 * camera.zoom)

        # Draw shadow
        pygame.draw.ellipse(screen, (0, 0, 0, 100),
                           (cx - radius, cy + radius//2, radius * 2, radius))

        # Draw entity circle
        pygame.draw.circle(screen, color, (cx, cy), radius)
        if highlight:
            pygame.draw.circle(screen, WHITE, (cx, cy), radius + 2, 2)
        else:
            pygame.draw.circle(screen, BLACK, (cx, cy), radius, 1)

        # Draw symbol
        font = pygame.font.SysFont('Consolas', int(14 * camera.zoom))
        text = font.render(symbol, True, BLACK)
        text_rect = text.get_rect(center=(cx, cy))
        screen.blit(text, text_rect)

    def draw_cursor(self, screen: pygame.Surface, x: int, y: int, z: int,
                    camera: Camera, mode: str, block_type: BlockType = None):
        """Draw placement cursor"""
        cx, cy = camera.world_to_screen(x, y, z)
        s = GRID_SIZE * camera.zoom * 0.5
        h = GRID_SIZE * camera.zoom * 0.5

        # Draw cursor outline
        points = [
            (cx, cy - h),
            (cx + s, cy - h/2),
            (cx + s, cy + h/2),
            (cx, cy + h),
            (cx - s, cy + h/2),
            (cx - s, cy - h/2)
        ]

        # Pulsing effect
        pulse = (math.sin(pygame.time.get_ticks() * 0.005) + 1) * 0.5
        alpha = int(100 + pulse * 100)

        if mode == 'block' and block_type:
            colors = BLOCK_COLORS[block_type]
            # Draw semi-transparent preview
            pygame.draw.polygon(screen, (*colors[0], alpha),
                              [(cx, cy - h), (cx + s, cy - h/2), (cx, cy), (cx - s, cy - h/2)])
            pygame.draw.polygon(screen, (*colors[1], alpha),
                              [(cx - s, cy - h/2), (cx, cy), (cx, cy + h), (cx - s, cy + h/2)])
            pygame.draw.polygon(screen, (*colors[2], alpha),
                              [(cx, cy), (cx + s, cy - h/2), (cx + s, cy + h/2), (cx, cy + h)])

        pygame.draw.polygon(screen, (255, 255, 255, alpha), points, 2)


class LevelDesigner:
    """Main application class"""

    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("3D Voxel Level Designer")

        self.clock = pygame.time.Clock()
        self.running = True

        self.world = VoxelWorld()
        self.camera = Camera()
        self.ui = UI(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.renderer = VoxelRenderer()

        self.panning = False
        self.pan_start = (0, 0)
        self.cursor_pos = (0, 0, 0)
        self.cursor_valid = False

        self.save_path = "level.json"

        # Add some starter blocks for demo
        self._create_demo_level()

    def _create_demo_level(self):
        """Create a simple demo level"""
        # Create a small platform
        for x in range(5, 15):
            for y in range(5, 15):
                self.world.add_voxel(x, y, 0, BlockType.GRASS, record_action=False)

        # Add some variety
        for x in range(7, 13):
            for y in range(7, 13):
                self.world.add_voxel(x, y, 0, BlockType.STONE, record_action=False)

        # Add some walls
        for i in range(5):
            self.world.add_voxel(5, 5, i, BlockType.BRICK, record_action=False)
            self.world.add_voxel(14, 5, i, BlockType.BRICK, record_action=False)

        # Add player spawn
        self.world.add_entity(10, 10, 1, EntityType.PLAYER_SPAWN, record_action=False)

    def run(self):
        """Main game loop"""
        while self.running:
            self._handle_events()
            self._update()
            self._render()
            self.clock.tick(FPS)

        pygame.quit()

    def _handle_events(self):
        """Handle all input events"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            # Let UI handle event first
            if self.ui.handle_event(event):
                continue

            if event.type == pygame.KEYDOWN:
                self._handle_key(event)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click - place
                    self._place_at_cursor()
                elif event.button == 3:  # Right click - remove
                    self._remove_at_cursor()
                elif event.button == 2:  # Middle click - start pan
                    self.panning = True
                    self.pan_start = event.pos
                elif event.button == 4:  # Scroll up
                    self.camera.zoom_in()
                elif event.button == 5:  # Scroll down
                    self.camera.zoom_out()

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 2:
                    self.panning = False

            elif event.type == pygame.MOUSEMOTION:
                if self.panning:
                    dx = event.pos[0] - self.pan_start[0]
                    dy = event.pos[1] - self.pan_start[1]
                    self.camera.pan(dx, dy)
                    self.pan_start = event.pos

                self._update_cursor(event.pos)

            elif event.type == pygame.MOUSEWHEEL:
                if event.y > 0:
                    self.camera.zoom_in()
                else:
                    self.camera.zoom_out()

    def _handle_key(self, event):
        """Handle keyboard input"""
        mods = pygame.key.get_mods()

        if event.key == pygame.K_q:
            self.camera.rotate_ccw()
        elif event.key == pygame.K_e:
            self.camera.rotate_cw()
        elif event.key == pygame.K_w:
            self.ui.current_layer = min(MAX_GRID_Z - 1, self.ui.current_layer + 1)
        elif event.key == pygame.K_s and not (mods & pygame.KMOD_CTRL):
            self.ui.current_layer = max(0, self.ui.current_layer - 1)
        elif event.key == pygame.K_g:
            self.ui.show_grid = not self.ui.show_grid
        elif event.key == pygame.K_h:
            self.ui.show_help = not self.ui.show_help
        elif event.key == pygame.K_TAB:
            new_mode = 'entity' if self.ui.mode == 'block' else 'block'
            self.ui.set_mode(new_mode)

        # Number keys for quick block selection
        elif pygame.K_1 <= event.key <= pygame.K_9:
            idx = event.key - pygame.K_1
            blocks = list(BlockType)
            if idx < len(blocks):
                self.ui.select_block(blocks[idx])

        # Ctrl shortcuts
        elif mods & pygame.KMOD_CTRL:
            if event.key == pygame.K_z:
                if self.world.undo():
                    self.ui.show_status("Undo")
            elif event.key == pygame.K_y:
                if self.world.redo():
                    self.ui.show_status("Redo")
            elif event.key == pygame.K_s:
                self._save_level()
            elif event.key == pygame.K_o:
                self._load_level()
            elif event.key == pygame.K_e:
                self._export_level()
            elif event.key == pygame.K_n:
                self.world.clear()
                self.ui.show_status("Level cleared")

    def _update_cursor(self, mouse_pos):
        """Update cursor position based on mouse"""
        if mouse_pos[0] < self.ui.panel_width:
            self.cursor_valid = False
            return

        x, y = self.camera.screen_to_world(mouse_pos[0], mouse_pos[1], self.ui.current_layer)

        if 0 <= x < MAX_GRID_X and 0 <= y < MAX_GRID_Y:
            self.cursor_pos = (x, y, self.ui.current_layer)
            self.cursor_valid = True
        else:
            self.cursor_valid = False

    def _place_at_cursor(self):
        """Place block or entity at cursor position"""
        if not self.cursor_valid:
            return

        x, y, z = self.cursor_pos

        if self.ui.mode == 'block':
            self.world.add_voxel(x, y, z, self.ui.selected_block)
        else:
            self.world.add_entity(x, y, z, self.ui.selected_entity)

    def _remove_at_cursor(self):
        """Remove block or entity at cursor position"""
        if not self.cursor_valid:
            return

        x, y, z = self.cursor_pos

        # Try to remove entity first, then voxel
        if not self.world.remove_entity(x, y, z):
            self.world.remove_voxel(x, y, z)

    def _update(self):
        """Update game state"""
        # Update cursor position continuously
        mouse_pos = pygame.mouse.get_pos()
        self._update_cursor(mouse_pos)

    def _render(self):
        """Render the scene"""
        self.screen.fill((30, 35, 45))

        # Draw grid
        if self.ui.show_grid:
            self.renderer.draw_grid(self.screen, self.camera, self.ui.current_layer)

        # Draw voxels sorted by depth
        sorted_voxels = self.world.get_voxels_sorted(self.camera)
        for voxel in sorted_voxels:
            highlight = (self.cursor_valid and
                        (voxel.x, voxel.y, voxel.z) == self.cursor_pos)

            # Draw with transparency if above current layer
            alpha = 255 if voxel.z <= self.ui.current_layer else 100
            self.renderer.draw_voxel(self.screen, voxel, self.camera, highlight, alpha)

        # Draw entities
        for entity in self.world.entities.values():
            highlight = (self.cursor_valid and
                        (entity.x, entity.y, entity.z) == self.cursor_pos)
            if entity.z <= self.ui.current_layer:
                self.renderer.draw_entity(self.screen, entity, self.camera, highlight)

        # Draw cursor
        if self.cursor_valid:
            x, y, z = self.cursor_pos
            block_type = self.ui.selected_block if self.ui.mode == 'block' else None
            self.renderer.draw_cursor(self.screen, x, y, z, self.camera,
                                      self.ui.mode, block_type)

        # Draw UI
        self.ui.draw(self.screen, self.world, self.camera)

        pygame.display.flip()

    def _save_level(self):
        """Save level to file"""
        try:
            data = self.world.to_dict()
            with open(self.save_path, 'w') as f:
                json.dump(data, f, indent=2)
            self.ui.show_status(f"Saved to {self.save_path}")
        except Exception as e:
            self.ui.show_status(f"Save failed: {e}")

    def _load_level(self):
        """Load level from file"""
        try:
            if os.path.exists(self.save_path):
                with open(self.save_path, 'r') as f:
                    data = json.load(f)
                self.world.from_dict(data)
                self.ui.show_status(f"Loaded from {self.save_path}")
            else:
                self.ui.show_status("No save file found")
        except Exception as e:
            self.ui.show_status(f"Load failed: {e}")

    def _export_level(self):
        """Export level to various formats"""
        try:
            # Export as JSON
            data = self.world.to_dict()

            # Add metadata
            data['metadata'] = {
                'format_version': '1.0',
                'created_with': 'Voxel Level Designer',
                'block_types': {bt.name: bt.value for bt in BlockType},
                'entity_types': {et.name: et.value for et in EntityType}
            }

            export_path = "level_export.json"
            with open(export_path, 'w') as f:
                json.dump(data, f, indent=2)

            # Also export as simple array format for game engines
            array_export = {
                'size': [MAX_GRID_X, MAX_GRID_Y, MAX_GRID_Z],
                'blocks': [[v.x, v.y, v.z, v.block_type.value]
                          for v in self.world.voxels.values()],
                'entities': [[e.x, e.y, e.z, e.entity_type.value, e.properties]
                            for e in self.world.entities.values()]
            }

            with open("level_array.json", 'w') as f:
                json.dump(array_export, f)

            self.ui.show_status(f"Exported to {export_path}")
        except Exception as e:
            self.ui.show_status(f"Export failed: {e}")


def main():
    """Entry point"""
    designer = LevelDesigner()
    designer.run()


if __name__ == "__main__":
    main()

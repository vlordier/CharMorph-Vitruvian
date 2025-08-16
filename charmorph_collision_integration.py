"""
CharMorph Integration for Self-Penetration Avoidance

This module integrates the self-penetration avoidance system with CharMorph
to provide real-time collision detection and avoidance during morphing operations.
"""

import bpy
import bmesh
from mathutils import Vector
from typing import Dict, List, Optional, Callable
import numpy as np

from self_penetration_avoidance import SelfPenetrationAvoidance


class CharMorphCollisionHandler:
    """Handles collision detection and avoidance for CharMorph operations."""
    
    def __init__(self, character_obj: bpy.types.Object):
        """
        Initialize the collision handler for a CharMorph character.
        
        Args:
            character_obj: The main character mesh object
        """
        self.character_obj = character_obj
        self.avoidance_system = None
        self.collision_zones = {}
        self.morph_callbacks = {}
        
        # Configuration for collision handling
        self.config = {
            'auto_fix_penetrations': True,
            'real_time_checking': False,
            'collision_threshold': 0.002,
            'correction_strength': 0.3,
            'max_iterations': 2,
            'smooth_factor': 0.2,
            'enable_zone_protection': True
        }
        
        self._setup_collision_zones()
    
    def _setup_collision_zones(self):
        """Define collision zones that are prone to self-penetration."""
        self.collision_zones = {
            'arms_torso': {
                'description': 'Arms intersecting with torso',
                'bone_groups': ['upper_arm', 'forearm', 'hand'],
                'target_groups': ['chest', 'spine', 'ribs'],
                'priority': 1
            },
            'legs_torso': {
                'description': 'Legs intersecting with torso/pelvis',
                'bone_groups': ['thigh', 'shin', 'foot'],
                'target_groups': ['pelvis', 'spine'],
                'priority': 1
            },
            'arms_legs': {
                'description': 'Arms intersecting with legs',
                'bone_groups': ['upper_arm', 'forearm', 'hand'],
                'target_groups': ['thigh', 'shin'],
                'priority': 2
            },
            'facial_features': {
                'description': 'Facial features self-intersection',
                'bone_groups': ['jaw', 'tongue', 'lips'],
                'target_groups': ['head', 'neck'],
                'priority': 3
            }
        }
    
    def enable_collision_detection(self, config_updates: Optional[Dict] = None):
        """
        Enable collision detection for the character.
        
        Args:
            config_updates: Optional configuration updates
        """
        if config_updates:
            self.config.update(config_updates)
        
        self.avoidance_system = SelfPenetrationAvoidance(
            self.character_obj, 
            {
                'detection_threshold': self.config['collision_threshold'],
                'correction_strength': self.config['correction_strength'],
                'max_iterations': self.config['max_iterations'],
                'smooth_factor': self.config['smooth_factor'],
                'enable_smoothing': True
            }
        )
        
        # Register morph callbacks if real-time checking is enabled
        if self.config['real_time_checking']:
            self._register_morph_callbacks()
    
    def _register_morph_callbacks(self):
        """Register callbacks for morph value changes."""
        # This would integrate with CharMorph's morph system
        # For now, we'll create a frame change handler
        if not hasattr(bpy.app.handlers.frame_change_post, 'collision_handler'):
            bpy.app.handlers.frame_change_post.append(self._frame_change_handler)
            bpy.app.handlers.frame_change_post.collision_handler = True
    
    def _frame_change_handler(self, scene):
        """Handle frame changes to check for collisions."""
        if self.config['real_time_checking'] and self.avoidance_system:
            self.check_and_fix_collisions()
    
    def check_and_fix_collisions(self) -> Dict[str, any]:
        """
        Check for and fix collisions in the current mesh state.
        
        Returns:
            Dictionary with collision detection and correction results
        """
        if not self.avoidance_system:
            return {'error': 'Collision detection not enabled'}
        
        results = self.avoidance_system.process()
        
        # Log significant collision events
        if results['initial_penetrations'] > 0:
            print(f"CharMorph Collision Handler: Fixed {results['initial_penetrations']} penetrations")
            
            if results['final_penetrations'] > 0:
                print(f"Warning: {results['final_penetrations']} penetrations remain")
        
        return results
    
    def add_morph_constraint(self, morph_name: str, constraint_func: Callable):
        """
        Add a constraint function for a specific morph.
        
        Args:
            morph_name: Name of the morph to constrain
            constraint_func: Function that takes (morph_value, vertex_data) and returns constrained_value
        """
        self.morph_callbacks[morph_name] = constraint_func
    
    def get_collision_zones_status(self) -> Dict[str, bool]:
        """
        Check status of predefined collision zones.
        
        Returns:
            Dictionary mapping zone names to collision status
        """
        if not self.avoidance_system:
            return {}
        
        # Detect current penetrations
        penetrations = self.avoidance_system.detector.detect_penetration()
        
        # Analyze penetrations by zone
        zone_status = {}
        for zone_name, zone_info in self.collision_zones.items():
            zone_status[zone_name] = False  # Default to no collision
            
            # This is a simplified check - in a full implementation,
            # you'd map vertex indices to bone groups and check specific areas
            if penetrations:
                zone_status[zone_name] = len(penetrations) > 0
        
        return zone_status
    
    def apply_morphs_with_collision_avoidance(self, morph_data: Dict[str, float]):
        """
        Apply morphs while avoiding collisions.
        
        Args:
            morph_data: Dictionary mapping morph names to values
        """
        # Store original morph values
        original_morphs = {}
        
        try:
            # Apply morphs incrementally with collision checking
            for morph_name, target_value in morph_data.items():
                # Get current value (this would interface with CharMorph's system)
                current_value = self._get_morph_value(morph_name)
                original_morphs[morph_name] = current_value
                
                # Apply morph gradually to detect collisions
                steps = 10
                step_size = (target_value - current_value) / steps
                
                for step in range(steps + 1):
                    intermediate_value = current_value + (step * step_size)
                    
                    # Apply the intermediate value
                    self._set_morph_value(morph_name, intermediate_value)
                    
                    # Check for collisions
                    if self.config['auto_fix_penetrations']:
                        collision_results = self.check_and_fix_collisions()
                        
                        # If too many collisions persist, reduce morph intensity
                        if collision_results.get('final_penetrations', 0) > 5:
                            reduced_value = current_value + (step * step_size * 0.8)
                            self._set_morph_value(morph_name, reduced_value)
                            print(f"Reduced {morph_name} intensity to avoid collisions")
                            break
        
        except Exception as e:
            # Restore original morph values on error
            for morph_name, original_value in original_morphs.items():
                self._set_morph_value(morph_name, original_value)
            raise e
    
    def _get_morph_value(self, morph_name: str) -> float:
        """Get current morph value (placeholder for CharMorph integration)."""
        # This would interface with CharMorph's morph system
        # For now, return a placeholder value
        if hasattr(self.character_obj, 'charmorph_morphs'):
            return getattr(self.character_obj.charmorph_morphs, morph_name, 0.0)
        return 0.0
    
    def _set_morph_value(self, morph_name: str, value: float):
        """Set morph value (placeholder for CharMorph integration)."""
        # This would interface with CharMorph's morph system
        # For now, this is a placeholder
        if hasattr(self.character_obj, 'charmorph_morphs'):
            setattr(self.character_obj.charmorph_morphs, morph_name, value)
    
    def cleanup(self):
        """Clean up handlers and resources."""
        # Remove frame change handler
        if hasattr(bpy.app.handlers.frame_change_post, 'collision_handler'):
            handlers_to_remove = []
            for handler in bpy.app.handlers.frame_change_post:
                if hasattr(handler, '__name__') and handler.__name__ == '_frame_change_handler':
                    handlers_to_remove.append(handler)
            
            for handler in handlers_to_remove:
                bpy.app.handlers.frame_change_post.remove(handler)
            
            delattr(bpy.app.handlers.frame_change_post, 'collision_handler')


class CHARMORPH_OT_enable_collision_avoidance(bpy.types.Operator):
    """Enable collision avoidance for CharMorph character"""
    bl_idname = "charmorph.enable_collision_avoidance"
    bl_label = "Enable Collision Avoidance"
    bl_options = {'REGISTER', 'UNDO'}
    
    auto_fix: bpy.props.BoolProperty(
        name="Auto Fix Penetrations",
        description="Automatically fix penetrations when detected",
        default=True
    )
    
    real_time: bpy.props.BoolProperty(
        name="Real-time Checking",
        description="Check for collisions in real-time during animation",
        default=False
    )
    
    threshold: bpy.props.FloatProperty(
        name="Collision Threshold",
        description="Distance threshold for collision detection",
        default=0.002,
        min=0.0001,
        max=0.01
    )
    
    def execute(self, context):
        """Execute the operator."""
        if not context.active_object or context.active_object.type != 'MESH':
            self.report({'ERROR'}, "Please select a CharMorph character mesh")
            return {'CANCELLED'}
        
        character_obj = context.active_object
        
        # Store collision handler in object
        if not hasattr(character_obj, 'collision_handler'):
            character_obj.collision_handler = CharMorphCollisionHandler(character_obj)
        
        # Configure collision handler
        config = {
            'auto_fix_penetrations': self.auto_fix,
            'real_time_checking': self.real_time,
            'collision_threshold': self.threshold
        }
        
        character_obj.collision_handler.enable_collision_detection(config)
        
        self.report({'INFO'}, "Collision avoidance enabled for CharMorph character")
        return {'FINISHED'}


class CHARMORPH_OT_check_collisions(bpy.types.Operator):
    """Check and fix collisions in CharMorph character"""
    bl_idname = "charmorph.check_collisions"
    bl_label = "Check Collisions"
    bl_options = {'REGISTER', 'UNDO'}
    
    def execute(self, context):
        """Execute the operator."""
        character_obj = context.active_object
        
        if not hasattr(character_obj, 'collision_handler'):
            self.report({'ERROR'}, "Collision avoidance not enabled. Enable it first.")
            return {'CANCELLED'}
        
        results = character_obj.collision_handler.check_and_fix_collisions()
        
        if 'error' in results:
            self.report({'ERROR'}, results['error'])
            return {'CANCELLED'}
        
        initial = results.get('initial_penetrations', 0)
        final = results.get('final_penetrations', 0)
        
        if initial == 0:
            self.report({'INFO'}, "No collisions detected")
        else:
            self.report({'INFO'}, f"Fixed {initial - final} of {initial} collisions")
        
        return {'FINISHED'}


class CHARMORPH_PT_collision_panel(bpy.types.Panel):
    """Panel for CharMorph collision avoidance"""
    bl_label = "Collision Avoidance"
    bl_idname = "CHARMORPH_PT_collision"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "CharMorph"
    bl_context = "objectmode"
    
    @classmethod
    def poll(cls, context):
        return (context.active_object and 
                context.active_object.type == 'MESH')
    
    def draw(self, context):
        layout = self.layout
        obj = context.active_object
        
        col = layout.column(align=True)
        
        if not hasattr(obj, 'collision_handler'):
            col.operator("charmorph.enable_collision_avoidance", 
                        text="Enable Collision Avoidance")
        else:
            col.operator("charmorph.check_collisions", 
                        text="Check & Fix Collisions")
            
            # Show collision status
            handler = obj.collision_handler
            if handler.avoidance_system:
                box = layout.box()
                box.label(text="Collision Status:")
                
                zones = handler.get_collision_zones_status()
                for zone_name, has_collision in zones.items():
                    zone_info = handler.collision_zones.get(zone_name, {})
                    icon = 'ERROR' if has_collision else 'CHECKMARK'
                    box.label(text=zone_info.get('description', zone_name), icon=icon)


# Registration
classes = [
    CHARMORPH_OT_enable_collision_avoidance,
    CHARMORPH_OT_check_collisions,
    CHARMORPH_PT_collision_panel
]

def register():
    """Register the addon classes."""
    for cls in classes:
        bpy.utils.register_class(cls)

def unregister():
    """Unregister the addon classes."""
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
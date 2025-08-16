"""
Self-Penetration Avoidance System for CharMorph-Vitruvian

This module provides collision detection and avoidance for mesh self-penetration,
particularly useful for character deformation and morphing operations.
"""

import bmesh
import bpy
import mathutils
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree
import numpy as np
from typing import List, Tuple, Optional, Dict


class SelfPenetrationDetector:
    """Detects self-penetration in mesh geometry."""
    
    def __init__(self, mesh_obj: bpy.types.Object, threshold: float = 0.001):
        """
        Initialize the penetration detector.
        
        Args:
            mesh_obj: Blender mesh object to analyze
            threshold: Minimum distance to consider as penetration
        """
        self.mesh_obj = mesh_obj
        self.threshold = threshold
        self.bvh_tree = None
        self.penetrating_vertices = set()
        
    def build_bvh_tree(self) -> BVHTree:
        """Build BVH tree for efficient collision detection."""
        mesh = self.mesh_obj.data
        
        # Ensure mesh is in edit mode to get bmesh
        bpy.context.view_layer.objects.active = self.mesh_obj
        bpy.ops.object.mode_set(mode='EDIT')
        
        bm = bmesh.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bm.verts.ensure_lookup_table()
        
        # Create BVH tree from faces
        self.bvh_tree = BVHTree.FromBMesh(bm, epsilon=self.threshold)
        
        bpy.ops.object.mode_set(mode='OBJECT')
        return self.bvh_tree
    
    def detect_penetration(self) -> List[Tuple[int, Vector, float]]:
        """
        Detect vertices that are penetrating the mesh surface.
        
        Returns:
            List of tuples containing (vertex_index, penetration_point, depth)
        """
        if not self.bvh_tree:
            self.build_bvh_tree()
        
        mesh = self.mesh_obj.data
        penetrations = []
        
        for vert_idx, vertex in enumerate(mesh.vertices):
            world_co = self.mesh_obj.matrix_world @ vertex.co
            
            # Cast ray from vertex in normal direction (both directions)
            normal = self.mesh_obj.matrix_world.to_3x3() @ vertex.normal
            
            # Check for intersections in both directions
            for direction in [normal, -normal]:
                location, normal_hit, index, distance = self.bvh_tree.ray_cast(
                    world_co + direction * 0.0001, direction
                )
                
                if location and distance < self.threshold:
                    penetrations.append((vert_idx, location, distance))
                    self.penetrating_vertices.add(vert_idx)
                    break
        
        return penetrations
    
    def get_vertex_neighbors(self, vertex_index: int) -> List[int]:
        """Get neighboring vertices for a given vertex."""
        mesh = self.mesh_obj.data
        neighbors = set()
        
        for edge in mesh.edges:
            if edge.vertices[0] == vertex_index:
                neighbors.add(edge.vertices[1])
            elif edge.vertices[1] == vertex_index:
                neighbors.add(edge.vertices[0])
        
        return list(neighbors)


class SelfPenetrationCorrector:
    """Corrects self-penetration by adjusting vertex positions."""
    
    def __init__(self, detector: SelfPenetrationDetector, correction_strength: float = 0.5):
        """
        Initialize the penetration corrector.
        
        Args:
            detector: SelfPenetrationDetector instance
            correction_strength: Strength of correction (0.0-1.0)
        """
        self.detector = detector
        self.correction_strength = correction_strength
    
    def correct_penetrations(self, iterations: int = 3) -> int:
        """
        Correct detected penetrations by moving vertices.
        
        Args:
            iterations: Number of correction iterations
            
        Returns:
            Number of penetrations corrected
        """
        corrected_count = 0
        
        for iteration in range(iterations):
            penetrations = self.detector.detect_penetration()
            
            if not penetrations:
                break
            
            # Apply corrections
            mesh = self.detector.mesh_obj.data
            
            bpy.context.view_layer.objects.active = self.detector.mesh_obj
            bpy.ops.object.mode_set(mode='EDIT')
            
            bm = bmesh.from_mesh(mesh)
            bm.verts.ensure_lookup_table()
            
            for vert_idx, penetration_point, depth in penetrations:
                if vert_idx < len(bm.verts):
                    vertex = bm.verts[vert_idx]
                    
                    # Calculate correction vector
                    world_co = self.detector.mesh_obj.matrix_world @ vertex.co
                    correction_vector = (world_co - penetration_point).normalized()
                    correction_distance = depth * self.correction_strength
                    
                    # Apply correction in object space
                    obj_correction = self.detector.mesh_obj.matrix_world.inverted().to_3x3() @ correction_vector
                    vertex.co += obj_correction * correction_distance
                    
                    corrected_count += 1
            
            # Update mesh
            bmesh.update_edit_mesh(mesh)
            bpy.ops.object.mode_set(mode='OBJECT')
            
            # Rebuild BVH tree for next iteration
            self.detector.build_bvh_tree()
        
        return corrected_count
    
    def smooth_corrected_vertices(self, smooth_factor: float = 0.3):
        """Apply smoothing to corrected vertices to reduce artifacts."""
        if not self.detector.penetrating_vertices:
            return
        
        mesh = self.detector.mesh_obj.data
        
        bpy.context.view_layer.objects.active = self.detector.mesh_obj
        bpy.ops.object.mode_set(mode='EDIT')
        
        bm = bmesh.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        
        # Calculate smooth positions for penetrating vertices
        smooth_positions = {}
        
        for vert_idx in self.detector.penetrating_vertices:
            if vert_idx < len(bm.verts):
                vertex = bm.verts[vert_idx]
                neighbors = []
                
                # Get connected vertices
                for edge in vertex.link_edges:
                    other_vert = edge.other_vert(vertex)
                    neighbors.append(other_vert.co)
                
                if neighbors:
                    # Calculate average position
                    avg_pos = sum(neighbors, Vector()) / len(neighbors)
                    smooth_positions[vert_idx] = vertex.co.lerp(avg_pos, smooth_factor)
        
        # Apply smooth positions
        for vert_idx, smooth_pos in smooth_positions.items():
            if vert_idx < len(bm.verts):
                bm.verts[vert_idx].co = smooth_pos
        
        bmesh.update_edit_mesh(mesh)
        bpy.ops.object.mode_set(mode='OBJECT')


class SelfPenetrationAvoidance:
    """Main class for self-penetration avoidance system."""
    
    def __init__(self, mesh_obj: bpy.types.Object, config: Optional[Dict] = None):
        """
        Initialize the self-penetration avoidance system.
        
        Args:
            mesh_obj: Blender mesh object
            config: Configuration dictionary with parameters
        """
        self.mesh_obj = mesh_obj
        self.config = config or {}
        
        # Default configuration
        default_config = {
            'detection_threshold': 0.001,
            'correction_strength': 0.5,
            'max_iterations': 3,
            'smooth_factor': 0.3,
            'enable_smoothing': True
        }
        
        # Merge with user config
        for key, value in default_config.items():
            if key not in self.config:
                self.config[key] = value
        
        # Initialize detector and corrector
        self.detector = SelfPenetrationDetector(
            mesh_obj, 
            threshold=self.config['detection_threshold']
        )
        self.corrector = SelfPenetrationCorrector(
            self.detector,
            correction_strength=self.config['correction_strength']
        )
    
    def process(self) -> Dict[str, int]:
        """
        Process the mesh to detect and correct self-penetrations.
        
        Returns:
            Dictionary with processing results
        """
        # Initial detection
        initial_penetrations = self.detector.detect_penetration()
        initial_count = len(initial_penetrations)
        
        if initial_count == 0:
            return {
                'initial_penetrations': 0,
                'corrected_penetrations': 0,
                'final_penetrations': 0,
                'success': True
            }
        
        # Apply corrections
        corrected_count = self.corrector.correct_penetrations(
            iterations=self.config['max_iterations']
        )
        
        # Apply smoothing if enabled
        if self.config['enable_smoothing']:
            self.corrector.smooth_corrected_vertices(
                smooth_factor=self.config['smooth_factor']
            )
        
        # Final detection to verify results
        final_penetrations = self.detector.detect_penetration()
        final_count = len(final_penetrations)
        
        return {
            'initial_penetrations': initial_count,
            'corrected_penetrations': corrected_count,
            'final_penetrations': final_count,
            'success': final_count < initial_count
        }


# Blender operator for UI integration
class MESH_OT_fix_self_penetration(bpy.types.Operator):
    """Fix self-penetration in selected mesh"""
    bl_idname = "mesh.fix_self_penetration"
    bl_label = "Fix Self Penetration"
    bl_options = {'REGISTER', 'UNDO'}
    
    threshold: bpy.props.FloatProperty(
        name="Detection Threshold",
        description="Distance threshold for penetration detection",
        default=0.001,
        min=0.0001,
        max=0.1
    )
    
    strength: bpy.props.FloatProperty(
        name="Correction Strength",
        description="Strength of penetration correction",
        default=0.5,
        min=0.1,
        max=1.0
    )
    
    iterations: bpy.props.IntProperty(
        name="Iterations",
        description="Number of correction iterations",
        default=3,
        min=1,
        max=10
    )
    
    enable_smoothing: bpy.props.BoolProperty(
        name="Enable Smoothing",
        description="Apply smoothing to corrected vertices",
        default=True
    )
    
    def execute(self, context):
        """Execute the operator."""
        if not context.active_object or context.active_object.type != 'MESH':
            self.report({'ERROR'}, "Please select a mesh object")
            return {'CANCELLED'}
        
        mesh_obj = context.active_object
        
        config = {
            'detection_threshold': self.threshold,
            'correction_strength': self.strength,
            'max_iterations': self.iterations,
            'smooth_factor': 0.3,
            'enable_smoothing': self.enable_smoothing
        }
        
        # Process the mesh
        avoidance_system = SelfPenetrationAvoidance(mesh_obj, config)
        results = avoidance_system.process()
        
        # Report results
        if results['success']:
            self.report({'INFO'}, 
                f"Fixed {results['initial_penetrations']} penetrations, "
                f"{results['final_penetrations']} remaining")
        else:
            self.report({'WARNING'}, 
                f"Could not fix all penetrations. {results['final_penetrations']} remaining")
        
        return {'FINISHED'}


# Panel for UI
class MESH_PT_self_penetration_panel(bpy.types.Panel):
    """Panel for self-penetration tools"""
    bl_label = "Self Penetration"
    bl_idname = "MESH_PT_self_penetration"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "CharMorph"
    bl_context = "mesh_edit"
    
    def draw(self, context):
        layout = self.layout
        
        col = layout.column(align=True)
        col.operator("mesh.fix_self_penetration", text="Fix Self Penetration")


# Registration
classes = [
    MESH_OT_fix_self_penetration,
    MESH_PT_self_penetration_panel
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
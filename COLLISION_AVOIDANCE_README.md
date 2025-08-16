# Self-Penetration Avoidance System

This system provides automatic detection and correction of mesh self-penetrations in CharMorph-Vitruvian characters, particularly useful when applying extreme morphs or during animation.

## Features

- **Automatic Detection**: Uses BVH trees for efficient collision detection
- **Smart Correction**: Adjusts vertex positions to resolve penetrations while preserving mesh quality
- **Real-time Processing**: Optional real-time collision checking during animation
- **Zone-based Protection**: Focuses on common problem areas (arms-torso, legs-torso, etc.)
- **Morph Constraints**: Prevents dangerous morph combinations that cause penetrations
- **Blender Integration**: Seamless integration with Blender's UI and CharMorph workflow

## Installation

1. Place the following files in your CharMorph-Vitruvian directory:
   - `self_penetration_avoidance.py`
   - `charmorph_collision_integration.py`
   - `collision_config.yaml`

2. In Blender, run the scripts or add them to your addon path:
   ```python
   import sys
   sys.path.append("/path/to/CharMorph-Vitruvian")
   
   import self_penetration_avoidance
   import charmorph_collision_integration
   
   self_penetration_avoidance.register()
   charmorph_collision_integration.register()
   ```

## Usage

### Basic Usage

1. **Select your CharMorph character** mesh object
2. **Open the CharMorph panel** in the 3D viewport (N-panel)
3. **Find the "Collision Avoidance" section**
4. **Click "Enable Collision Avoidance"** to activate the system
5. **Click "Check & Fix Collisions"** to process the current mesh

### Configuration

The system can be configured through the `collision_config.yaml` file:

```yaml
collision_avoidance:
  detection:
    threshold: 0.002  # Adjust sensitivity
  correction:
    strength: 0.3     # Correction intensity
    max_iterations: 3 # Number of correction passes
```

### Real-time Mode

For real-time collision checking during animation:

1. Enable "Real-time Checking" when activating collision avoidance
2. The system will automatically check and fix penetrations during playback
3. Adjust `frame_skip` in config to balance performance vs. accuracy

## API Usage

### Basic Python API

```python
from self_penetration_avoidance import SelfPenetrationAvoidance

# Get your mesh object
mesh_obj = bpy.context.active_object

# Create avoidance system
avoidance = SelfPenetrationAvoidance(mesh_obj)

# Process mesh
results = avoidance.process()

print(f"Fixed {results['corrected_penetrations']} penetrations")
```

### Advanced Usage with CharMorph Integration

```python
from charmorph_collision_integration import CharMorphCollisionHandler

# Create collision handler
handler = CharMorphCollisionHandler(character_obj)

# Enable collision detection
handler.enable_collision_detection({
    'auto_fix_penetrations': True,
    'collision_threshold': 0.002
})

# Apply morphs with collision avoidance
morphs = {
    'Fat_Stomach': 0.8,
    'Muscle_Chest': 0.6
}
handler.apply_morphs_with_collision_avoidance(morphs)
```

## Collision Zones

The system defines several common collision zones:

1. **Arms-Torso**: Arms intersecting with chest/torso
2. **Legs-Torso**: Legs intersecting with pelvis/torso  
3. **Arms-Legs**: Arms intersecting with legs
4. **Facial Features**: Face/jaw/tongue intersections

Each zone has configurable:
- Detection threshold
- Priority level
- Correction strength
- Bone group mappings

## Morph Constraints

Some morphs are known to cause penetrations at high values:

```yaml
morph_constraints:
  "Fat_Stomach":
    max_safe_value: 0.8
    collision_zones: ["arms_torso"]
    
  "Chest_Breast_Size":
    max_safe_value: 0.85
    collision_zones: ["arms_torso"]
```

The system can automatically limit these morphs or provide warnings.

## Performance Considerations

- **BVH Tree Caching**: Trees are cached between operations for speed
- **Vertex Sampling**: Process subset of vertices for faster detection
- **Zone-based Processing**: Focus on problem areas only
- **Iteration Limits**: Prevent infinite correction loops

### Performance Settings

```yaml
performance:
  cache_bvh_tree: true
  max_vertices_per_chunk: 10000
  sampling_rate: 1.0  # 1.0 = check all vertices
```

## Troubleshooting

### Common Issues

1. **"No penetrations detected" but mesh looks wrong**
   - Increase detection threshold
   - Check if mesh has non-manifold geometry
   - Verify mesh normals are correct

2. **Corrections too aggressive/destructive**
   - Reduce correction strength (0.1-0.3)
   - Enable smoothing
   - Reduce max iterations

3. **Performance too slow**
   - Reduce sampling rate
   - Disable real-time checking
   - Increase frame skip rate

### Debug Mode

Enable debug mode in config:

```yaml
debug:
  enabled: true
  visualize_penetrations: true
  log_corrections: true
```

This will:
- Add debug objects at penetration points
- Log all correction operations
- Show performance statistics

## Integration with CharMorph

The system integrates with CharMorph through:

1. **Morph Hooks**: Automatically check collisions when morphs are applied
2. **UI Integration**: Collision controls in CharMorph panel
3. **Preset Integration**: Save collision settings with character presets
4. **Animation Support**: Work with CharMorph's animation features

## Technical Details

### Detection Algorithm

1. **BVH Tree Construction**: Build spatial acceleration structure from mesh faces
2. **Ray Casting**: Cast rays from vertices in normal directions
3. **Distance Analysis**: Identify vertices closer than threshold to surfaces
4. **Zone Classification**: Categorize penetrations by anatomical zones

### Correction Algorithm

1. **Vector Calculation**: Compute correction vectors from penetration points
2. **Strength Application**: Apply corrections at specified strength
3. **Neighbor Smoothing**: Smooth corrected vertices with neighbors
4. **Iteration**: Repeat until convergence or max iterations reached

### Memory Usage

- BVH trees: ~10-50MB for typical character meshes
- Vertex data: ~1-5MB for processing buffers  
- Configuration: <1MB for all settings

## Contributing

To extend the system:

1. **Add new collision zones** in `collision_config.yaml`
2. **Create custom morph constraints** for new morphs
3. **Implement new detection algorithms** in `SelfPenetrationDetector`
4. **Add UI panels** for specific workflows

## License

This collision avoidance system is released under the same CC0 license as CharMorph-Vitruvian, making it free for all uses including commercial applications.

## Credits

- Collision detection algorithms based on Blender's BVHTree implementation
- Integration design inspired by Rigify's constraint system
- UI patterns follow CharMorph's existing interface conventions
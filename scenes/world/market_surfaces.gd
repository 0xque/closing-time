extends Node3D

const INTERIOR_WALLS := preload("res://assets/models/market_surfaces/interior_walls.glb")
const SALES_FLOOR := preload("res://assets/models/market_surfaces/sales_floor.glb")
const STAFF_FLOOR := preload("res://assets/models/market_surfaces/staff_floor.glb")
const SIDE_MASONRY := preload("res://assets/models/market_surfaces/side_masonry.glb")
const SHUTTER := preload("res://assets/models/market_surfaces/loading_shutter.glb")
const BOLLARD := preload("res://assets/models/market_surfaces/bollard.glb")
const WHEEL_STOP := preload("res://assets/models/market_surfaces/wheel_stop.glb")
const SCRAPER := preload("res://assets/models/market_surfaces/entry_scraper.glb")
const COFFEE := preload("res://assets/models/market_surfaces/coffee_face.glb")

func _ready() -> void:
	_mount(INTERIOR_WALLS, Vector3.ZERO)
	_mount(SALES_FLOOR, Vector3(-9, .003, -6))
	_mount(STAFF_FLOOR, Vector3(3.5, .003, -6))
	_mount(SIDE_MASONRY, Vector3(9.114, 0, 0), PI / 2)
	_mount(SHUTTER, Vector3(9.117, -.020, 2.1), PI / 2)
	_mount(SCRAPER, Vector3(1.7, .001, 6.91))
	_mount(COFFEE, Vector3(-7.59, 2.152, 6.264))
	for z in [.70, 3.50]:
		_mount(BOLLARD, Vector3(9.34, -.02, z))
	for x in [-5.5, -2.5, .5]:
		_mount(WHEEL_STOP, Vector3(x, -.105, 9.65))

func _mount(scene: PackedScene, at: Vector3, yaw := 0.0) -> void:
	var instance := scene.instantiate() as Node3D
	instance.position = at
	instance.rotation.y = yaw
	add_child(instance)
	for mesh in instance.find_children("*", "MeshInstance3D", true, false):
		mesh.add_to_group("authored_materials")
		# These render faces sit against existing architecture and do not need a second caster.
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if scene == INTERIOR_WALLS:
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			for surface in mesh.mesh.get_surface_count():
				var finish := mesh.mesh.surface_get_material(surface) as StandardMaterial3D
				finish.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

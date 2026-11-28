extends Node3D
## Visual fixtures. The market, checkout and endcaps own collision and interaction.
const CoolerAisle := preload("res://scenes/world/cooler_aisle.gd")
const ATLAS := preload("res://assets/models/market_fixtures/market_fixture_atlas.png")
const COUNTER := preload("res://assets/models/market_fixtures/lane_counter.glb")
const TILL := preload("res://assets/models/market_fixtures/till_drawer.glb")
const EMPTY_BAY := preload("res://assets/models/market_fixtures/gondola_bay.glb")
const STOCKED_BAY := preload("res://assets/models/market_fixtures/gondola_stocked.glb")
const PACKS := {
	"oats": preload("res://assets/models/market_fixtures/ridge_oats.glb"),
	"soup": preload("res://assets/models/market_fixtures/harvest_soup.glb"),
	"chips": preload("res://assets/models/market_fixtures/kettle_chips.glb"),
}
const AISLE_X := [-6.0, -3.0, 0.0]
const BAY_Z := [-2.7375, -1.5125, -0.2875, 0.9375]
# Rear to front. A partially stocked bay uses the empty shell and the placements below.
const FULL_BAYS := [[0, 2, 3], [1], [0, 3]]
const PARTIAL_BAYS := {
	Vector2i(0, 1): [["chips", Vector3(0.27, 0.989, -0.27)], ["chips", Vector3(0.27, 0.989, -0.08)],
		["oats", Vector3(-0.26, 0.193, 0.23)], ["oats", Vector3(-0.26, 0.193, 0.44)]],
	Vector2i(1, 0): [["soup", Vector3(-0.29, 0.583, -0.33)], ["soup", Vector3(-0.29, 0.583, -0.21)],
		["soup", Vector3(-0.29, 0.583, -0.09)], ["soup", Vector3(0.29, 0.583, 0.22)]],
	Vector2i(1, 3): [["oats", Vector3(-0.25, 1.395, -0.32)], ["oats", Vector3(-0.25, 1.395, -0.11)],
		["chips", Vector3(-0.26, 0.989, 0.29)], ["chips", Vector3(0.26, 0.989, -0.29)],
		["chips", Vector3(0.26, 0.989, -0.10)]],
	Vector2i(2, 2): [["soup", Vector3(0.29, 0.583, 0.02)], ["soup", Vector3(0.29, 0.583, 0.14)],
		["soup", Vector3(0.29, 0.583, 0.26)], ["oats", Vector3(-0.24, 1.395, -0.28)]],
}

func _ready() -> void:
	name = "MarketFixtures"
	var lane := COUNTER.instantiate() as Node3D
	var surface := _mesh_in(lane).mesh.surface_get_material(0) as StandardMaterial3D
	var paint := surface.duplicate() as StandardMaterial3D
	paint.albedo_texture = ATLAS
	paint.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_place(lane, "LaneCounter", Vector3(-6, 0, 4.25), paint)
	_place(TILL.instantiate() as Node3D, "TillDrawer", Vector3(-5.8, 0.955, 4.33), paint)

	var pack_meshes := {}
	for kind in PACKS:
		var pack: Node = PACKS[kind].instantiate()
		pack_meshes[kind] = _mesh_in(pack).mesh
		pack.free()

	var stock_poses := {}
	for row in AISLE_X.size():
		for slot in BAY_Z.size():
			var at := Vector3(AISLE_X[row], 0, BAY_Z[slot])
			var full: bool = slot in FULL_BAYS[row]
			var bay := (STOCKED_BAY if full else EMPTY_BAY).instantiate() as Node3D
			if full:
				var body := _mesh_in(bay)
				var bay_pose := Transform3D(Basis.IDENTITY, at) * body.transform
				for pack in body.get_children():
					_record_stock(stock_poses, pack.mesh, bay_pose * pack.transform)
					pack.free()
			for facing in PARTIAL_BAYS.get(Vector2i(row, slot), []):
				var offset: Vector3 = facing[1]
				var yaw := signf(offset.x) * PI / 2.0
				_record_stock(stock_poses, pack_meshes[facing[0]], Transform3D(Basis(Vector3.UP, yaw), at + offset))
			_place(bay, "Aisle%dBay%d" % [row + 1, slot + 1], at, paint)

	for mesh in stock_poses:
		var stock := CoolerAisle.batch("ShelfStock", mesh, stock_poses[mesh])
		stock.material_override = paint
		stock.add_to_group("authored_materials")
		add_child(stock, true)

func _mesh_in(model: Node) -> MeshInstance3D:
	return model.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D

func _place(model: Node3D, label: String, at: Vector3, paint: StandardMaterial3D) -> void:
	model.name = label
	model.position = at
	var body := _mesh_in(model)
	body.material_override = paint
	body.add_to_group("authored_materials")
	add_child(model)

func _record_stock(stock_poses: Dictionary, mesh: Mesh, pose: Transform3D) -> void:
	if not stock_poses.has(mesh):
		var poses: Array[Transform3D] = []
		stock_poses[mesh] = poses
	stock_poses[mesh].append(pose)

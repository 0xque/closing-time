extends SceneTree

const APARTMENT := "res://scenes/apartment/apartment.tscn"
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	change_scene_to_file(APARTMENT)
	await scene_changed
	for spec in [
		["Painted plaster", 512, true], ["Woven apartment carpet", 512, false],
		["Patterned bedside rug", 384, false],
	]:
		var object := current_scene.get_node_or_null(spec[0]) as MeshInstance3D
		check(is_instance_valid(object), "Mesh exists for " + str(spec[0]))
		if not is_instance_valid(object):
			continue
		var material := object.get_active_material(0) as StandardMaterial3D
		var tex := material.albedo_texture
		check(tex.get_size() == Vector2(spec[1], spec[1]), "Distinct authored material at target resolution")
		check(material.texture_filter == BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC,
			"Apartment surfaces use stable linear mip filtering")
		var image := tex.get_image()
		if image.is_compressed():
			image.decompress()
		var c := image.get_pixel(int(spec[1]) / 2, int(spec[1]) / 2)
		if spec[2]:
			check(c.g >= c.r and c.b + .1 > c.r, "Plaster is neutral, not amber wood")
		else:
			check(c.g > c.r, "Textiles are not timber hues")
	check(current_scene.has_node("Enamel radiator"), "Radiator is authored as scene geometry")
	print("APARTMENT FINISH: %d failures" % failures)
	quit(failures)

func check(value: bool, label: String) -> void:
	if not value:
		failures += 1
		printerr(label)

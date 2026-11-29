extends SceneTree

var failures := PackedStringArray()

func check(ok: bool, message: String) -> void:
	if not ok:
		failures.append(message)
		printerr("FAIL ", message)

func _initialize() -> void:
	call_deferred("run")

func unpack(path: String) -> Array:
	var packed := load(path) as PackedScene
	var actor := packed.instantiate()
	root.add_child(actor)
	var rigs := actor.find_children("*", "Skeleton3D", true, false)
	var players := actor.find_children("*", "AnimationPlayer", true, false)
	check(rigs.size() == 1 and players.size() == 1, path + " scene structure")
	return [actor, rigs[0], players[0]]

func run() -> void:
	var original := unpack("res://assets/models/characters/original/jamie_lod0.glb")
	var base: Skeleton3D = original[1]
	var reference: AnimationPlayer = original[2]
	for id in ["mara", "ben"]:
		var imported := unpack("res://%s.glb" % id)
		var rig: Skeleton3D = imported[1]
		var player: AnimationPlayer = imported[2]
		check(rig.get_bone_count() == 17, id + " bone count")
		for i in rig.get_bone_count():
			check(rig.get_bone_name(i) == base.get_bone_name(i) and rig.get_bone_parent(i) == base.get_bone_parent(i), id + " joints")
			check(rig.get_bone_rest(i).is_equal_approx(base.get_bone_rest(i)), id + " pivot")
		var meshes: Array = imported[0].find_children("*", "MeshInstance3D", true, false)
		check(meshes.size() == 1 and meshes[0].skin != null and meshes[0].get_node(meshes[0].skeleton) == rig, id + " bound mesh")
		var material: StandardMaterial3D = meshes[0].mesh.surface_get_material(0)
		print(id, " atlas=", material.albedo_texture.get_size(), " filter=", material.texture_filter)
		check(material.texture_filter == BaseMaterial3D.TEXTURE_FILTER_NEAREST, id + " nearest")
		check(player.get_animation_list() == reference.get_animation_list(), id + " names")
		for clip in player.get_animation_list():
			reference.play(clip)
			player.play(clip)
			var initial := []
			var delta := 0.0
			for fraction in [0.0, 0.25, 0.50, 0.75]:
				var at := player.current_animation_length * float(fraction)
				player.seek(at, true)
				reference.seek(at, true)
				player.advance(0)
				reference.advance(0)
				for i in rig.get_bone_count():
					var pose := rig.get_bone_global_pose(i)
					check(pose.is_equal_approx(base.get_bone_global_pose(i)), id + "/" + clip + " pose")
					if fraction == 0.0:
						initial.append(pose.origin)
					else:
						delta = maxf(delta, pose.origin.distance_to(initial[i]))
			if clip in ["Idle", "Walk", "Pay", "Scan", "Reach"]:
				print(id, " ", clip, " duration_s=", player.current_animation_length, " max_joint_travel_m=", delta)
				check(delta > 0.0001, id + "/" + clip + " motion")
		imported[0].free()
	original[0].free()
	print("CAST PROOF failures=", failures.size())
	quit(0 if failures.is_empty() else 1)

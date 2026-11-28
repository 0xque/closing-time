extends SceneTree
## Capture the live closing desk with the player's own lens and the market lighting.

func _initialize() -> void:
	call_deferred("_capture")

func _capture() -> void:
	if DisplayServer.get_name() == "headless" or OS.get_cmdline_user_args().is_empty():
		printerr("Supply a render display and an output PNG path after --")
		quit(1)
		return
	change_scene_to_file("res://scenes/world/market_root.tscn")
	await scene_changed
	var market := current_scene
	var game: Gameplay = market.gameplay
	game.persist_saves = false
	var progress := ChapterProgress.new()
	progress.load_content()
	while progress.current_id() != "closing":
		for id in progress.chapters[progress.index].required:
			progress.record(id)
		progress.advance()
	game.begin_production(progress.snapshot())
	var player := game.player
	player.enabled = false
	player.global_position = Vector3(7.13, 0, -4.49)
	player.rotation = Vector3.ZERO
	player.camera.look_at(Vector3(7.27,.82,-5.24))
	for frame in 12:
		await process_frame
	await RenderingServer.frame_post_draw
	var path := OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	var result := root.get_texture().get_image().save_png(path)
	print("Office eye ", player.camera.global_position, " PNG ", error_string(result), " ", path)
	await market.finish_run(0 if result == OK else 1)

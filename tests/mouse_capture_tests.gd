extends SceneTree
var failures := 0

func _initialize() -> void:
	call_deferred("run")

func check(ok: bool,label: String) -> void:
	if not ok:
		failures += 1
		push_error(label)
	else:
		print("MOUSE CAPTURE TEST PASS: ",label)

func _settle() -> void:
	for i in range(4):
		await process_frame

func _key(code: Key, pressed: bool, echo := false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	event.echo = echo
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func _tap(code: Key) -> void:
	_key(code, true)
	_key(code, false)

func _pause_visible(scene: Node) -> bool:
	var menu := scene.get_node_or_null("OpeningPause") as CanvasLayer
	return menu != null and menu.visible

func _resume_focused(scene: Node) -> bool:
	var menu := scene.get_node_or_null("OpeningPause") as CanvasLayer
	if menu == null:
		return false
	var resume := menu.find_child("Resume", true, false) as Button
	return resume != null and resume.is_visible_in_tree() and resume.has_focus()

func _resume_inset(scene: Node) -> bool:
	var menu := scene.get_node_or_null("OpeningPause")
	if menu == null:
		return false
	var resume := menu.find_child("Resume", true, false) as Button
	if resume == null:
		return false
	var viewport_width: float = root.get_visible_rect().size.x
	var left: float = resume.get_global_rect().position.x
	return viewport_width > 0.0 and left >= 0.08 * viewport_width and left <= 0.14 * viewport_width

func _check_apartment_pause(apartment: Node) -> void:
	_key(KEY_ESCAPE, true)
	check(not is_instance_valid(apartment.prologue) and not paused and not _pause_visible(apartment),
		"one Escape skips the prologue without pausing")
	_key(KEY_ESCAPE, true, true)
	check(not paused, "repeating the skip key leaves the apartment playable")
	_key(KEY_ESCAPE, false)
	await _look(apartment.player,"centered motion reaches apartment player")
	var player: CharacterBody3D = apartment.player
	var initial := player.position
	_key(KEY_W, true)
	for frame in range(12):
		await physics_frame
	check(player.position.distance_to(initial) > .15, "held W walks in the apartment")
	var save := FileAccess.get_file_as_string(OpeningCheckpoint.PATH)
	_key(KEY_ESCAPE, true)
	check(paused and _pause_visible(apartment) and _resume_focused(apartment)
		and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE,
		"next Escape displays the apartment pause menu with Resume focused")
	check(_resume_inset(apartment), "Resume is inset from the apartment viewport edge")
	_key(KEY_ESCAPE, true, true)
	_key(KEY_ESCAPE, false)
	var stopped := player.position
	for frame in range(12):
		await physics_frame
	check(paused and Input.is_physical_key_pressed(KEY_W) and player.position == stopped,
		"apartment stays still with W held after Escape repeats")
	_tap(KEY_ESCAPE)
	check(not paused and not _pause_visible(apartment), "Escape resumes apartment play")
	if DisplayServer.get_name() != "headless":
		check(Input.mouse_mode == Input.MOUSE_MODE_CAPTURED, "apartment resume restores capture")
	for frame in range(12):
		await physics_frame
	_key(KEY_W, false)
	check(player.position.distance_to(stopped) > .15, "apartment movement resumes")
	check(not save.is_empty() and save == FileAccess.get_file_as_string(OpeningCheckpoint.PATH),
		"apartment pause leaves its checkpoint byte-for-byte intact")

func _check_road_pause(road: Node) -> void:
	_key(KEY_W, true)
	await _settle()
	check(road.travelled > 0.0 and road.engine.playing, "Route 9 begins driving with the engine playing")
	var save := FileAccess.get_file_as_string(OpeningCheckpoint.PATH)
	_tap(KEY_ESCAPE)
	check(paused and _pause_visible(road) and _resume_focused(road)
		and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE,
		"Escape displays the Route 9 pause menu with Resume focused")
	check(_resume_inset(road), "Resume is inset from the Route 9 viewport edge")
	if not paused:
		_key(KEY_W, false)
		return
	var stopped: float = road.travelled
	var speed: float = road.speed
	var wiper_clock: float = road.wiper_clock
	_tap(KEY_R)
	_tap(KEY_T)
	await _settle()
	check(Input.is_physical_key_pressed(KEY_W) and road.travelled == stopped and road.speed == speed
		and road.wiper_clock == wiper_clock and not road.radio_on and road.wipers_on and road.engine.stream_paused,
		"paused driving, wipers, radio controls and engine playback stay frozen with W held")
	_tap(KEY_ENTER)
	check(not paused and not _pause_visible(road) and current_scene == road
		and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE and not road.engine.stream_paused,
		"Enter activates Resume without skipping the drive, restores audio and leaves the cursor visible")
	await _settle()
	_key(KEY_W, false)
	check(road.travelled > stopped, "Route 9 resumes from the same driving state")
	check(not save.is_empty() and save == FileAccess.get_file_as_string(OpeningCheckpoint.PATH),
		"Route 9 pause leaves its checkpoint byte-for-byte intact")
	root.focus_exited.emit()
	check(paused and _pause_visible(road), "losing window focus pauses the drive")
	root.focus_entered.emit()
	check(paused, "regaining window focus keeps the drive paused until the player resumes")
	_tap(KEY_ESCAPE)
	check(not paused and not _pause_visible(road), "Escape resumes the drive after focus returns")

func _look(player: CharacterBody3D, label: String) -> void:
	player.require_mouse_capture = DisplayServer.get_name() != "headless"
	await _settle()
	var yaw: float = player.rotation.y
	var pitch: float = player.camera.rotation.x
	var motion := InputEventMouseMotion.new()
	motion.position = root.get_visible_rect().size / 2.0
	motion.global_position = motion.position
	motion.relative = Vector2(50,25)
	Input.parse_input_event(motion)
	await _settle()
	var k: float = player.sensitivity
	check(absf(player.rotation.y - (yaw - .1*k)) < .005 and absf(player.camera.rotation.x - (pitch - .05*k)) < .005,label)

func run() -> void:
	create_timer(45.0).timeout.connect(func(): printerr("Opening input test timed out"); quit(1))
	change_scene_to_file("res://scenes/world/market_root.tscn")
	await scene_changed
	await _settle()
	var market = current_scene
	check(market.gameplay.flow.mode == "title","game opens on title")
	_tap(KEY_ENTER)
	await scene_changed
	await _settle()
	var apartment = current_scene
	check(apartment.scene_file_path.ends_with("apartment.tscn"),"New Game loads apartment")
	check(is_instance_valid(apartment.prologue),"new game displays the prologue")
	await _check_apartment_pause(apartment)
	apartment._use("apartment_exit")
	check(not apartment.leaving,"apartment exit requires preparation")
	for id in ["shift_read","keys_taken","vest_taken"]:
		apartment._use(id)
	apartment._use("apartment_exit")
	await scene_changed
	await _settle()
	var route = current_scene
	check(route.scene_file_path.ends_with("route9.tscn"),"apartment leads to Route 9")
	await _check_road_pause(route)
	_tap(KEY_ENTER)
	await scene_changed
	await _settle()
	market = current_scene
	check(market.gameplay.director.production != null,"road leads to production market")
	check(market.gameplay.director.production.progress.current_id() == "handover","market begins at handover")
	await _look(market.player,"centered motion reaches market player")
	print("MOUSE CAPTURE TESTS COMPLETE failures=",failures)
	await market.finish_run(1 if failures else 0)

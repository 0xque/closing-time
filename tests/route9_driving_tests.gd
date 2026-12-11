extends SceneTree

const ROUTE := "res://scenes/route9/route9.tscn"
const MARKET := "res://scenes/world/market_root.tscn"
const LANE_LIMIT := 1.35
const PARK_DISTANCE := 430.0
const PARK_SPEED := 2.0
var failures := 0

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	create_timer(12.0, true, false, true).timeout.connect(func():
		printerr("Route 9 driving test timed out")
		quit(1))
	var progress := ChapterProgress.new()
	if not progress.load_content():
		printerr("Could not load story for Route 9")
		quit(1)
		return
	for id in progress.missing_required():
		progress.record(id)
	progress.advance()
	OpeningCheckpoint.resume(self, progress.snapshot())
	await scene_changed
	var route := current_scene
	if route == null or route.scene_file_path != ROUTE:
		printerr("Could not enter Route 9 from a valid checkpoint")
		quit(1)
		return

	root.size = Vector2i(640, 360)
	await _ticks(2)
	check(route.caption_label.get_global_rect().position.x >= 0.0
		and route.caption_label.get_global_rect().end.x <= root.get_visible_rect().size.x,
		"Driving captions fit the 640-pixel-wide viewport")

	_key(KEY_UP, true)
	await _ticks(111)
	var moving_speed: float = route.speed
	check(moving_speed > 7.0 and route.travelled > 6.0, "Up Arrow accelerates through the live Route 9 scene")
	_key(KEY_RIGHT, true)
	await _ticks(90)
	var right_edge: float = route.lateral
	check(right_edge >= 1.0 and right_edge <= LANE_LIMIT and route.wheel.rotation.z < -.4,
		"Right Arrow reaches and holds a bounded lane edge")
	_key(KEY_RIGHT, false)
	_key(KEY_LEFT, true)
	await _ticks(12)
	check(route.lateral < right_edge - .18 and route.wheel.rotation.z > 0.0,
		"Left Arrow immediately steers away from the right edge")
	await _ticks(52)
	_key(KEY_LEFT, false)
	check(route.lateral < -.65 and route.lateral >= -LANE_LIMIT,
		"Left Arrow crosses the lane without escaping the road")

	_key(KEY_UP, false)
	var initial_speed: float = route.speed
	await _ticks(30)
	var coast_drop: float = initial_speed - route.speed
	var neutral_lateral: float = route.lateral
	var brake_start: float = route.speed
	check(coast_drop > .65 and coast_drop < 3.0 and brake_start > 8.0,
		"Released accelerator coasts without abruptly stopping")
	_key(KEY_UP, true)
	_key(KEY_DOWN, true)
	await _ticks(30)
	check(brake_start - route.speed > coast_drop * 2.0 and absf(route.lateral - neutral_lateral) < .08,
		"Down Arrow brakes harder than coasting even if Up is held")
	_key(KEY_UP, false)
	_key(KEY_DOWN, false)

	route.travelled = 153.0
	_key(KEY_E, true)
	await _ticks(1)
	_key(KEY_E, false)
	route.travelled = 156.0
	await _ticks(4)
	check(route.caption_label.text.begins_with("Through traffic:"),
		"Read sign text stays visible after the car leaves the sign trigger")
	check(route.progress.events.has("bypass_sign") and "bypass_sign" in OpeningCheckpoint.read().events,
		"Read sign writes the opening checkpoint")

	route.travelled = PARK_DISTANCE
	route.speed = 9.0
	await _ticks(1)
	check(route.caption_label.text.begins_with("Brake"), "The arrival prompt tells a moving driver how to slow down")
	_key(KEY_E, true)
	await _ticks(1)
	_key(KEY_E, false)
	check(current_scene == route, "Parking input does not jump to handover at driving speed")
	_key(KEY_DOWN, true)
	await _ticks(42)
	_key(KEY_DOWN, false)
	check(route.speed <= PARK_SPEED and route.caption_label.text.begins_with("[E] Park"),
		"The arrival prompt switches when parking is available")
	_key(KEY_E, true)
	await _ticks(4)
	_key(KEY_E, false)
	await physics_frame
	check(current_scene.scene_file_path == MARKET and current_scene.gameplay.director.production != null and current_scene.gameplay.director.production.progress.current_id() == "handover",
		"Braking and parking with the keyboard starts the actual market handover")

	print("ROUTE 9 DRIVING TESTS COMPLETE failures=", failures)
	if current_scene.has_method("finish_run"):
		await current_scene.finish_run(0 if failures == 0 else 1)
	else:
		quit(0 if failures == 0 else 1)

func _ticks(count: int) -> void:
	for i in count:
		await physics_frame

func _key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)

func check(condition: bool, label: String) -> void:
	if condition:
		print("PASS ", label)
	else:
		failures += 1
		printerr("FAIL ", label)

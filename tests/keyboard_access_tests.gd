extends SceneTree

const MAIN := "res://scenes/world/market_root.tscn"
const APARTMENT := "res://scenes/apartment/apartment.tscn"
var passed := 0
var failed := 0

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, label: String) -> void:
	if ok:
		passed += 1
		print("KEYBOARD PASS ", label)
	else:
		failed += 1
		push_error("KEYBOARD FAIL "+label)

func _key(code: Key, pressed: bool, alt := false) -> void:
	var input := InputEventKey.new()
	input.keycode = code
	input.physical_keycode = code
	input.pressed = pressed
	input.alt_pressed = alt
	Input.parse_input_event(input)
	Input.flush_buffered_events()

func _tap(code: Key, alt := false) -> void:
	_key(code, true, alt)
	_key(code, false, alt)

func _hold(code: Key, count := 14) -> void:
	_key(code, true)
	for frame in range(count):
		await physics_frame
	_key(code, false)

func _frames(count := 4) -> void:
	for frame in range(count):
		await process_frame

func _focus() -> String:
	var control := root.gui_get_focus_owner()
	return str(control.name) if control != null else ""

func _run() -> void:
	change_scene_to_file(MAIN)
	await _frames()
	var market := current_scene
	_check(market.gameplay.flow.mode == "title" and _focus() == "Btn_start", "title opens with New Game focused")
	_tap(KEY_UP)
	_check(_focus() == "Btn_quit", "Up wraps to the last title button")
	_tap(KEY_DOWN)
	_check(_focus() == "Btn_start", "Down wraps to the first title button")
	_tap(KEY_END)
	_check(_focus() == "Btn_quit", "End focuses final title button")
	_tap(KEY_HOME)
	_check(_focus() == "Btn_start", "Home focuses first title button")
	_tap(KEY_ENTER)
	await _frames()
	var apartment := current_scene
	_check(apartment.scene_file_path == APARTMENT and is_instance_valid(apartment.prologue), "Enter starts New Game and loads prologue")
	var opening_yaw: float = apartment.player.rotation.y
	await _hold(KEY_RIGHT)
	_check(is_equal_approx(opening_yaw, apartment.player.rotation.y), "prologue reserves input")
	_tap(KEY_ESCAPE)
	await _frames()
	_check(not is_instance_valid(apartment.prologue), "Escape skips prologue without a mouse")
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	await _hold(KEY_LEFT)
	_check(apartment.player.keyboard_navigation and apartment.player.rotation.y > opening_yaw + .15, "Left turns the apartment camera with pointer unlocked")
	var start_pos: Vector3 = apartment.player.position
	await _hold(KEY_W)
	_check(apartment.player.position.distance_to(start_pos) > .15, "W moves in keyboard navigation with pointer unlocked")
	var start_pitch: float = apartment.player.camera.rotation.x
	await _hold(KEY_UP)
	_check(apartment.player.camera.rotation.x > start_pitch + .15, "Up raises the camera")
	_tap(KEY_ESCAPE)
	_check(paused and _focus() == "Resume", "pause focuses Resume")
	var paused_yaw: float = apartment.player.rotation.y
	await _hold(KEY_LEFT)
	_check(is_equal_approx(paused_yaw, apartment.player.rotation.y), "paused arrows do not move the camera")
	_tap(KEY_ENTER)
	await _frames()
	_check(not paused, "Enter resumes the apartment")
	change_scene_to_file(MAIN)
	await _frames()
	var game: Gameplay = current_scene.gameplay
	game.flow.hide_all()
	game.player.enabled = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_check(not game.hud.choices_visible(), "permanent hidden hint is not a dialogue choice")
	_tap(KEY_TAB, true)
	_check(not game.phone_ui.open, "Alt+Tab doesn't open the phone")
	_tap(KEY_TAB)
	_check(game.phone_ui.open, "Tab opens the phone")
	game.phone.deliver("keyboard_fixture", "Kay", "Are you still coming for breakfast?", "11:22")
	var initial_yaw: float = game.player.rotation.y
	var previous_thread := game.phone_ui.current_thread
	await _hold(KEY_RIGHT)
	_check(game.phone_ui.current_thread != previous_thread and is_equal_approx(initial_yaw, game.player.rotation.y), "phone reserves held arrows and switches thread")
	_tap(KEY_ENTER)
	_check(game.phone.has_delivered("reply_keyboard_fixture"), "Enter replies in the active thread")
	_tap(KEY_ESCAPE)
	_check(not game.phone_ui.open and game.flow.mode == "none" and not paused, "Escape closes phone without opening pause")
	await _hold(KEY_RIGHT)
	_check(game.player.rotation.y < initial_yaw - .15, "arrows return to the market camera after closing the phone")
	game.dialogue._conversations["keyboard_fixture"] = {
		"start":"intro", "nodes":{
			"intro":{"speaker":"Dina", "text":"Can you close up?", "choices":[
				{"text":"Yes", "set":{"keyboard_answer":"yes"}, "next":"end"},
				{"text":"Tell me more", "set":{"keyboard_answer":"ask"}, "next":"end"}]},
			"end":{"speaker":"Dina", "text":"Thanks."}}}
	game.dialogue.start("keyboard_fixture")
	_check(game.hud.choices_visible() and is_instance_valid(game.hud._choice_hint), "choices use a persistent hint")
	var dialogue_pitch: float = game.player.camera.rotation.x
	await _hold(KEY_DOWN)
	_check(game.hud._selected == 1 and is_equal_approx(dialogue_pitch, game.player.camera.rotation.x), "Down selects a reply without moving the camera")
	_tap(KEY_KP_ENTER)
	_check(game.dialogue.flags.get("keyboard_answer") == "ask" and not game.hud.choices_visible(), "numpad Enter confirms the highlighted reply")
	game.dialogue.start("keyboard_fixture")
	await _frames()
	_check(is_instance_valid(game.hud._choice_hint) and game.hud.choices_visible(), "reopening dialogue preserves the same hint")
	_tap(KEY_2)
	_check(game.dialogue.current_choices.is_empty(), "direct number-key choice still works")
	_tap(KEY_ENTER)
	_check(game.dialogue.is_active() and game.hud._speech.text == "Dina: Thanks.", "Enter advances to the next ordinary line")
	_tap(KEY_ENTER)
	_check(not game.dialogue.is_active(), "Enter finishes the last line")
	print("KEYBOARD TOTAL %d/%d" % [passed, passed + failed])
	quit(0 if failed == 0 else 1)

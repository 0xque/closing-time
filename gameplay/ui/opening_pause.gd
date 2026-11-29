extends CanvasLayer

var _capture_mouse: bool
var _watch_pointer_lock: bool
var _had_pointer_lock := false
var _resume_button: Button
var _browser_blur: JavaScriptObject

func _init(capture_mouse := false) -> void:
	name = "OpeningPause"
	layer = 30
	process_mode = Node.PROCESS_MODE_ALWAYS
	_capture_mouse = capture_mouse
	_watch_pointer_lock = capture_mouse and OS.has_feature("web")

func _ready() -> void:
	_build_menu()
	hide()
	set_process(_watch_pointer_lock)
	get_window().focus_exited.connect(_pause)
	if OS.has_feature("web"):
		# Godot forwards canvas focus. Its window blur handler only releases held inputs.
		_browser_blur = JavaScriptBridge.create_callback(func(_args: Array): _pause())
		JavaScriptBridge.get_interface("window").addEventListener("blur", _browser_blur)
	if not _capture_mouse:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif not _watch_pointer_lock:
		capture_pointer()

func _exit_tree() -> void:
	if _browser_blur != null:
		JavaScriptBridge.get_interface("window").removeEventListener("blur", _browser_blur)
	if visible:
		get_tree().paused = false

func _input(event: InputEvent) -> void:
	if event is InputEventKey and (event.keycode == KEY_ESCAPE or event.physical_keycode == KEY_ESCAPE):
		get_viewport().set_input_as_handled()
		if event.pressed and not event.echo:
			if visible:
				_resume(false)
			else:
				_pause()
	elif _watch_pointer_lock and not get_tree().paused and event is InputEventMouseButton and event.pressed \
			and event.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		get_viewport().set_input_as_handled()
		capture_pointer()

func _process(_delta: float) -> void:
	# The browser can release pointer lock without delivering Escape to the game.
	var locked := Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	if visible:
		if locked:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif _had_pointer_lock and not locked:
		_pause()
	else:
		_had_pointer_lock = locked

func capture_pointer() -> void:
	if DisplayServer.get_name() != "headless":
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _pause() -> void:
	if get_tree().paused:
		return
	_had_pointer_lock = false
	get_tree().paused = true
	show()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_resume_button.grab_focus()

func _resume(from_button := true) -> void:
	if not visible:
		return
	_resume_button.release_focus()
	hide()
	get_tree().paused = false
	# Escape does not grant browser activation. The button or a click in the room can lock again.
	if _capture_mouse and (from_button or not _watch_pointer_lock):
		capture_pointer()

func _build_menu() -> void:
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.86)
	add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var column := VBoxContainer.new()
	shade.add_child(column)
	# Explicit offsets are needed: changing anchors with their default
	# keep-position behavior silently cancels the intended left inset.
	column.set_anchor(SIDE_LEFT, 0.10, true)
	column.set_anchor(SIDE_RIGHT, 0.10, true)
	column.set_anchor(SIDE_TOP, 0.50, true)
	column.set_anchor(SIDE_BOTTOM, 0.50, true)
	column.offset_left = 0
	column.offset_right = 0
	column.offset_top = -110
	column.offset_bottom = 0
	column.add_theme_constant_override("separation", 14)
	var title := Label.new()
	title.text = "PAUSED"
	title.add_theme_font_override("font", FlowUI.FONT_FILE)
	title.add_theme_font_size_override("font_size", 42)
	title.add_theme_color_override("font_color", FlowUI.INK)
	column.add_child(title)
	_resume_button = Button.new()
	_resume_button.name = "Resume"
	_resume_button.text = "Resume"
	_resume_button.flat = true
	_resume_button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_resume_button.add_theme_font_override("font", FlowUI.FONT_FILE)
	_resume_button.add_theme_font_size_override("font_size", 26)
	_resume_button.add_theme_color_override("font_color", FlowUI.DIM)
	_resume_button.add_theme_color_override("font_focus_color", FlowUI.WARM)
	_resume_button.add_theme_color_override("font_hover_color", FlowUI.WARM)
	_resume_button.add_theme_color_override("font_pressed_color", FlowUI.WARM)
	_resume_button.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	_resume_button.pressed.connect(_resume)
	column.add_child(_resume_button)

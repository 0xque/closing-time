extends CharacterBody3D
## Temporary M1 inspection controller; gameplay team replaces this actor.
var camera: Camera3D
var enabled := true
var require_mouse_capture := true
var manage_mouse_capture := true
var head_bob := false
var sensitivity := 1.0
var toggle_sprint := false
## Keyboard looking can take over without browser pointer lock. Overlay owners
## can reserve the arrows without disabling the rest of the controller.
const KEYBOARD_LOOK_SPEED := 1.65
var keyboard_look_blocked := Callable()
var keyboard_navigation := false
var _running := false
var elapsed := 0.0

func _ready() -> void:
	name = "InspectionPlayer"
	var preferences := ConfigFile.new()
	if preferences.load("user://settings.cfg") == OK:
		toggle_sprint = bool(preferences.get_value("accessibility","toggle_sprint",false))
		head_bob = bool(preferences.get_value("view","bob",false))
		sensitivity = float(preferences.get_value("view","sensitivity",1.0))
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.24
	capsule.height = 1.76
	shape.shape = capsule
	shape.position.y = 0.88
	add_child(shape)
	camera = Camera3D.new()
	camera.name = "Eyes"
	camera.position.y = 1.62
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.fov = 75.0 # Fixed horizontal field of view.
	camera.near = 0.055
	add_child(camera)
	camera.current = true
	if manage_mouse_capture:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed:
		if enabled and toggle_sprint and not event.echo and event.physical_keycode == KEY_SHIFT:
			_running = not _running
		if manage_mouse_capture and event.keycode == KEY_ESCAPE:
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED else Input.MOUSE_MODE_CAPTURED
		if event.keycode == KEY_B and not event.echo:
			head_bob = not head_bob
	if manage_mouse_capture and event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if enabled and event is InputEventMouseMotion and (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED or not require_mouse_capture):
		rotate_y(-event.relative.x * 0.002 * sensitivity)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * 0.002 * sensitivity, -1.35, 1.35)

func _physics_process(delta: float) -> void:
	if not enabled:
		return
	var look := Vector2.ZERO
	if not keyboard_look_blocked.is_valid() or not keyboard_look_blocked.call():
		look = Vector2(
			float(Input.is_physical_key_pressed(KEY_RIGHT)) - float(Input.is_physical_key_pressed(KEY_LEFT)),
			float(Input.is_physical_key_pressed(KEY_UP)) - float(Input.is_physical_key_pressed(KEY_DOWN)))
	if look != Vector2.ZERO:
		keyboard_navigation = true
		look = look.limit_length()
		rotate_y(-look.x * KEYBOARD_LOOK_SPEED * delta)
		camera.rotation.x = clampf(camera.rotation.x + look.y * KEYBOARD_LOOK_SPEED * delta, -1.35, 1.35)
	var move := Vector2.ZERO
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED or not require_mouse_capture or keyboard_navigation:
		move = Vector2(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)), float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	var direction := global_basis * Vector3(move.x, 0, move.y).normalized()
	var running := _running if toggle_sprint else Input.is_physical_key_pressed(KEY_SHIFT)
	var speed := 2.8 if running else 1.9
	velocity.x = direction.x * speed
	velocity.z = direction.z * speed
	if not is_on_floor():
		velocity.y -= 18 * delta
	else:
		velocity.y = -0.1
	move_and_slide()
	elapsed += delta * move.length()
	camera.position.y = 1.62 + (sin(elapsed * 9) * 0.012 if head_bob else 0.0)

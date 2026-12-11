extends Node3D

const RetroEffect = preload("res://scenes/world/retro_effects.gd")
const OpeningPause = preload("res://gameplay/ui/opening_pause.gd")
const Progress = preload("res://gameplay/story/chapter_progress.gd")
const LENGTH := 460.0
const WagonArt = preload("res://scenes/opening/wagon_art.gd")
const RoadArt = preload("res://scenes/route9/route9_art.gd")
const DRIVER_EYE := Vector3(-.38,1.19,.10)
const DRIVER_PITCH := -.20
const CRUISE_SPEED := 16.0
const LANE_LIMIT := 1.35
const SIGN_READ_HOLD := 3.2
const PARK_DISTANCE := 430.0
const PARK_SPEED := 2.0
const WIPER_PARK := -.055
const WIPER_SWEEP := -1.18
var progress := Progress.new()
var travelled := 0.0
var speed := 0.0
var lateral := 0.0
var lateral_velocity := 0.0
var steer_visual := 0.0
var sign_read_remaining := 0.0
var radio_on := false
var wipers_on := true
var wiper_clock := 0.0
var finishing := false
var car: Node3D
var driver_camera: Camera3D
var wheel: Node3D
var wiper: Node3D
var speed_needle: Node3D
var windshield: ShaderMaterial
var status: Label
var caption_label: Label
var engine: AudioStreamPlayer
var skip: Button

func _ready() -> void:
	if not progress.load_content() or not progress.restore(get_tree().get_meta("closing_time_opening_preview", {})) or progress.current_id() != "route9":
		get_tree().change_scene_to_file.call_deferred("res://scenes/apartment/apartment.tscn")
		return
	progress.record("drive_started")
	OpeningCheckpoint.write(progress.snapshot())
	_build_road()
	_build_car()
	RetroEffect.install(self)
	_build_ui()
	_build_audio()
	add_child(OpeningPause.new())

func _physics_process(delta: float) -> void:
	if finishing or car == null:
		return
	var throttle := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)
	var brake := Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)
	var left := Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)
	var right := Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)
	_step_driving(delta, throttle, brake, float(right) - float(left))

func _step_driving(delta: float, throttle: bool, brake: bool, steer: float) -> void:
	var previous_speed := speed
	if brake:
		speed = move_toward(speed, 0.0, delta * 13.5)
	elif throttle:
		speed = move_toward(speed, CRUISE_SPEED, delta * lerpf(5.6, 2.55, speed / CRUISE_SPEED))
	else:
		# Coasting keeps momentum; S/Down is a deliberate, much quicker stop.
		speed = move_toward(speed, 0.0, delta * (2.65 + speed * .09))

	# At the lane edge only outward steering is attenuated. A correction
	# toward the road center stays responsive even after holding a turn.
	var room := LANE_LIMIT - lateral * signf(steer)
	var grip := lerpf(.32, 1.0, smoothstep(0.0, .56, room))
	var target_lateral_speed := steer * minf(speed * .30, 3.65) * grip
	lateral_velocity = lerpf(lateral_velocity, target_lateral_speed,
		1.0 - exp(-delta * (11.0 if steer != 0.0 else 16.0)))
	if speed < .05:
		lateral_velocity = 0.0
	var next_lateral := lateral + lateral_velocity * delta
	lateral = clampf(next_lateral, -LANE_LIMIT, LANE_LIMIT)
	if lateral != next_lateral:
		lateral_velocity = 0.0
	travelled = minf(LENGTH, travelled + (previous_speed + speed) * .5 * delta)

	var center := _center(travelled)
	var next := _center(travelled + 2.0)
	car.position = Vector3(center + lateral,0,-travelled)
	car.rotation.y = atan2(-(next-center),2.0) - atan2(lateral_velocity, maxf(6.0, speed)) * .28
	steer_visual = lerpf(steer_visual, steer, 1.0 - exp(-delta * 11.0))
	wheel.rotation.z = -steer_visual * .62
	var motion := smoothstep(0.0, 8.0, speed)
	driver_camera.rotation.z = lerpf(driver_camera.rotation.z, -steer_visual * motion * .016,
		1.0 - exp(-delta * 7.0))
	var pitch_target := DRIVER_PITCH - .012 if brake and previous_speed > .4 else DRIVER_PITCH
	driver_camera.rotation.x = lerpf(driver_camera.rotation.x, pitch_target, 1.0 - exp(-delta * 6.0))
	speed_needle.rotation.z = deg_to_rad(211.0 - speed * 2.237 * 4.0)
	wiper_clock = fposmod(wiper_clock+delta,3.2) if wipers_on else 0.0
	var sweep := .5-.5*cos(TAU*minf(wiper_clock/1.38,1.0))
	wiper.rotation.z = lerpf(WIPER_PARK,WIPER_SWEEP,sweep)
	engine.pitch_scale = lerpf(engine.pitch_scale, .72 + speed/25.0, 1.0 - exp(-delta * 6.0))
	sign_read_remaining = maxf(0.0, sign_read_remaining - delta)
	_update_instruments()
	if travelled >= LENGTH and speed <= .4:
		_arrive()

func _update_instruments() -> void:
	if travelled >= PARK_DISTANCE:
		caption_label.text = "[E] Park at Marlow’s" if speed <= PARK_SPEED else "Brake [S / ↓] to park at Marlow’s."
	elif sign_read_remaining > 0.0:
		caption_label.text = "Through traffic: use the new bypass."
	elif travelled >= 120.0 and travelled < 155.0 and not progress.events.has("bypass_sign"):
		caption_label.text = "The old road was quiet.   [E] Read the bypass sign"
	elif travelled >= 330.0 and travelled < 390.0:
		caption_label.text = "Marlow’s, at the end of the tree line."
	else:
		caption_label.text = "Local radio: light rain overnight." if radio_on else ""
	status.text = "ROUTE 9     10:52 PM\n%02d mph    %d m to Marlow’s" % [int(speed*2.237), int(LENGTH-travelled)]

func _unhandled_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.physical_keycode:
		KEY_ENTER, KEY_KP_ENTER:
			get_viewport().set_input_as_handled()
			_arrive()
		KEY_R:
			get_viewport().set_input_as_handled()
			radio_on = not radio_on
			if radio_on:
				progress.record("radio_tuned")
				OpeningCheckpoint.write(progress.snapshot())
		KEY_T:
			get_viewport().set_input_as_handled()
			wipers_on = not wipers_on
			windshield.set_shader_parameter("wipers_active",wipers_on)
		KEY_E:
			get_viewport().set_input_as_handled()
			if travelled >= 120.0 and travelled < 155.0:
				progress.record("bypass_sign")
				OpeningCheckpoint.write(progress.snapshot())
				sign_read_remaining = SIGN_READ_HOLD
				_update_instruments()
			elif travelled >= PARK_DISTANCE and speed <= PARK_SPEED:
				_arrive()

func _arrive() -> void:
	if finishing:
		return
	progress.record("market_arrived")
	if not progress.advance():
		return
	finishing = true
	OpeningCheckpoint.write(progress.snapshot())
	get_tree().set_meta("closing_time_opening_preview", progress.snapshot())
	get_tree().change_scene_to_file("res://scenes/world/market_root.tscn")

func _center(t: float) -> float:
	return sin(t*.012)*7.0 + sin(t*.025)*2.0

func _build_road() -> void:
	var road := RoadArt.new()
	road.name = "Route 9 roadside"
	add_child(road)
	road.build(_center)

func _build_car() -> void:
	car = Node3D.new()
	add_child(car)
	driver_camera = Camera3D.new()
	driver_camera.position = DRIVER_EYE
	driver_camera.rotation.x = DRIVER_PITCH
	driver_camera.fov = 75
	driver_camera.current = true
	car.add_child(driver_camera)
	var wagon := WagonArt.install(car)
	wheel = wagon.get_node("SteeringWheel")
	wheel.position.y += .025
	wheel.scale = Vector3(1.08,1.08,1.15)
	WagonArt.add_rearview_mirror(wagon)
	speed_needle = wagon.get_node("SpeedNeedle")
	windshield = ShaderMaterial.new()
	windshield.shader = preload("res://scenes/route9/windshield.gdshader")
	wagon.get_node("Windshield").material_override = windshield
	WagonArt.add_cabin_light(wagon)
	wiper = WagonArt.add_wiper(car)
	wiper.rotation.z = WIPER_PARK
	for x: float in [-.555,.555]:
		var light := SpotLight3D.new()
		light.name = "Left low beam" if x < 0.0 else "Right low beam"
		light.position = Vector3(x,.535,-2.34)
		light.rotation = Vector3(-.130 if x < 0.0 else -.107,x*.035,0.0)
		light.light_color = Color("#f4ca8a")
		light.light_energy = 6.4
		light.spot_range = 56.0 if x < 0.0 else 62.0
		light.spot_angle = 23.0
		light.spot_angle_attenuation = 1.32
		car.add_child(light)

func _build_ui() -> void:
	var canvas := CanvasLayer.new()
	add_child(canvas)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.add_child(root)
	status = Label.new()
	status.position = Vector2(24,24)
	status.add_theme_font_size_override("font_size",20)
	root.add_child(status)
	caption_label = Label.new()
	caption_label.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	caption_label.offset_left = 24
	caption_label.offset_right = -24
	caption_label.offset_top = -112
	caption_label.offset_bottom = -60
	caption_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	caption_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	caption_label.add_theme_font_size_override("font_size",21)
	root.add_child(caption_label)
	var controls := Label.new()
	controls.text = "WASD or ↑ ↓ ← → to drive\nR radio   T wipers"
	controls.position = Vector2(24,86)
	controls.add_theme_font_size_override("font_size",17)
	root.add_child(controls)
	skip = Button.new()
	skip.text = "Skip drive [Enter]"
	skip.position = Vector2(24,143)
	skip.pressed.connect(_arrive)
	root.add_child(skip)
	_update_instruments()

func _build_audio() -> void:
	engine = AudioStreamPlayer.new()
	var wav := AudioStreamWAV.new()
	var data := PackedByteArray()
	data.resize(22050*2)
	for i in range(22050):
		var t := float(i)/22050
		var value := sin(TAU*48*t)*.45+sin(TAU*96*t)*.16+sin(TAU*144*t)*.07
		data.encode_s16(i*2,int(value*12000))
	wav.data = data
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 22050
	wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
	wav.loop_end = 22050
	engine.stream = wav
	engine.volume_db = -18
	add_child(engine)
	engine.play()

func _exit_tree() -> void:
	if is_instance_valid(engine):
		engine.stop()
		engine.stream = null

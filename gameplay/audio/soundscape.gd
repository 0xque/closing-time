class_name Soundscape
extends Node3D
## Where you are, by ear: hard tile and a small-room reflection inside, rain on the lot that you hear through the
## glass and roof, louder in the open doorway and full once you step out, and your own steps on each surface.
const INTERIOR := AABB(Vector3(-9.6, -0.2, -6.05), Vector3(19.2, 3.6, 12.1))
const FRONT_OPENING := Vector3(1.7, 1.0, 6.0)
const REAR_OPENING := Vector3(4.25, 1.0, -6.05)
const ROOM_BUS := "Room"
const WEATHER_BUS := "Weather"
const RAIN_LOOP := preload("res://assets/audio/market_rain.wav")
const WALK_STRIDE := 0.88
const RUN_STRIDE := 0.95
var game: Gameplay
var player: CharacterBody3D
var outdoors := 0.0  # 0 deep inside .. 1 standing in the rain, smoothed
var steps_taken := 0
var _rain: AudioStreamPlayer
var _steps: AudioStreamPlayer3D
var _entry_bell: AudioStreamPlayer3D
var _stride := 0.0
var _last_feet := Vector3.ZERO
var _filter: AudioEffectLowPassFilter

func setup(owner_game: Gameplay) -> Soundscape:
	game = owner_game
	player = game.player
	name = "Soundscape"
	Foley.warm_steps()
	_ensure_buses()
	_build_room()
	_rain = AudioStreamPlayer.new()
	_rain.stream = RAIN_LOOP
	_rain.bus = WEATHER_BUS
	_rain.volume_db = -20.0
	_rain.autoplay = true
	add_child(_rain)
	_steps = AudioStreamPlayer3D.new()
	_steps.unit_size = 1.0
	_steps.max_distance = 8.0
	_steps.position = Vector3(0, 0.05, 0)
	player.add_child(_steps)
	_entry_bell = Tone.player(Tone.stream(1160.0, 470, .44, .23), FRONT_OPENING + Vector3(0, 1.17, -.18), 4.5)
	_entry_bell.volume_db = -10.0
	_entry_bell.max_distance = 19.0
	add_child(_entry_bell)
	game.security.front_door.contact_broken.connect(_play_entry_bell)
	_last_feet = player.global_position
	return self

func _play_entry_bell() -> void:
	var shift := game.director.production
	if shift == null or shift.progress.current_id() != "handover":
		return
	_entry_bell.play()
	if player.global_position.distance_to(_entry_bell.global_position) < 15.0:
		game.interactor.message.emit("[The front door bell rings.]")

func _ensure_buses() -> void:
	# Growing the list avoids Godot 4.6's Web sample driver reordering Master on add_bus().
	if AudioServer.get_bus_index(ROOM_BUS) < 0:
		AudioServer.bus_count += 1
		var room := AudioServer.bus_count - 1
		AudioServer.set_bus_name(room, ROOM_BUS)
		AudioServer.set_bus_send(room, "Master")
		var reverb := AudioEffectReverb.new()
		reverb.room_size = 0.32  # a shop floor and two back rooms: short, boxy, not a hall
		reverb.damping = 0.65
		reverb.spread = 0.6
		reverb.dry = 0.0
		reverb.wet = 0.5
		reverb.predelay_msec = 18.0
		AudioServer.add_bus_effect(room, reverb)
	if AudioServer.get_bus_index(WEATHER_BUS) < 0:
		AudioServer.bus_count += 1
		var weather := AudioServer.bus_count - 1
		AudioServer.set_bus_name(weather, WEATHER_BUS)
		AudioServer.set_bus_send(weather, "Master")
		AudioServer.add_bus_effect(weather, AudioEffectLowPassFilter.new())
	_filter = AudioServer.get_bus_effect(AudioServer.get_bus_index(WEATHER_BUS), 0) as AudioEffectLowPassFilter

## Any 3D sound made inside the store also sends into the room reflection.
func _build_room() -> void:
	var room := Area3D.new()
	room.name = "RoomAcoustics"
	room.monitoring = false
	room.collision_mask = 0
	room.reverb_bus_enabled = true
	room.reverb_bus_name = ROOM_BUS
	room.reverb_bus_amount = 0.35
	room.reverb_bus_uniformity = 0.4
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = INTERIOR.size
	shape.shape = box
	room.add_child(shape)
	add_child(room)
	room.position = INTERIOR.get_center()  # the soundscape sits at the world origin

func is_inside(point: Vector3) -> bool:
	return INTERIOR.has_point(Vector3(point.x, 1.0, point.z))

func _physics_process(delta: float) -> void:
	if player == null:
		return
	var target := 1.0 if not is_inside(player.global_position) else _doorway_leak()
	outdoors = move_toward(outdoors, target, delta * 1.5)
	# Inside, rain is a dull roar on the roof and glass; in an open doorway the hiss comes through; outside it is all around.
	_filter.cutoff_hz = lerpf(650.0, 14000.0, outdoors * outdoors)
	_rain.volume_db = lerpf(-21.0, -9.0, outdoors)
	_footsteps()

## How much of the outside reaches you through an open door, by distance to it.
func _doorway_leak() -> float:
	var leak := 0.0
	var feet := player.global_position + Vector3(0, 1.0, 0)
	var doors := [[game.security.front_door, FRONT_OPENING], [game.security.rear_door, REAR_OPENING]]
	for pair in doors:
		var door := pair[0] as Door
		if door != null and not door.is_closed():
			leak = maxf(leak, 0.6 * (1.0 - smoothstep(0.5, 6.0, feet.distance_to(pair[1]))))
	return leak

## A step every stride of real ground covered, so the rhythm matches the speed and stops dead when you do.
func _footsteps() -> void:
	var feet := player.global_position
	var moved := Vector2(feet.x - _last_feet.x, feet.z - _last_feet.z).length()
	_last_feet = feet
	if not player.is_on_floor() or moved > 1.0 or not player.enabled:  # teleports and cutscenes are not walking
		_stride = 0.0
		return
	var speed := moved / maxf(get_physics_process_delta_time(), 0.0001)
	var running := speed > 2.4
	_stride += moved
	if _stride < (RUN_STRIDE if running else WALK_STRIDE):
		return
	_stride = fmod(_stride, RUN_STRIDE if running else WALK_STRIDE)
	steps_taken += 1
	var inside := is_inside(feet)
	_steps.stream = Foley.take("step_tile" if inside else "step_wet")
	_steps.volume_db = (-17.0 if running else -23.0) + (0.0 if inside else -1.0)
	_steps.pitch_scale = randf_range(0.96, 1.04) * (1.0 if inside else 0.92)
	_steps.play()

func _exit_tree() -> void:
	for p in [_rain, _steps, _entry_bell]:
		if is_instance_valid(p):
			p.stop()
			p.stream = null

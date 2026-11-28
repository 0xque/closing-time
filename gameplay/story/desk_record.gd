extends Interactable
## Physical presentation of a production discovery. ChapterProgress owns its state.
const MODELS := {
	"evan_notebook": preload("res://assets/models/evidence/evan_notebook.glb"),
	"ledger_copy": preload("res://assets/models/evidence/ledger_copy.glb"),
	"training_binder": preload("res://assets/models/evidence/training_binder.glb"),
}
const FOOTPRINTS := {
	"evan_notebook": Vector3(.123, .034, .178),
	"ledger_copy": Vector3(.187, .041, .252),
	"training_binder": Vector3(.410, .051, .284),
}
const HANDLING := {"evan_notebook":"paper", "ledger_copy":"card", "training_binder":"paper"}

var record_id: String
var moving_part: Node3D
var hit := CollisionShape3D.new()
var voice := AudioStreamPlayer3D.new()
var movement: Tween

func build(id: String) -> void:
	record_id = id
	var model: Node3D = MODELS[id].instantiate()
	add_child(model)
	if id == "evan_notebook":
		moving_part = model.find_child("CoverHinge", true, false)
	elif id == "training_binder":
		moving_part = model.find_child("FoldedCopy", true, false)
	var box := BoxShape3D.new()
	box.size = FOOTPRINTS[id]
	hit.shape = box
	hit.position.y = box.size.y * .5
	add_child(hit)
	voice.volume_db = -22
	voice.unit_size = 1.0
	voice.max_distance = 4.0
	add_child(voice)

func handle() -> void:
	voice.stream = Foley.take(HANDLING[record_id])
	voice.pitch_scale = .86 if record_id == "training_binder" else 1.0
	voice.play()

func present(discovered: bool, animate: bool) -> void:
	if moving_part == null:
		return
	if movement:
		movement.kill()
	var property: NodePath
	var target: float
	if record_id == "evan_notebook":
		property = ^"rotation:z"
		target = deg_to_rad(176.0) if discovered else 0.0
		var box := hit.shape as BoxShape3D
		box.size.x = .214 if discovered else FOOTPRINTS[record_id].x
		hit.position.x = -.048 if discovered else 0.0
	else:
		property = ^"position:z"
		target = -.061 if discovered else .050
	if animate:
		movement = create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		movement.tween_property(moving_part, property, target, .32)
	else:
		moving_part.set_indexed(property, target)

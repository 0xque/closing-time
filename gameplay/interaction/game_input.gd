class_name GameInput
## Runtime action bindings so gameplay does not depend on editor InputMap state.
const INTERACT := &"interact"
const INSPECT := &"inspect"
const DROP := &"drop_item"
const PHONE := &"phone"
const FLASHLIGHT := &"flashlight"
const GUIDE := &"guide"
const CHECKLIST := &"checklist"
const PHONE_NEXT := &"phone_next"
const PHONE_PREV := &"phone_prev"
const CHOICES: Array[StringName] = [&"choice_1", &"choice_2", &"choice_3"]

static func ensure() -> void:
	_bind(INTERACT, KEY_E)
	_bind(INSPECT, KEY_F)
	_bind(DROP, KEY_Q)
	_bind(PHONE, KEY_TAB)
	_bind(FLASHLIGHT, KEY_T)
	_bind(GUIDE, KEY_G)
	_bind(CHECKLIST, KEY_C)
	_bind(PHONE_NEXT, KEY_RIGHT)
	_bind(PHONE_PREV, KEY_LEFT)
	_bind(CHOICES[0], KEY_1)
	_bind(CHOICES[1], KEY_2)
	_bind(CHOICES[2], KEY_3)

static func pressed_key(event: InputEvent, allow_echo := false) -> Key:
	if not event is InputEventKey or not event.pressed or (event.echo and not allow_echo):
		return KEY_NONE
	return event.keycode if event.keycode != KEY_NONE else event.physical_keycode

static func is_confirm(event: InputEvent) -> bool:
	return pressed_key(event) in [KEY_ENTER, KEY_KP_ENTER]

static func _bind(action: StringName, key: Key) -> void:
	if InputMap.has_action(action):
		return
	InputMap.add_action(action)
	var event := InputEventKey.new()
	event.physical_keycode = key
	InputMap.action_add_event(action, event)

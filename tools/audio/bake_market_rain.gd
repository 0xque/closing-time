extends SceneTree
## Regenerate with godot --headless --path . --script tools/audio/bake_market_rain.gd

func _initialize() -> void:
	var result := _rain_loop().save_to_wav("res://assets/audio/market_rain.wav")
	if result != OK:
		printerr("Could not write market rain: ", error_string(result))
	quit(0 if result == OK else 1)

## Four seconds of rain on asphalt: dense hiss, low roar and scattered drops, crossfaded so the loop has no seam.
func _rain_loop() -> AudioStreamWAV:
	var rate := 22050
	var count := rate * 4
	var fade := rate / 4
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	var raw := PackedFloat32Array()
	raw.resize(count + fade)
	var hiss := 0.0
	var hiss_low := 0.0
	var roar := 0.0
	for i in raw.size():
		var n := rng.randf_range(-1.0, 1.0)
		hiss += (n - hiss) * 0.55
		hiss_low += (n - hiss_low) * 0.12
		roar += (n - roar) * 0.015
		raw[i] = (hiss - hiss_low) * 0.5 + roar * 1.1
	for d in 900:
		var at := rng.randi_range(0, raw.size() - 200)
		var freq := rng.randf_range(1800.0, 5200.0)
		var level := rng.randf_range(0.02, 0.09)
		for k in 160:
			raw[at + k] += sin(TAU * freq * k / rate) * exp(-k / 30.0) * level
	var out := PackedFloat32Array()
	out.resize(count)
	for i in count:
		out[i] = raw[i]
		if i < fade:  # the tail of the take blends into its head
			var w := float(i) / fade
			out[i] = raw[i] * w + raw[count + i] * (1.0 - w)
	var data := PackedByteArray()
	data.resize(count * 2)
	for i in count:
		data.encode_s16(i * 2, int(clampf(out[i] * 0.8, -1.0, 1.0) * 32767.0))
	var wav := AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = rate
	wav.data = data
	wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
	wav.loop_end = count
	return wav

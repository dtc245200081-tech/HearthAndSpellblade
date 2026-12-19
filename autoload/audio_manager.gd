extends Node
## Lightweight SFX Manager using generated procedural WAVs

var _sounds: Dictionary = {}
var _pool: Array[AudioStreamPlayer] = []
const POOL_SIZE := 10


func _ready() -> void:
	for i in range(POOL_SIZE):
		var p := AudioStreamPlayer.new()
		p.bus = "Master"
		add_child(p)
		_pool.append(p)

	var sfx_names := [
		"sword_whoosh_1", "sword_whoosh_2", "sword_whoosh_3",
		"parry_clang", "parry_stance",
		"infuse_fire", "infuse_ice", "infuse_lightning",
		"detonate", "hit_thud", "pickup", "dash", "enemy_telegraph",
	]
	for n in sfx_names:
		var path := "res://assets/audio/sfx/%s.wav" % n
		if ResourceLoader.exists(path):
			_sounds[n] = load(path)


func play(sfx_name: String, volume_db: float = -3.0, pitch_jitter: float = 0.06) -> void:
	if not _sounds.has(sfx_name):
		return
	for p in _pool:
		if not p.playing:
			p.stream = _sounds[sfx_name]
			p.volume_db = volume_db
			p.pitch_scale = randf_range(1.0 - pitch_jitter, 1.0 + pitch_jitter)
			p.play()
			return
	# Fallback reuse first player
	var p0: AudioStreamPlayer = _pool[0]
	p0.stream = _sounds[sfx_name]
	p0.volume_db = volume_db
	p0.play()

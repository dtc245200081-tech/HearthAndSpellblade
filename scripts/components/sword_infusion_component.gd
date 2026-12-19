class_name SwordInfusionComponent
extends Node
## Manages Arcane / Fire / Ice / Lightning blade infusion state, timer, and visuals.

const DEFAULT_DURATION := 14.0

var current_element: int = GameState.Element.NONE
var time_left: float = 0.0
var max_time: float = DEFAULT_DURATION


func _process(delta: float) -> void:
	if current_element == GameState.Element.NONE:
		return
	time_left -= delta
	EventBus.blade_infusion_tick.emit(maxf(time_left, 0.0), max_time)
	if time_left <= 0.0:
		clear_infusion()


func infuse(element: int, duration: float = DEFAULT_DURATION) -> void:
	current_element = element
	max_time = duration
	time_left = duration
	GameState.current_element = element
	EventBus.blade_infused.emit(GameState.element_key(element), duration)


func clear_infusion() -> void:
	current_element = GameState.Element.NONE
	time_left = 0.0
	GameState.current_element = GameState.Element.NONE
	EventBus.blade_infusion_ended.emit()


func get_color() -> Color:
	return GameState.ELEMENT_COLORS.get(current_element, Color("#4CE0E8"))


func get_light_energy() -> float:
	return float(GameState.ELEMENT_LIGHT_ENERGY.get(current_element, 1.15))


func get_speed_multiplier() -> float:
	return 1.30 if current_element == GameState.Element.LIGHTNING else 1.0


func get_damage_bonus() -> float:
	match current_element:
		GameState.Element.FIRE:
			return 6.0
		GameState.Element.ICE:
			return 3.0
		GameState.Element.LIGHTNING:
			return 4.0
		_:
			return 0.0

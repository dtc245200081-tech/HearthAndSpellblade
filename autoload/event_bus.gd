extends Node
## Global Signal Hub for Hearth & Spellblade v2.0

signal player_stats_changed(hp: float, max_hp: float, stamina: float, max_stamina: float)
signal cat_mana_changed(mana: float, max_mana: float)
signal blade_infused(element: String, duration: float)
signal blade_infusion_ended()
signal blade_infusion_tick(time_left: float, max_time: float)
signal cat_detonate_requested(element: String)
signal enemy_mark_changed(enemy: Node, stacks: int, element: String)
signal parry_success(world_pos: Vector2)
signal hitstop_requested(duration: float)
signal screen_shake_requested(intensity: float, duration: float)
signal item_collected(item_id: String, count: int)
signal time_mode_changed(mode_name: String)
signal status_banner(text: String, color: Color)
signal combat_state_changed(state_name: String)
signal skill_cooldown_updated(skill_id: String, time_left: float, max_cd: float)
signal cat_marks_available(marked_count: int)

-- Private end-of-episode probe. No API calls or player actions during either run.
-- The intact surface and the empty replica start on the very same tick.
local original = game.surfaces[1]
local force = game.forces.player
local name = "exam-empty"
assert(not game.surfaces[name], "factory already tested")
game.tick_paused = true
local fresh = game.create_surface(name, {autoplace_settings={
    entity={treat_missing_as_default=false,settings={}},
    decorative={treat_missing_as_default=false,settings={}}}})
fresh.daytime = original.daytime
fresh.freeze_daytime = original.freeze_daytime
local buildings = {}
local chunks = {}
for _,e in pairs(original.find_entities_filtered{force=force}) do
    if e.type ~= "character" and e.type ~= "item-entity" and e.type ~= "corpse" then
        buildings[#buildings+1] = e
        local x,y = math.floor(e.position.x/32),math.floor(e.position.y/32)
        for i=x-1,x+1 do for j=y-1,y+1 do chunks[i..","..j] = {i*32,j*32} end end
    end
end
-- Only copy terrain and remaining deposits near the factory. Never clone players,
-- loose items, in-flight crafts, belt contents, fuel, steam or buffered electricity.
for _,p in pairs(chunks) do
    local area={p,{p[1]+32,p[2]+32}}
    original.clone_area{source_area=area,destination_area=area,destination_surface=fresh,
        clone_tiles=true,clone_entities=false,clear_destination_entities=true}
end
for _,e in pairs(original.find_entities_filtered{type="resource"}) do
    local p = e.position
    if chunks[math.floor(p.x/32)..","..math.floor(p.y/32)] then
        assert(fresh.create_entity{name=e.name,position=p,amount=e.amount})
    end
end
local powered = {}
local copies = {}
-- Creation order matters for underground connections and power poles.
table.sort(buildings,function(a,b) return (a.unit_number or 0)<(b.unit_number or 0) end)
for _,e in ipairs(buildings) do
    local spec={name=e.name,position=e.position,direction=e.direction,force=force}
    if e.type=="underground-belt" then spec.type=e.belt_to_ground_type end
    local f = assert(fresh.create_entity(spec), "failed to reproduce "..e.name)
    if e.type=="assembling-machine" then
        local recipe=e.get_recipe()
        if recipe then f.set_recipe(recipe.name) end
    elseif e.type=="inserter" and e.use_filters then
        f.use_filters=true
        f.inserter_filter_mode=e.inserter_filter_mode
        for k=1,e.filter_slot_count do f.set_filter(k,e.get_filter(k)) end
    end
    if e.unit_number then copies[e.unit_number]=f end
    if f.prototype.electric_energy_source_prototype and f.type~="generator" then
        powered[#powered+1]=f
    end
end
-- Restore the actual copper connections even when a factory has been rewired.
local copper = defines.wire_connector_id.pole_copper
for _,e in ipairs(buildings) do
    if e.type=="electric-pole" then copies[e.unit_number].get_wire_connector(copper,true).disconnect_all() end
end
for _,e in ipairs(buildings) do
    if e.type=="electric-pole" then
        local wire=copies[e.unit_number].get_wire_connector(copper,true)
        for _,edge in pairs(e.get_wire_connector(copper,true).connections) do
            local n=edge.target.owner.unit_number
            if copies[n] and n>e.unit_number then
                assert(wire.connect_to(copies[n].get_wire_connector(copper,true)))
            end
        end
    end
end
local started=game.tick
local function sample(surface)
    local stats=force.get_item_production_statistics(surface)
    local items={}
    for _,k in ipairs(storage.exam_items) do
        items[k]=stats.get_input_count(k)
    end
    return items
end
local a,b=sample(original),sample(fresh)
local rows={}
local function diff(new,old)
    local out={}
    for k,v in pairs(new) do out[k]=v-old[k] end
    return out
end
script.on_nth_tick(1,function(event)
    local age=event.tick-started
    if age>0 and age<=10800 then
        for _,e in ipairs(powered) do
            if e.valid and e.electric_network_id then e.energy=e.electric_buffer_size end
        end
    end
    if age>0 and age%3600==0 then
        local x,y=sample(original),sample(fresh)
        rows[#rows+1]={tick=event.tick,intact=diff(x,a),empty=diff(y,b)}
        a,b=x,y
        if age==28800 then
            storage.exam_result={start=started,buildings=#buildings,windows=rows}
            game.tick_paused=true
            script.on_nth_tick(1,nil)
        end
    end
end)
game.speed=10
game.tick_paused=false
rcon.print("exam-started")

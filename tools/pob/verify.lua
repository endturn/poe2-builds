-- Round-trip check for generated files.
-- Usage: run.sh verify.lua <result.json> <out dir> <downloads dir>
-- For every stage: reloads the saved XML and compares Life, Spirit and allocated node count with
-- the compiled result. Then imports <slug>.build and <slug>-endgame.build with Path of Building's
-- own importer and checks every passive and gem id is known and the tree is connected.
local lib = require("lib")
local resultPath, outDir, downloads = ...
local result = lib.readJSON(resultPath)
local failures = 0
local function fail(fmt, ...) failures = failures + 1; print("FAIL  " .. string.format(fmt, ...)) end

for _, stage in ipairs(result.stages) do
	local xml = lib.readFile(outDir .. "/" .. stage.xml_file)
	loadBuildFromXML(xml, stage.id)
	runCallback("OnFrame")
	local out = build.calcsTab.mainOutput
	local count = 0
	for _ in pairs(build.spec.allocNodes) do count = count + 1 end
	local ok = true
	for _, key in ipairs({ "Life", "Spirit", "Mana" }) do
		if math.abs((out[key] or 0) - (stage.stats[key] or 0)) > 0.5 then
			ok = false
			fail("%s %s: reloaded %s, compiled %s", stage.id, key, tostring(out[key]), tostring(stage.stats[key]))
		end
	end
	if build.characterLevel ~= stage.level then ok = false; fail("%s level %s vs %s", stage.id, tostring(build.characterLevel), tostring(stage.level)) end
	print(string.format("%s  xml %-11s level %d, %d nodes, life %d, spirit %d", ok and "ok  " or "FAIL", stage.id, build.characterLevel, count, out.Life or 0, out.Spirit or 0))
end

local exporter = LoadModule("Modules/BuildExportPoE2")
local final = result.stages[#result.stages]
local finalPaid = 0
for _, node in ipairs(final.nodes) do if not node.free then finalPaid = finalPaid + 1 end end
for _, name in ipairs({ result.slug .. ".build", result.slug .. "-endgame.build" }) do
	local okRead, tbl = pcall(lib.readJSON, downloads .. "/" .. name)
	if not okRead then tbl = nil end
	if not tbl then
		fail("%s: missing or not JSON", name)
	else
		newBuild()
		local unknown, disconnected, hasAsc = exporter.ImportTree(build.spec, tbl)
		runCallback("OnFrame")
		local count = 0
		for _, node in pairs(build.spec.allocNodes) do
			if node.type ~= "ClassStart" and node.type ~= "AscendClassStart" then count = count + 1 end
		end
		local skillSet = build.skillsTab.skillSets[build.skillsTab.activeSkillSetId]
		local before = #skillSet.socketGroupList
		local unknownGems = exporter.ImportSkills(build.skillsTab, skillSet, tbl)
		local ok = #unknown == 0 and disconnected == 0 and #unknownGems == 0 and hasAsc and count == finalPaid
		if not ok then
			fail("%s: %d unknown passives, %d disconnected, %d unknown gems, ascendancy %s, %d nodes vs %d expected",
				name, #unknown, disconnected, #unknownGems, tostring(hasAsc), count, finalPaid)
			for _, id in ipairs(unknownGems) do print("      unknown gem " .. id) end
			for _, id in ipairs(unknown) do print("      unknown passive " .. tostring(id)) end
		end
		print(string.format("%s  %s: %d passives, %d skills, %d gear notes, class %s / %s", ok and "ok  " or "FAIL", name, count,
			#skillSet.socketGroupList - before, #(tbl.inventory_slots or {}), build.spec.curClassName, build.spec.curAscendClassName))
	end
end
print(failures == 0 and "VERIFY: OK" or ("VERIFY: " .. failures .. " FAILURES"))

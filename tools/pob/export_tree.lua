-- Exports the passive tree geometry for the site's tree viewer.
-- Usage: tools/pob/run.sh <abs>/tools/pob/export_tree.lua <abs out file.json>
local lib = require "lib"
local outPath = ...
newBuild()
local spec = build.spec
local tree = spec.tree
local nodes, edges, seen = {}, {}, {}
local typeCode = { Normal = 0, Notable = 1, Keystone = 2, Socket = 3, ClassStart = 4, AscendClassStart = 5 }
for id, node in pairs(tree.nodes) do
	if type(id) == "number" and node.x and node.y and typeCode[node.type] and not node.isFreeAllocate then
		local group = node.group
		nodes[#nodes + 1] = {
			id, math.floor(node.x + 0.5), math.floor(node.y + 0.5), typeCode[node.type],
			node.ascendancyName or 0, node.isAttribute and 1 or 0,
			node.g or 0, node.o or 0,
		}
	end
end
for id, node in pairs(tree.nodes) do
	if type(id) == "number" and node.x and typeCode[node.type] and not node.isFreeAllocate then
		for _, other in ipairs((spec.nodes[id] and spec.nodes[id].linked) or {}) do
			if type(other.id) == "number" and other.x and typeCode[other.type] and not other.isFreeAllocate then
				local a, b = math.min(id, other.id), math.max(id, other.id)
				local key = a .. ":" .. b
				if not seen[key] and a ~= b then
					seen[key] = true
					edges[#edges + 1] = { a, b }
				end
			end
		end
	end
end
local groups = {}
for gid, group in pairs(tree.groups or {}) do
	if type(group) == "table" and group.x then groups[tostring(gid)] = { math.floor(group.x + 0.5), math.floor(group.y + 0.5) } end
end
lib.writeJSON(outPath, { nodes = nodes, edges = edges, groups = groups })
print("nodes", #nodes, "edges", #edges)

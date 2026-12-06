-- Pandoc Lua filter: @fig:x, @tbl:x, @sec:x, @eq:x are cross-references, not citations.
-- Emit them as raw Typst references so Typst numbers them ("Figure 3", "Table 2").
local prefixes = { "fig:", "tbl:", "sec:", "eq:" }

local function is_ref(id)
  for _, p in ipairs(prefixes) do
    if id:sub(1, #p) == p then return true end
  end
  return false
end

function Cite(el)
  local out = {}
  for _, c in ipairs(el.citations) do
    if not is_ref(c.id) then return nil end
    table.insert(out, pandoc.RawInline("typst", "@" .. c.id))
  end
  return out
end

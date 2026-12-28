-- Pandoc Lua filter for the Word report (reports/report_sq.md): Word output has no automatic numbering, so
-- headings, figures and tables are numbered here, and @fig:x / @tbl:x / @sec:x become a link with that number.
local number, sec, count = {}, { 0, 0 }, { fig = 0, tbl = 0 }
local label = { fig = "Figura ", tbl = "Tabela " }

local function anchor(id) return (id:gsub(":", "_")) end -- Word bookmarks may not contain ":"

local function heading(el)
  if el.level <= 2 and not el.classes:includes("unnumbered") then
    if el.level == 1 then sec = { sec[1] + 1, 0 } else sec[2] = sec[2] + 1 end
    local text = el.level == 1 and tostring(sec[1]) or (sec[1] .. "." .. sec[2])
    number[el.identifier] = text
    el.content:insert(1, pandoc.Str(text .. (el.level == 1 and ". " or " ")))
  end
  el.identifier = anchor(el.identifier)
  return el
end

local function captioned(kind)
  return function(el)
    count[kind] = count[kind] + 1
    local n, id = tostring(count[kind]), el.identifier
    number[id] = n
    local first = el.caption.long[1]
    local mark = pandoc.Span(pandoc.Strong(label[kind] .. n .. ". "), pandoc.Attr(anchor(id)))
    first.content:insert(1, mark)
    el.identifier = ""
    return el
  end
end

local function reference(el)
  local out = pandoc.Inlines({})
  for _, c in ipairs(el.citations) do
    local n = number[c.id]
    if not n then error("unknown reference @" .. c.id) end
    out:insert(pandoc.Link(n, "#" .. anchor(c.id)))
  end
  return out
end

-- "6,500 kWh", "21 %": no line break between a number and its unit
local units = { ["%"] = true, kWh = true, kWp = true, kW = true, MW = true, GWh = true, W = true, c = true, ["€"] = true, h = true, vjet = true }

local function keep_units(inlines)
  for i = 2, #inlines - 1 do
    local a, b = inlines[i - 1], inlines[i + 1]
    if inlines[i].t == "Space" and a.t == "Str" and b.t == "Str" and a.text:match("%d$")
        and (units[b.text:match("^[%a]+") or ""] or units[b.text:match("^%%") or ""] or b.text:match("^€")) then
      inlines[i] = pandoc.Str("\u{a0}")
    end
  end
  return inlines
end

return {
  { Inlines = keep_units },
  { Header = heading, Figure = captioned("fig"), Table = captioned("tbl") },
  { Cite = reference },
}

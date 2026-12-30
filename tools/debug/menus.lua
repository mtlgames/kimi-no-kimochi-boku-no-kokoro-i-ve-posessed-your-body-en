-- Menu runner for Kimi no Kimochi, Boku no Kokoro (SLPS-02271): presses a list of buttons after warp.lua has opened
-- a menu, takes named shots, and logs every glyph the menus draw. tools/menus.py writes the list and reads the log.
-- Needs emu.py --debugger.
--   STEPS_FILE  a Lua file returning { start = frame, { key, wait, shot, pokes }, ... }
--               key    "down" etc., or "-" for none; "down*40" holds it 40 frames
--               wait   frames until the shot and the next step
--               shot   name of the shot, or false
--               pokes  nil, or a list done before the key: { address of a variable's descriptor, index, value },
--                      { "copy", to, from, bytes } between the executable's fixed messages, { "h", address, value }
--                      (halfword) or { "w", address, value } (word)
--               early = { pokes } in the same table is done on every frame from 1300 to the start
-- Log: GLYPHS <hex codes> (big menu font, one line a frame), SMALL <text> (8-pixel font), STEP <shot name>.

local mem = PCSX.getMemPtr()
local function off(a) return a % 0x200000 end
local function r32(a)
  local o = off(a)
  return mem[o] + mem[o + 1] * 256 + mem[o + 2] * 65536 + mem[o + 3] * 16777216
end
local function w32(a, v)
  local o = off(a)
  mem[o] = v % 256
  mem[o + 1] = math.floor(v / 256) % 256
  mem[o + 2] = math.floor(v / 65536) % 256
  mem[o + 3] = math.floor(v / 16777216) % 256
end
local function set_nvar(desc, idx, val)
  local obj = r32(desc + 4)
  if obj < 0x80000000 or obj >= 0x80200000 then return end
  if r32(obj) == 1 then w32(obj + 4, val) else w32(r32(obj + 4) + idx * 4, val) end
end

local MENU_GLYPH = 0x8004B628  -- (code, vx, vy): organizer, dictionary, name entry, memory card
local SMALL_CHAR = 0x80046968  -- (ascii, out): sound mode and speech bubbles

local glyphs, small, small_seen, original = {}, {}, {}, {}
L.on_exec(MENU_GLYPH, function()
  glyphs[#glyphs + 1] = string.format("%04X", tonumber(PCSX.getRegisters().GPR.n.a0) % 65536)
end)
L.on_exec(SMALL_CHAR, function()
  local c = tonumber(PCSX.getRegisters().GPR.n.a0) % 256
  small[#small + 1] = (c >= 32 and c < 127) and string.char(c) or "?"
end)

local steps = dofile(STEPS_FILE)
local i, due, shot = 0, steps.start, nil

local function apply(pokes)
  for _, p in ipairs(pokes or {}) do
    if p[1] == "copy" then  -- text of another message into this one's place
      for k = 0, p[4] - 1 do mem[off(p[2]) + k] = original[off(p[3]) + k] or mem[off(p[3]) + k] end
    elseif p[1] == "w" then
      w32(p[2], p[3])
    elseif p[1] == "h" then
      mem[off(p[2])], mem[off(p[2]) + 1] = p[3] % 256, math.floor(p[3] / 256) % 256
    else
      set_nvar(p[1], p[2], p[3])
    end
  end
end

-- steps.quiz = N: the hidden quiz picks its songs and towns with rand. Count up from N instead, so that a few runs show
-- them all; press through the script, log "CHOICE <hex bytes>" and shoot every choice box.
local pick, choice_at, choices = steps.quiz, nil, 0
if pick then
  L.on_exec(0x800AC7E8, function()  -- the handler of rand, before it divides by the caller's limit
    w32(tonumber(PCSX.getRegisters().GPR.n.sp) % 4294967296 + 0x10, pick)
    pick = pick + 1
  end)
  for _, handler in ipairs({ 0x800309A4, 0x80030A18 }) do
    L.on_exec(handler, function()
      local args = tonumber(PCSX.getRegisters().GPR.n.a1) % 4294967296
      for k = 0, 9 do
        local p, out = r32(args + 4 * k), {}
        if p >= 0x80010000 and p < 0x80200000 then
          for b = 0, 63 do
            local c = mem[off(p) + b]
            if c == 0 then break end
            out[#out + 1] = string.format("%02X", c)
          end
          L.log("CHOICE " .. table.concat(out))
        end
      end
      choice_at = -1
    end)
  end
end
local function quiz(n)
  if n < steps.start then return end
  mem[off(0x800DDDC6)], mem[off(0x800DDDC6) + 1] = 0, 0  -- instant text
  mem[off(0x800DDDD2)], mem[off(0x800DDDD2) + 1] = 0, 0
  if choice_at == -1 then choice_at = n + 60 end
  if choice_at and n >= choice_at then
    choices, choice_at = choices + 1, nil
    L.log(string.format("STEP q%02d", choices))
    L.shot(string.format("q%02d.png", choices))
    L.press("circle", 6)
  elseif not choice_at and n % 16 == 0 then
    L.press("circle", 6)
  end
end

L.on_frame(function(n)
  if pick then quiz(n) end
  if #glyphs > 0 then
    L.log("GLYPHS " .. table.concat(glyphs))
    glyphs = {}
  end
  if #small > 0 then
    local s = table.concat(small)
    if not small_seen[s] then L.log("SMALL " .. s) end  -- drawn again every frame
    small_seen[s] = true
    small = {}
  end
  if n == steps.start - 1 then  -- the messages, before any is copied over another
    for o = off(0x80011800), off(0x80012600) do original[o] = mem[o] end
  end
  if n < steps.start and n >= 1300 then apply(steps.early) end
  if n < due then return end
  if shot then
    L.log("STEP " .. shot)
    L.shot(shot .. ".png")
  end
  i = i + 1
  local step = steps[i]
  if not step then
    L.log("DONE " .. (i - 1))
    L.stop()
    due = math.huge
    return
  end
  apply(step[4])
  local key, hold = step[1]:match("^([^*]+)%*?(%d*)$")
  if key ~= "-" then L.press(key, tonumber(hold) or 6) end
  due, shot = n + step[2], step[3]
end)

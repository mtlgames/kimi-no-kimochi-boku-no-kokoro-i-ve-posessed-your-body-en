-- Debug warp for Kimi no Kimochi, Boku no Kokoro (SLPS-02271).
-- Cold-boots and lands on any scene, menu, submenu, list entry, ending, or arbitrary .SPC script.
--
--   python -X utf8 tools/skill.py emu.py rom/*.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='myroom'" --frames 2000 --smoke
--   python -X utf8 tools/skill.py emu.py rom/*.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='spc:C0041000'" --frames 2000 --smoke
--   python -X utf8 tools/skill.py emu.py rom/*.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='ending:15'" --frames 2500 --smoke
--
-- Options: --var FAST=1 (instant text + unlock all), --var UNLOCK=1 (unlock gallery/dic/diary/schedule/endings)
-- scene_states.py regen passes SCENE_FLAG and SCENE_VAL (and omits SCENE for --sav-cases).

local mem = PCSX.getMemPtr()
local function peek(a) return mem[a % 0x200000] end
local function poke(a, v) mem[a % 0x200000] = v % 256 end
local function r16(a) local o = a % 0x200000; return mem[o] + mem[o+1]*256 end
local function r32(a)
  local o = a % 0x200000
  return mem[o] + mem[o+1]*256 + mem[o+2]*65536 + mem[o+3]*16777216
end
local function w16(a, v) local o = a % 0x200000; mem[o] = v % 256; mem[o+1] = math.floor(v / 256) % 256 end
local function w32(a, v)
  local o = a % 0x200000
  mem[o] = v % 256
  mem[o+1] = math.floor(v / 256) % 256
  mem[o+2] = math.floor(v / 65536) % 256
  mem[o+3] = math.floor(v / 16777216) % 256
end
local function wstr(a, s)
  for i = 1, #s do poke(a + i - 1, s:byte(i)) end
  poke(a + #s, 0)
end

-- Task function pointers (SLPS_022.71, verified)
local FN_TITLE       = 0x80043FD8
local FN_NAME        = 0x8005B818
local FN_MAP         = 0x8006A4DC
local FN_MYROOM      = 0x8007FFCC
local FN_SAVE_END    = 0x80042850
local FN_MODESEL     = 0x80042A00
local FN_STAFFROLL   = 0x80080D0C
local FN_MEMCARD     = 0x80061E9C
local FN_ORGANIZER   = 0x80056B04
local FN_DICTIONARY  = 0x80054864
local FN_MEMORIES    = 0x80077030
local FN_CONFIG      = 0x8006EA88
local FN_SOUND       = 0x80084700
local FN_CHOICE      = 0x8002F9D4

local TASK_TBL_PTR   = 0x800BCE54  -- pointer to 96 x 0x94 task array (0x8012E010)
local SCRNAME_LIT    = 0x80011220  -- "_MAP_SYS\0" copied into g_scrname by tsk_title state 0x100
local MYROOM_CUR     = 0x800E80E6  -- s16 My Room menu cursor (0..5)
local FUKIDASHI_TXT  = 0x800E7A62  -- fukidashi speech bubble text buffer

local function find_task(target_fn)
  local tbl = r32(TASK_TBL_PTR)
  if tbl < 0x80000000 or tbl >= 0x80200000 then return nil end
  for i = 0, 95 do
    local base = tbl + i * 0x94
    if r16(base) ~= 0 and r32(base + 4) == target_fn then return base, i end
  end
  return nil
end

local function set_nvar(desc_addr, idx, val)
  local obj = r32(desc_addr + 4)
  if obj < 0x80000000 or obj >= 0x80200000 then return end
  if r32(obj) == 1 then w32(obj + 4, val) else w32(r32(obj + 4) + idx * 4, val) end
end

local function fill_nvar(desc_addr, count, val)
  local obj = r32(desc_addr + 4)
  if obj < 0x80000000 or obj >= 0x80200000 then return end
  if r32(obj) == 1 then w32(obj + 4, val) else
    local arr = r32(obj + 4)
    for i = 0, count - 1 do w32(arr + i * 4, val) end
  end
end

local function unlock_all()
  fill_nvar(0x800BC508, 2, 0xFFFFFFFF)   -- g_grbmeet
  fill_nvar(0x800BC510, 32, 0xFFFFFFFF)  -- g_grbscrpass
  fill_nvar(0x800BC518, 32, 0xFFFFFFFF)  -- g_grbdic (all 366 dictionary entries)
  fill_nvar(0x800BC520, 8, 0xFFFFFFFF)   -- g_grbschedule
  fill_nvar(0x800BC538, 8, 0xFFFFFFFF)   -- g_grbclmemory
  fill_nvar(0x800BC540, 1, 0xFFFFFFFF)   -- g_grbending
  for i = 0, 92 do set_nvar(0x800BC528, i, i + 1) end  -- g_grbdiary
  set_nvar(0x800BC550, 0, 15)            -- g_endingcnt
end

-- PROJECT 2: scene definitions
local SCENES = {
  -- Title & title-screen menus
  title              = { kind = "title" },
  title_menu         = { kind = "title", press_start = true },
  name_entry         = { kind = "title_case", case = 2 },
  title_load         = { kind = "title_case", case = 3 },
  config             = { kind = "title_case", case = 0 },
  sound_mode         = { kind = "title_case", case = 4 },
  memories           = { kind = "memories", unlock = true },
  memories_profile   = { kind = "memories", unlock = true, open_profile = true },

  -- Opening disclaimer & game mode select
  warning            = { kind = "spc", spc = "Z0000000" },
  mode_select        = { kind = "spc", spc = "Z0000000", advance_fn = FN_MODESEL },

  -- Core hub, menus, organizer, dictionary
  movemap            = { kind = "spc", spc = "_MAP_SYS", vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 } },
  myroom             = { kind = "spc", spc = "_MAP_SYS", enter_home = true, vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 } },
  save_menu          = { kind = "spc", spc = "_MAP_SYS", enter_home = true, vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 }, myroom_case = 0 },
  load_menu          = { kind = "spc", spc = "_MAP_SYS", enter_home = true, vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 }, myroom_case = 1 },
  organizer_schedule = { kind = "spc", spc = "_MAP_SYS", enter_home = true, unlock = true, vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 }, myroom_case = 2 },
  organizer_diary    = { kind = "spc", spc = "_MAP_SYS", enter_home = true, unlock = true, vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 }, myroom_case = 2, open_diary = true },
  dictionary         = { kind = "spc", spc = "_MAP_SYS", enter_home = true, unlock = true, vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 }, myroom_case = 3 },
  config_ingame      = { kind = "spc", spc = "_MAP_SYS", enter_home = true, vars = { [0x2A] = 2, [0x2B] = 1, [0x2C] = 4 }, myroom_case = 4 },

  -- Dialogue routes (one per major route/cast)
  dlg_aya            = { kind = "spc", spc = "A0002014" },
  dlg_chiaki         = { kind = "spc", spc = "C0001012" },
  dlg_yuuka          = { kind = "spc", spc = "Y0001002" },
  dlg_emiri          = { kind = "spc", spc = "E0015001" },
  dlg_yuuko          = { kind = "spc", spc = "T0000002" },
  dlg_keigo          = { kind = "spc", spc = "K0003004" },

  -- Choice boxes, speech bubble, and secret staff message
  choice_1           = { kind = "spc", spc = "AD005034", advance_fn = FN_CHOICE },
  choice_2           = { kind = "spc", spc = "Z0008000", advance_fn = FN_CHOICE },
  fukidashi          = { kind = "spc", spc = "S_KATO__", advance_nz = FUKIDASHI_TXT },
  staff_msg          = { kind = "spc", spc = "S_NOBORI" },

  -- Game Over, Ending epilogue card, and Credits roll
  gameover           = { kind = "spc", spc = "GAMEOVER", vars = { [4] = 1 } },
  ending_03          = { kind = "spc", spc = "GAMEOVER", vars = { [4] = 3 } },
  staff_credits      = { kind = "spc", spc = "GAMEOVER", vars = { [4] = 3 } },
}

local function resolve_scene(name)
  if not name or name == "" then return nil end
  if SCENES[name] then return SCENES[name] end
  local spc = name:match("^spc:(.+)$")
  if spc then return { kind = "spc", spc = spc } end
  local eid = name:match("^ending:(%d+)$")
  if eid then return { kind = "spc", spc = "GAMEOVER", vars = { [4] = tonumber(eid) } } end
  error("warp.lua: unknown scene " .. tostring(name))
end

local cfg = resolve_scene(SCENE)
local warped = cfg == nil  -- no SCENE: --sav-cases mode (flag check + optional cheats only)
local need_restore_lit = false
local sub_stage = 0
local last_tap = -100
local last_mark = nil

-- PROJECT 4: opt-in cheats
local function cheats()
  if FAST then
    -- Typing speed (@T) and its countdown: a character every frame. (0x800DF104 is the pointer to DUAL.DAT, the
    -- rumble patterns: writing there hung the game at the first dualput.)
    w16(0x800DDDC6, 0)
    w16(0x800DDDD2, 0)
  end
end

L.on_frame(function(n)
  if TAPS and TAPS[n] then L.press(TAPS[n], 6) end
  cheats()

  -- PROJECT 1 & 3: wait for title screen idle (tsk_title state 0x20), then warp
  if not warped then
    local t = find_task(FN_TITLE)
    if t and r16(t + 0x10) == 0x20 then
      if UNLOCK or FAST or cfg.unlock then unlock_all() end
      if cfg.kind == "title" then
        if cfg.press_start then
          L.press("circle", 6)
        end
      elseif cfg.kind == "title_case" then
        w16(t + 0x14 + 0x46, cfg.case)
        w16(t + 0x10, 0x90)
      elseif cfg.kind == "memories" then
        w32(t + 0x14, 1)
        w16(t + 0x10, 0xA0)
      elseif cfg.kind == "spc" then
        if cfg.vars then
          for k, v in pairs(cfg.vars) do set_nvar(0x800BC4F8, k, v) end
        end
        if cfg.loadflag then
          set_nvar(0x800BC558, 0, cfg.loadflag)
        end
        local rv = r32(t + 0x14 + 0x60)
        local p5c = r32(t + 0x14 + 0x5c)
        if p5c >= 0x80000000 and p5c < 0x80200000 then w16(p5c, 0) end
        wstr(SCRNAME_LIT, cfg.spc)
        if rv >= 0x80000000 and rv < 0x80200000 then w32(rv, 2) end
        w16(t + 0x10, 0x100)
        need_restore_lit = true
      end
      warped = true
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end

  if need_restore_lit and not find_task(FN_TITLE) then
    wstr(SCRNAME_LIT, "_MAP_SYS")
    need_restore_lit = false
  end

  -- Post-warp submenu / interactive entry steps (all gated on real RAM states)
  if warped and cfg then
    if cfg.enter_home and sub_stage == 0 then
      local mt = find_task(FN_MAP)
      if mt and r16(mt + 0x10) == 0x20 and n - last_tap >= 40 then
        L.press("circle", 6)
        last_tap = n
        sub_stage = 1
      end
    end

    if cfg.open_profile and sub_stage == 0 then
      local mt = find_task(FN_MEMORIES)
      if mt and r16(mt + 0x10) == 0x30 and n - last_tap >= 40 then
        L.press("circle", 6)
        last_tap = n
        sub_stage = 1
      end
    end

    local want_myroom_stage = cfg.enter_home and 1 or 0
    if cfg.myroom_case ~= nil and sub_stage == want_myroom_stage then
      local mr = find_task(FN_MYROOM)
      if mr and r16(mr + 0x10) == 0x40 then
        w16(MYROOM_CUR, cfg.myroom_case)
        L.press("circle", 6)
        last_tap = n
        sub_stage = want_myroom_stage + 1
      end
    end

    if cfg.open_diary and sub_stage >= want_myroom_stage + 1 then
      local org = find_task(FN_ORGANIZER)
      if org and r16(org + 0x10) == 0x50 and n - last_tap >= 45 then
        local step = sub_stage - (want_myroom_stage + 1)
        if step == 0 or step == 1 then
          L.press("right", 6); last_tap = n; sub_stage = sub_stage + 1
        elseif step == 2 then
          L.press("circle", 6); last_tap = n; sub_stage = sub_stage + 1
        end
      end
    end

    if cfg.advance_fn and sub_stage == 0 then
      if find_task(cfg.advance_fn) then
        sub_stage = 1
      elseif not need_restore_lit and n - last_tap >= 22 then
        L.press("circle", 6)
        last_tap = n
      end
    end

    if cfg.advance_nz and sub_stage == 0 then
      if peek(cfg.advance_nz) ~= 0 then
        sub_stage = 1
      elseif not need_restore_lit and n - last_tap >= 22 then
        L.press("circle", 6)
        last_tap = n
      end
    end
  end

  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    -- Original bubble starts with 82 E2. English uses the small ASCII font.
    if warped and SCENE == "fukidashi" and SCENE_FLAG == FUKIDASHI_TXT then
      local c = peek(FUKIDASHI_TXT)
      ok = ok or (c >= 32 and c <= 126 and r16(FUKIDASHI_TXT - 2) > 0)
    end
    if ok ~= last_mark then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_mark = ok
    end
  end
end)

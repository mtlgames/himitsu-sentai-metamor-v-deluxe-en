-- Log every subtitle as it appears and leaves: "SUB frame N at T text", T = CD sectors (voice) or film frames so far.
-- Add to any run after warp.lua: emu.py ... --script tools/debug/warp.lua --script tools/debug/subwatch.lua
-- --var PICS=1 takes a picture of each (f<frame>.png). Also reports "SUBS DAMAGED" if anything writes over the engine.
local ram = PCSX.getMemPtr()
local function u8(a) return ram[a % 0x200000] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local HEAD, SHOWN, CODE, TOP = 0x800B2300, 0x800B230C, 0x800B2378, 0x800BE000   -- asm/subs.asm
local VOICE, FILM = 0x80074050, 0x80074054
local function text(page)
  local at, s = page + u16(page + 4), {}
  while u8(at) ~= 0 and #s < 400 do
    s[#s + 1] = u8(at) == 10 and "\\n" or string.char(u8(at))
    at = at + 1
  end
  return table.concat(s)
end
local function sum()
  local s = 0
  for a = CODE, TOP - 4, 4 do s = (s * 31 + u32(a)) % 4294967296 end
  return s
end
local last, first, due = 0, nil, nil
L.on_frame(function(n)
  if u32(HEAD) ~= 0x53425553 or u32(0x80073D28) ~= 0x801F7000 then return end   -- not loaded, or main() not started
  local now = u32(SHOWN)
  if now ~= last then
    last = now
    local at = u32(FILM) == 1 and u32(0x800740B0) or u32(0x80074070) - u32(0x80074040)
    L.log(("SUB frame %d at %d %s"):format(n, at, now == 0 and "off" or text(now)))
    if now ~= 0 and PICS then due = n + 6 end                 -- a frame is shown two flips later
  end
  if due and n >= due then
    due = nil
    L.shot(("f%06d.png"):format(n))
  end
  if n % 300 == 0 then
    local s = sum()
    first = first or s
    if s ~= first then L.log("SUBS DAMAGED frame " .. n) first = s end
  end
end)

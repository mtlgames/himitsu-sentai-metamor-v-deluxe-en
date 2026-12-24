-- Free-RAM proof: fill 800b2280-800ca000 at frame TRAP_AT (default 3000), log any byte that changes later.
-- emu.py ... --script tools/debug/ramtrap.lua
local LO, HI = 0xB2280, 0xCA000
local mem = PCSX.getMemPtr()
local filled, hit
L.on_frame(function(n)
  if not filled and n >= (TRAP_AT or 3000) then
    for a = LO, HI - 1 do mem[a] = 0xA5 end
    filled = true
    L.log("trap filled at frame " .. n)
  elseif filled and not hit and n % 300 == 0 then
    for a = LO, HI - 1 do
      if mem[a] ~= 0xA5 then
        L.log(string.format("TRAP HIT %x frame %d", 0x80000000 + a, n))
        hit = true
        return
      end
    end
    L.log("trap intact at frame " .. n)
  end
end)

-- encoding: utf-8
--- 连字符英文/代码串翻译器
-- 为 raw_hyphen 分段生成原串候选（桌面按空格/回车上屏，手机端也可直接点选）。

local function func(input, seg, env)
   if seg:has_tag("raw_hyphen") then
      yield(Candidate("raw_hyphen", seg.start, seg._end, input, ""))
   end
end

return func

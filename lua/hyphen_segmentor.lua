-- encoding: utf-8
--- 连字符英文/代码串分段器
-- 放在 abc_segmentor 之前：当未确认部分（或整串）是以字母开头且已包含 '-' 的英文/数字/下划线串时，
-- 退回此前未确认的分段并整体标记为 raw_hyphen，阻止 abc_segmentor 按中文编码切分。

local function func(segmentation, env)
   if segmentation:has_finished_segmentation() then
      return true
   end
   local confirmed = segmentation:get_confirmed_position()
   local input = segmentation.input
   if not input:sub(confirmed + 1):match("^[A-Za-z][A-Za-z0-9_-]*-") then
      return true
   end
   while not segmentation:empty() do
      local last = segmentation:back()
      if last.status == "kSelected" or last.status == "kConfirmed" then
         break
      end
      segmentation:pop_back()
   end
   local k = segmentation:get_current_start_position()
   if k < #input and input:sub(k + 1):match("^[A-Za-z][A-Za-z0-9_-]*-") then
      local seg = Segment(k, #input)
      seg.tags = Set({"raw_hyphen"})
      segmentation:add_segment(seg)
      return false
   end
   return true
end

return func

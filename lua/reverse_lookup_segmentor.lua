-- encoding: utf-8
--- 双拼反查连续选字分段器
-- affix_segmentor@reverse_lookup 只匹配带 ` 前缀的开头；
-- 在多音节反查（如 `kutlke）中选了前一部分（酷）后，剩余未选部分（tlke）不再以 ` 开头，
-- 会落回 abc_segmentor 当成虎码编码。此处在上一分段属于 reverse_lookup 时，
-- 继续把后续 [a-z']+ 标为 reverse_lookup，使 script_translator@reverse_lookup 能继续选字并整词记忆。

local function func(segmentation, env)
   if segmentation:has_finished_segmentation() or segmentation:empty() then
      return true
   end
   local last = segmentation:back()
   if not last or not last:has_tag("reverse_lookup") then
      return true
   end
   local k = segmentation:get_current_start_position()
   local input = segmentation.input
   if k >= #input then
      return true
   end
   local m = input:sub(k + 1):match("^[a-z']+")
   if not m then
      return true
   end
   local seg = Segment(k, k + #m)
   seg.tags = Set({"reverse_lookup"})
   seg.prompt = "〔双拼〕"
   segmentation:add_segment(seg)
   return false
end

return func

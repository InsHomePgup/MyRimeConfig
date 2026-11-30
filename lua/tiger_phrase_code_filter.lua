-- encoding: utf-8
--- 双拼反查时，单字和词组逐字注释虎码编码
-- script_translator 清空了原拼音提示后，单字补全全部虎码编码，词组/整句逐字取最短编码，如：你好 jx xx

local M = {}

function M.init(env)
   local dict = env.engine.schema.config:get_string("translator/dictionary") or "tiger"
   env.rev = ReverseLookup(dict)
end

-- 一个字可能有多个编码，取最短的
local function shortest_code(rev, char)
   local best
   for code in rev:lookup(char):gmatch("%S+") do
      if not best or #code < #best then best = code end
   end
   return best
end

function M.func(input, env)
   for cand in input:iter() do
      if cand.comment:match("^%s*$") then
         local len = utf8.len(cand.text)
         if len == 1 then
            local all = env.rev:lookup(cand.text)
            if all and all ~= "" then
               yield(ShadowCandidate(cand, cand.type, cand.text, " " .. all))
            else
               yield(cand)
            end
         elseif len and len > 1 then
            local codes = {}
            for _, cp in utf8.codes(cand.text) do
               codes[#codes + 1] = shortest_code(env.rev, utf8.char(cp)) or "?"
            end
            yield(ShadowCandidate(cand, cand.type, cand.text, " " .. table.concat(codes, " ")))
         else
            yield(cand)
         end
      else
         yield(cand)
      end
   end
end

return M

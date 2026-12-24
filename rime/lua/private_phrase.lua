-- 个人短语（姓名、手机号、身份证等）
--
-- 数据放在 Rime 用户目录的 private_phrase.txt（不入库，由 info.json 或手工维护），格式：
--   编码<Tab>内容
-- 编码只能是英文字母，匹配时忽略大小写；同一编码可以写多行，按顺序出多个候选。
-- 以 # 开头的行和空行会忽略。
--
-- 在方案中接线：
--   engine/translators: - lua_translator@*private_phrase
--   private_phrase/file: private_phrase.txt
--
-- 编码会出现在正常候选之前，原候选顺延到后面，仍可用数字键选择。

local function load(file)
  local map = {}
  local f = io.open(file, "r")
  if not f then
    return map
  end
  for line in f:lines() do
    line = line:gsub("\r$", "")
    if line ~= "" and line:sub(1, 1) ~= "#" then
      local code, text = line:match("^([A-Za-z]+)[ \t]+(.+)$")
      if code and text then
        code = code:lower()
        if not map[code] then
          map[code] = {}
        end
        table.insert(map[code], text)
      end
    end
  end
  f:close()
  return map
end

local M = {}

function M.init(env)
  env.name_space = env.name_space:gsub("^*", "")
  local config = env.engine.schema.config
  env.file = config:get_string(env.name_space .. "/file") or "private_phrase.txt"
  env.map = load(rime_api.get_user_data_dir() .. "/" .. env.file)
end

function M.func(input, seg, env)
  local list = env.map[input:lower()]
  if not list then
    return
  end
  for _, text in ipairs(list) do
    local cand = Candidate("", seg.start, seg._end, text, "")
    -- 高于 custom_phrase 的 99，保证个人短语排在第一、正常双拼候选排第二
    cand.quality = 200
    yield(cand)
  end
end

return M

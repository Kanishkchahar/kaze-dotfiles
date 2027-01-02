-- Run in the user's Neovim so Lazy and Mason use their configured locations.
local function update_plugins()
  vim.cmd("Lazy! update")
  for name, plugin in pairs(require("lazy.core.config").plugins) do
    for _, task in ipairs(plugin._.tasks or {}) do
      if task:has_errors() then
        error("Lazy failed to update " .. name)
      end
    end
  end
end

local function update_tools()
  require("lazy").load({ plugins = { "mason.nvim" } })
  local registry = require("mason-registry")
  local refreshed
  registry.update(function(ok)
    refreshed = ok
  end)
  assert(vim.wait(120000, function() return refreshed ~= nil end), "Mason registry timed out")
  assert(refreshed, "Mason registry refresh failed")
  local names = {}
  for _, pkg in ipairs(registry.get_installed_packages()) do
    local latest = pkg:get_latest_version()
    if latest and latest ~= pkg:get_installed_version() and pkg:is_installable({ version = latest }) then
      table.insert(names, pkg.name)
    end
  end
  if #names > 0 then
    vim.cmd("MasonInstall " .. table.concat(names, " "))
  end
end

local steps = { plugins = update_plugins, tools = update_tools }
local ok, err = pcall(steps[vim.env.YORU_NVIM_STEP])
if not ok or vim.v.errmsg ~= "" then
  vim.api.nvim_err_writeln(tostring(err or vim.v.errmsg))
  vim.cmd("cquit")
else
  vim.cmd("qa")
end

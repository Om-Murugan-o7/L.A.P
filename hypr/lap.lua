-- Navigate numbered desktops, skipping scratchpads and hidden bubbles.
local function swipe_workspace(forward)
    local active = hl.get_active_workspace()
    if not active or not active.id or active.id < 1 then return end
    local current = active.id
    -- Focus adjacent numbers even when Hyprland removed an empty workspace.
    local target = forward and (current + 1) or (current - 1)
    if target == 0 then
        target = 1
        for _, ws in ipairs(hl.get_workspaces()) do
            if ws.id and not ws.special then target = math.max(target, ws.id) end
        end
    end
    if target ~= current then
        hl.dispatch(hl.dsp.focus({workspace = target}))
    end
end


-- Track a single physical swipe. A missing start event must not drop a quick swipe.
local current_swipe
local function register_swipe(direction, quick, held, repeats, fingers)
    fingers = fingers or 3
    local function begin()
        local token = { direction = direction, fingers = fingers, held = false }
        current_swipe = token
        local function fire()
            if current_swipe ~= token then return end
            token.held = true
            held()
            if repeats and current_swipe == token then
                token.timer = hl.timer(fire, {timeout = 400, type = "oneshot"})
            end
        end
        token.timer = hl.timer(fire, {timeout = 550, type = "oneshot"})
    end
    local function finish(event)
        local token = current_swipe
        if token and (token.direction ~= direction or token.fingers ~= fingers) then return end
        current_swipe = nil
        if type(event) == "table" and event.cancelled == true then return end
        if not token or not token.held then quick() end
    end
    hl.gesture({
        fingers = fingers,
        direction = direction,
        action = {
            start = begin,
            update = function()
                if not current_swipe then begin() end
            end,
            finish = finish,
        },
    })
end

local function bubble_command(option)
    return function()
        hl.dispatch(hl.dsp.exec_cmd(os.getenv("HOME") .. "/.local/bin/hypr-bubble " .. option))
    end
end
local function next_workspace() swipe_workspace(true) end
local function previous_workspace() swipe_workspace(false) end
register_swipe("left", next_workspace, next_workspace, true)
register_swipe("right", previous_workspace, previous_workspace, true)
register_swipe("down", bubble_command("--swipe-down"), bubble_command("--minimize-all"), false)
register_swipe("up", bubble_command("--swipe-up"), bubble_command("--restore-originals"), false)

-- Quick down keeps the focused window. Holding down includes it.
register_swipe("down", bubble_command("--minimize-others"), bubble_command("--minimize-everywhere"), false, 4)
register_swipe("up", bubble_command("--restore-originals"), bubble_command("--restore-originals"), false, 4)

-- Show the title only for a newly created numbered desktop that gains focus.
local flash_timer
hl.on("workspace.created", function(ws)
    if not ws or not ws.id or ws.id < 1 or ws.special then return end
    local id = ws.id
    flash_timer = hl.timer(function()
        local current = hl.get_active_workspace()
        if current and current.id == id then
            hl.exec_cmd(os.getenv("HOME") .. "/.local/bin/workspace-flash")
        end
    end, {timeout = 60, type = "oneshot"})
end)

-- The desktop click surface lives below applications and accepts no keyboard focus.
local function start_desktop_click()
    hl.exec_cmd(os.getenv("HOME") .. "/.local/bin/desktop-right-click")
end
hl.on("hyprland.start", start_desktop_click)
hl.on("hyprland.start", function()
    hl.exec_cmd(os.getenv("HOME") .. "/.local/bin/desktop-hud")
end)
hl.on("config.reloaded", start_desktop_click)

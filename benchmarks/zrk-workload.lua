-- 50/20/10/20 latest feed, next page, previous page and detail mix.
local iteration = 0
local paths = {}

function init(args)
    wrk.headers["Accept"] = "application/json"
    wrk.headers["Accept-Encoding"] = "gzip"
    paths[1] = '/api/v1/chirps'
    paths[2] = args[1]
    paths[3] = args[2]
end

function request()
    local operation = iteration % 10
    local path
    if operation < 5 then
        path = paths[1]
    elseif operation < 7 then
        path = paths[2]
    elseif operation == 7 then
        path = paths[3]
    else
        local detail = math.floor(iteration / 10) * 2 + operation - 8
        local pool = detail % 5 < 4 and 20 or 100
        path = '/api/v1/chirps/' .. (200 - math.floor(detail / 5) % pool)
    end
    iteration = iteration + 1
    return wrk.format('GET', path)
end

function response(status, headers, body)
    local encoding, content_type
    for key, value in pairs(headers) do
        key = string.lower(key)
        if key == 'content-encoding' then encoding = value end
        if key == 'content-type' then content_type = value end
    end
    -- zrk collapses repeated headers into one Lua table value. Vary is
    -- validated by the full HTTP contract, which preserves every header.
    assert(status == 200 and encoding == 'gzip' and
        content_type and content_type:find('application/json', 1, true) == 1 and #body > 0,
        'Unexpected HTTP response: status=' .. status .. ', encoding=' .. tostring(encoding) .. ', type=' .. tostring(content_type) .. ', body_bytes=' .. #body)
end

function done(summary, latency, requests)
    print('p95_us=' .. latency:percentile(95))
end

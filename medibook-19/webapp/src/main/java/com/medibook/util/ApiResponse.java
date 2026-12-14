package com.medibook.util;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;

public final class ApiResponse {
    public static final String UNAVAILABLE_MSG = "This service is temporarily unavailable, please try again";

    private final int status;
    private final Object data;
    private final boolean unavailable;

    ApiResponse(int status, Object data, boolean unavailable) {
        this.status = status;
        this.data = data;
        this.unavailable = unavailable;
    }

    static ApiResponse unavailable() { return new ApiResponse(503, null, true); }

    public int getStatus()         { return status; }
    public boolean isUnavailable() { return unavailable; }
    public boolean isOk()          { return !unavailable && status >= 200 && status < 300; }

    @SuppressWarnings("unchecked")
    public Map<String, Object> map() {
        return data instanceof Map ? (Map<String, Object>) data : Collections.emptyMap();
    }

    public List<Map<String, Object>> list() {
        return toMapList(data);
    }

    public List<Map<String, Object>> list(String key) {
        return data instanceof Map ? toMapList(((Map<?, ?>) data).get(key)) : toMapList(data);
    }

    @SuppressWarnings("unchecked")
    public static List<Map<String, Object>> toMapList(Object o) {
        List<Map<String, Object>> out = new ArrayList<>();
        if (o instanceof List) {
            for (Object item : (List<?>) o) {
                if (item instanceof Map) out.add((Map<String, Object>) item);
            }
        }
        return out;
    }

    public String errorMessage() {
        if (unavailable) return UNAVAILABLE_MSG;
        Object err = map().get("error");
        if (err instanceof Map) {
            Object msg = ((Map<?, ?>) err).get("message");
            if (msg != null) return String.valueOf(msg);
        }
        return "Unexpected reply from the service (HTTP " + status + ")";
    }
}
